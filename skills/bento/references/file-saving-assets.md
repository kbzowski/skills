How a `.bento.html` file is laid out, what happens on open and save, local browser copies, encryption, assets, shell updates, PPTX conversion, security effects on rendering, and differences between the 1.2.5, 1.2.9, 1.2.13 and 1.3.0 shells.

## Contents

1. File layout and splice contract
2. Boot path (what open does to the JSON)
3. Saving
4. Script rewrites vs. an open tab
5. Local browser copies (recovery, versions, tab sync)
6. Encryption
7. Assets
8. Shell self-update
9. PPTX convert
10. Security effects on rendering
11. Maintainer rules for agents
12. Older shells (1.2.5 to 1.2.13)

## 1. File layout and splice contract

- `#bento-doc` sits in `<head>`, exactly `<script type="application/bento+json" id="bento-doc">…</script>`. An empty block boots the starter deck.
- The contract is frozen: plaintext block, same id forever, `<` escaped as `<`, same escaping in every other `application/bento+*` block. Only `<` is escaped. No HTML entities inside the block; `>` and `&` stay literal.
- Canonical reader: find the first ` id="bento-doc"` (leading space, double quotes), then the next `>`, then the next `</script>`; normalise CRLF, trim. `''` means empty block, no match means no block.
- Reference splice (`convert/src/deliver.ts`, `spliceIntoShell`/`extractDoc`): refuse a shell with other than one block, write `'\n' + JSON.stringify(doc).replace(/</g,'\\u003c') + '\n'`, set `<title>`, then check that the `</script>` count is unchanged and the block reads back identically. Mirror this in Python:

```python
payload = json.dumps(doc, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
# file written as UTF-8; the shell declares <meta charset="UTF-8">
```

- What the 1.2.13+ app writes (unchanged in 1.3.0): compact one-line JSON of everything except `assets`, then, if the doc has assets, `,\n"assets":{…}}` last on a second line. Without assets it is exactly `JSON.stringify(doc)`. The newline is JSON whitespace, so older shells and index- or `re.S`-based readers parse it unchanged. To skip asset bytes when reading, stop at the line starting `"assets":` or drop the key after parsing. A one-line payload from Python is valid; pretty-printed JSON also loads but produces a full-block diff on the next browser save.
- A browser save writes `'<!DOCTYPE html>\n' + outerHTML` of the DOM cloned at boot. Markup outside the block is re-serialised (attribute quoting normalised); content you added outside the block survives.
- Do not touch `#bento-rt` / `#bento-rt-css`; the loader checks their `data-len`.
- No signature or hash covers the doc block or the shell at open. Editing `#bento-doc` never breaks an integrity check.

Blocks the app rewrites on every save:

| Block | Content |
|---|---|
| `<title>` | `doc.title + ' — bento/slides'`, or just `bento/slides` for an encrypted body. Optional for scripts. |
| First-page preview | `<div data-bento-preview="1">` + `<script data-bento-preview="1">` after `#bento-splash`: a static render of the first linear slide (budget 64 KB), never for an encrypted body. |
| Language packs | `<script type="application/bento+lang" data-lang=…>` in `<head>`. Leave them alone. |
| `[data-bento-transient]` | stripped |

Stale-preview trap: script-free thumbnailers (QuickLook, iOS Files, Teams) show the preview; real readers remove it before first paint. **Splicing only `#bento-doc` leaves the old preview**, so file managers show the previous first slide and its text stays in the file as plaintext, which matters when removed content was private. Delete the `[data-bento-preview]` nodes when splicing, or regenerate with `loadDoc` + `serialize()` or open and Save.

Every saved doc starts with `"$schema": "https://bento.page/schema/slides.json"`. Parse deletes it, save re-adds it. Writing it yourself is harmless.

## 2. Boot path

Open runs `readEmbeddedDoc`, then envelope check (encrypted?), `parseDoc`, `guardOpenedDoc`, `bootWith`.

- **If `parseDoc` fails** (bad JSON, `format` not `"bento/slides"`, `slides` not an array, zero slides) the app silently boots the **starter deck**. A later Ctrl+S then overwrites the file with the starter. Validate JSON before writing.
- **Compact form is not expanded from a file.** Only `parseDoc` runs, so nested arrays and elements missing required keys are filtered out. Compact is accepted only by `window.bento.loadDoc()`, *Replace from JSON…*, `bento-check doc.json` and bento.page/convert. Always write the **full** form into `#bento-doc`.
- `parseDoc`:
  - mints `docId` if missing (a new random uuid on every open until saved);
  - `template: true`: deletes the flag, mints a new `docId`, deletes `collab`;
  - `fillRequired` fills missing `title`, `version`, `size`, `theme` (and its `background`/`color`/`accent`/`fontFamily`), per slide `id`/`background`/`transition`/`elements`/`notes`, and a table's `style`. Still write them.
  - **silently drops** elements missing a type-required key: text `html`; shape `shape` + `fill`; image `src`; chart `option`; table `columns` + `rows`; media `kind` + `src`. Unknown element types are kept.
  - non-string `notes` become `''`.
- `guardOpenedDoc` only clears slide/layout/`theme.background` values that fail the colour rule (set to `""`), sanitises `doc.fonts` and (1.3.0) normalises `theme.tokens` (malformed tokens or values dropped, an empty set deleted; `restoregate.ts`). It does not drop unknown keys, so a hand-written file can render things `loadDoc` would drop. Check with `validate()` or bento-check.
- `bootWith` mutates derived data in place, with no dirty flag or undo step; the results land in the next save. 1.3.0 runs one pass, `derive(doc, deriveMemory(doc))` (`slides/src/derive.ts`), in this order: palette-ref literals, design-token literals (`theme.tokens`), component copies follow their main, frame layout (children with `parentId` get their `x/y/w/h` from the frame's `layout`), connector endpoints, and the single-paint fallback (`fill`/`stroke` mirror the top visible layer of `fills[]`/`strokes[]`). So in a scripted deck, literals bound to a token or palette slot, a copy's fields and a frame child's box are overwritten on open: edit the token, main or frame instead. ≤1.2.13 ran only `resolveThemeRefs` and `routeAllConnectors`.
- The sync session mints `doc.collab` on open if absent (written by the next save). A doc that arrives with `collab` (`room` + `key`, `on !== false`) joins the relay; a freshly minted one joins after the first save. To keep a scripted deck off the network, set `collab.on: false` or use Offline mode.
- Saving a shared deck stamps CRDT state into `collab.sync`; a file carrying it restores that state and merges with the relay. Script edits are not in those registers, so for a live deck drop `collab.sync` or keep `on:false` (inferred, not tested).

## 3. Saving

- Every save path (Ctrl+S, Save a copy, autosave write-back, Update this file, export copies, `serialize()`) runs `prepareForSave` on a copy: adopt built-in fonts, prune unused assets, stamp `$schema`.
- Chrome/Edge with a held handle: silent overwrite. No handle: picker. Firefox/Safari/iOS: download `<title>.bento.html`.
- On `file://` handles are not persisted, so after a reload the first Ctrl+S shows the picker again. A dropped file or PWA launch handle is adopted only if its block equals the booted block.
- **Outside-edit detection (1.2.13+):** each write through a held handle compares the file's `lastModified` + `size` with the stamp from open and from the last write. On a mismatch nothing is written and a banner offers *Load the version on disk* (one undo step; the tab's edits go to Version history) or *Keep mine* (one deliberate overwrite). A handle with no stamp is still written unchecked. Shells ≤ 1.2.12 overwrite blindly.
- Autosave fires 2500 ms after any doc change: an IndexedDB recovery snapshot plus a version-history entry at most every 120 s, then, if a writable handle is held, a write-back of the whole file. Readonly files never autosave; encrypted decks never snapshot.
- Writes are serialised; the dirty dot clears only if no edit landed during the write.
- `modified` is set to the current ISO time on every editor mutation.

Fields the browser adds or changes (treat as "theirs" in a 3-way merge; compare parsed JSON, never text): `$schema`, `docId`, `modified`, `collab` (with private keys), `collab.sync`, filled required fields, table `style`, dropped non-renderable elements, cleared invalid backgrounds, resolved theme-ref literals and connector endpoints, pruned assets/blobs, built-in font bytes replaced by `builtin:` keys, random asset keys for editor inserts.

## 4. Script rewrites vs. an open tab

- Shell ≤ 1.2.12: if the tab holds a handle (someone saved in this session, or a PWA launch), the next autosave (2.5 s after an edit) or Ctrl+S overwrites the file with the tab's in-memory doc inside the tab's boot-time shell. Script changes are lost without warning.
- Shell 1.2.13+: the write is refused and the banner asks. *Keep mine* still discards the rebuild; choose *Load the version on disk* or reload.
- About, "Update this file" also serialises the in-memory doc into the new shell and overwrites.
- Rule for build scripts: close the tab (or reload it before touching anything) before rebuilding; reload after. Never edit in the browser and rebuild at the same time.

## 5. Local browser copies

- IndexedDB `bento-slides-autosave`: store `recovery` (one snapshot per `docId`) and `versions` (max 20 per `docId`), entries older than 30 days pruned. Snapshot = `{docId, at, title, json}` without `collab`.
- On `file://` Chrome gives all local files one origin, so every local deck shares that database. Lookup is by `docId` only.
- Nothing is applied automatically. On open the snapshot is gated (rebuilt key by key; `docId`/`collab`/`readonly` from the open file) and a banner appears only if its content differs from the file in `[title, size, theme, slides, layouts, fonts, assets]`. Since 1.3.0 that comparison ignores object key order (`docContentKey` in `slides/src/autosave.ts`, #960), so a pack that writes keys in another order than the browser no longer raises the banner by itself; ≤1.2.13 compared key order too.
- Banner wording depends on `snap.at < Date.parse(doc.modified)`:
  - older: "This recovered copy looks older than the file…", *Keep the file* focused (only hides the bar);
  - not older, or `modified` missing or unparsable: "Unsaved changes from {when} were found." with **Restore as the primary button** and Discard.
- **A build script must set `doc.modified` to the current ISO time on every rebuild.** Otherwise a stale browser snapshot is offered as fresh unsaved changes, and one click on Restore replaces the rebuilt content.
- A manual save also writes a recovery baseline, so a snapshot of the browser's last content exists for that `docId` until replaced or discarded. Version history (*File ▸ Version history…*; Save menu in ≤1.2.13) restores any of the 20 entries through the same gate.
- Two tabs with the same `docId` sync live over `BroadcastChannel('bento-sync-'+docId)`, even without sharing. Do not open a backup copy that shares the `docId` next to the working file.
- **Never change `docId` between rebuilds**: it keys recovery, versions, handles, tab sync and collab. For a fresh deck, omit it and let the first browser save mint it, or mint a uuid once in the script and keep it.

## 6. Encryption

- The block may hold `{"format":"bento/enc","v":1,"it":600000,"salt","iv","data"}` (base64), or `kdf:"hkdf-kdoc"` for identity-sealed bodies.
- Password scheme: PBKDF2-SHA-256 (password UTF-8, 16-byte salt, `it` iterations) to AES-256-GCM, 12-byte iv, `data` = ciphertext with tag appended; plaintext = doc JSON. Reading uses the envelope's own `it` (older files 300 000). With the password a script can decrypt and re-encrypt; without it, leave the block byte for byte.
- Encrypted decks: no preview, generic `<title>` (the tab shows the file name), file name = app name, no IndexedDB snapshots.
- Shells 1.2.0 to 1.2.8 (including local 1.2.5) fail to open password-protected decks. Use a 1.2.9+ shell; bento.page/convert can re-shell an encrypted file without decrypting it.

## 7. Assets

- `doc.assets: Record<key, string>` holds `data:` URIs or raw SVG markup.
- Two reference conventions:
  - prefixed `"asset:<key>"`: `image.src`, `media.src`, `media.poster`, `embed.view`, `embed.doc` (string form);
  - bare key: `svg.asset`, `code.grammarAssetId`, `code.themeAssetId`, `fonts[].asset`.
- **Every save prunes** assets not referenced from those fields (in slides or layouts); `blobs` are pruned to the same set. Assets parked "for later" or referenced from a custom field disappear.
- Editor keys are random (`a-<time36>-<counter36><rand4>`), deduplicated by exact data-URI equality. The PPTX importer uses content-hash keys `m<fnv>` / `m<fnv>x<n>`, a good pattern for build scripts (stable keys merge cleanly).
- Fonts: font `src` must be a `data:` URI or the family falls back. A `fonts[]` entry may name `builtin:fraunces-900` or `builtin:instrument-sans` instead of an asset; on save, embedded bytes identical to a built-in face are rewritten to the `builtin:` key. Font upload in the editor creates key `font_<family-slug>` and, since 1.2.11, stores the file's `weight`/`style`. `validate()` reports unknown `builtin:` keys, missing font assets and `asset:` refs to absent keys as `missing-asset`. Font choice and glyph coverage: see `text-fonts-theme.md`.
- `image.src` may be an inline `data:` URI, but prefer `asset:` refs.
- External and relative sources are allowed. Remote `http(s)` srcs render unless Offline mode is on, which strips them even inside svg/text markup. `data:`, `blob:`, `asset:`, `file:` and relative paths on a `file://` page count as local. A relative path works only next to the file.
- Gate limits (`loadDoc`, Replace from JSON, restore, paste; not file open): key ≤ 200 chars without `"'<>{};`, value ≤ 32 MB, ≤ 2000 assets; image/media `src` must be `data:`, `asset:`, `blob:`, `http(s)` or a bare path without `"'<>{};`. `file:` URLs are dropped. Keep keys to `[A-Za-z0-9_-]`.
- Size: the editor warns above 8 MB per media clip (`MEDIA_EMBED_BUDGET`). Editor insert and "Compress pictures in this deck…" cap pictures at 2560 px and re-encode photos lossy; a script writing data URIs must downscale itself.
- `doc.blobs` is live-collab transport only; a standalone open ignores it. Do not author `blobs`.

## 8. Shell self-update

- Shells come from the signed manifest `https://bento.page/releases/slides/manifest.json` (ECDSA-signed payload with `version`, `sha256`, `url`). Updates never apply automatically. An update serialises the in-memory doc into the new shell; an in-place update writes a backup `<base>.v<oldver>-backup.bento.html` beside the file or to Downloads.
- Script-side upgrade without a browser: carry the `#bento-doc` body verbatim into the new shell (`spliceVerbatim`: block must contain no `<`; `<title>` carried; language packs are not carried and must be re-added). Minimum shell version is 1.2.5.

## 9. PPTX convert

Requires Node ≥ 23.6 and `cd slides && npm install` in a repo clone (for esbuild).

```
node convert/cli.mjs deck.pptx [-o out.bento.html] [--shell local.bento.html | --offline] [--report r.json]
node convert/cli.mjs deck.bento.html|doc.json --to pptx [-o out.pptx] [--no-states] [--report r.json]
```

- Fidelity summary on stderr; `--report` writes `{entries:[{code, verdict, where, detail, count}], counts, provenance}` with verdict `carried|approximated|dropped`. Exit 0 ok, 1 refused/failed, 2 usage. Full code list: `grep -rhoE "'(dropped|approximated)', '[a-z0-9-]+'" convert/src`.
- The CLI does not convert JSON to a deck; use bento.page/convert or `loadDoc` for that.
- Import fetches and verifies the current signed shell unless `--shell` is given (unverified); `--offline` requires `--shell`. The doc passes the untrusted gate. Input limits: .pptx ≤ 100 MB, ≤ 300 MB uncompressed, ≤ 5000 parts, no ZIP64, ratio ≤ 200:1 above 1 MB.
- Import mapping: size from slide size at 9525 EMU/px; z-order and slide order kept; notes as plain text; every transition `none`; layouts resolved but not imported as `doc.layouts`; ids `s<slide>-<cNvPr id>` (text half `…-t`, welded by `groupId`). Tables and charts become placeholder boxes (`table-not-yet`, `chart-not-yet`); linked pictures, background images, picture fills and effects dropped; fonts substituted, crops/tiles/flips approximated, nested groups flattened, radial gradients linearised, autofit text heights provisional (`text-needs-refit`). Bulleted and numbered lists come back as real lists, web links as links; non-web links become plain text (`hyperlink-dropped`).
- Export refuses `bento/enc`, `compact:true` and non-slides docs. Dropped: morph (`morph-not-exported`, slides cut), audio/video (poster only), blend modes, backdrop filters, shape blur, table radius/rotation, chart rotation, embeds without view, WebP/AVIF/BMP pictures. Approximated: entrance/countUp/ambient/hover at final frame, states as hidden slides (`--no-states` drops them and retargets links), maths as LaTeX source, code as Consolas text, `{{page}}` frozen, fonts not embedded (install them), remote images as linked pictures, SVG without PNG fallback (blank in PowerPoint 2016), multiple shadows, gradient text, `bar` line tip as diamond. Lists export as real nested, live-numbered PowerPoint lists; http(s) and `mailto:` links as hyperlinks. Output is deterministic.
- 1.3.0 features in export (`convert/src/pptx-write/index.ts`, `shapes.ts`): element `hidden` becomes PowerPoint's hidden shape (`cNvPr hidden="1"`), `alt` its description; `flipX/flipY` map to `flipH/flipV` on shapes, images and svg, other types export unmirrored (`flip-dropped`). Radial gradients keep centre and stops, PowerPoint sizes the circle (`radial-gradient-extent`). Several `fills[]`/`strokes[]` export the top visible layer (`paint-layers-top-only`); paint switched off (`fillHidden`, `strokeHidden`, `shadowHidden`, `blurHidden`) is not exported. `strokeDashes` becomes a custom dash; `strokeAlign` inside/center map, outside is exported centred (`stroke-outside-centred`); per-corner `radii` export as the largest one (`corner-radii-uniform`). Frames have no mapping: the frame is its rect and children export at the `x/y/w/h` stored in the file (the converter does not run `derive`, so a scripted deck should be opened and saved once, or carry final boxes); frame clipping is not exported (no clip code in pptx-write, inferred).

## 10. Security effects on rendering

- No CSP in the slides shell. External image/media URLs are fetched unless Offline mode is on. Iframe embeds need a web URL and are blocked offline.
- A document cannot carry code: text HTML goes through an inline allowlist, chart options are pure JSON.
- Colour gate (1.2.10+): colours containing `url(`, image functions, `element(`, `paint(`, `env(`, `attr(` or `var(` are refused; shape fill/stroke accept only colours, `url(#id)` and `none`; such strings in a chart `option` are blanked; `theme.accent` passes the same check.
- SVG (1.2.12+): author SVG may not carry `data-*` attribute names that Reveal reads. Diagrams that style themselves with `[data-state]`, `[data-id]`, `[data-index]` and similar lose those rules; use classes.
- 1.2.13: `image.fit` / `media.fit` render only `contain|cover|fill|none|scale-down` (the loadDoc gate accepts only `contain|cover|fill`, so author those three); `radius` must be a number; slide `background` and `doc.fonts` are re-checked at draw time; chart tooltip swatch colours limited to plain colours (max 48 chars).
- The file is the capability: `collab.key` (read) and `writerPriv`/`ownerPriv` (write/admin) travel in the file. *Copy document JSON*, `read()` and `compact()` strip them; **`serialize()` and `window.bento.doc` do not**. `validate()` reports any of `key`, `writerPriv`, `ownerPriv`, `invite`, `audience` as `collab-secrets-present` (info); the editor creates `collab` with `ownerPriv` for a deck opened from disk, so every opened deck reports it.
- For files with `collab`: read the doc without it, print only `Object.keys(doc.collab)`, and write the original `collab` back unchanged (a file written without it leaves its room). Leak remedy: *Share, Reset access…*.

## 11. Maintainer rules for agents

- Never let a literal `</script>` into the doc block; escape `<` as `<`.
- Keep `#bento-doc` plaintext, same id, regex-extractable.
- Never regenerate `docId`.
- The file on disk stays in full form; compact is for `loadDoc` only (`tooling-compact.md`).
- Build diagrams from ordinary elements (rects, text, `path` shapes, groups) with state slides + morph for interaction, `focus-group` for hover and `fx.loop` for motion. Use opaque `svg` elements only for geography or static art.
- There are no layout containers; compute geometry with `measure()` and column arithmetic.
- The guide at `bento.page/agents.md` (also `bento.page/slides/agents.md`) is the slides guide; schema at `bento.page/schema/slides.json` or `window.bento.schema()`.

## 12. Older shells (1.2.5 to 1.2.13)

New fields degrade to "opens plain", never "opens wrong"; unknown keys are kept and saved.

| Feature | Behaviour in older shells |
|---|---|
| `fx.typeWriter`, `present.typeWriterSeconds` | ignored before 1.2.10; code just appears |
| `locked` | ignored before 1.2.11 |
| Connectors | before 1.2.8 not routed on open, only the current slide after an edit |
| Count-up thousands separators, version/IP-like runs | parsed correctly from 1.2.8 |
| Rounded tables | before 1.2.8 hide overflowing rows without a `table-overflow` finding |
| Table `style` fill on open | from 1.2.9 |
| Password-protected decks | fail to open before 1.2.9 |
| Colour gate, SVG `data-*` reservation | absent before 1.2.10 / 1.2.12, so a deck can render in 1.2.9 and lose styles after updating |
| Outside-edit detection, `assets` on its own line, `read()` | from 1.2.13; older shells overwrite blindly |
| Element `hidden` | from 1.3.0; ≤1.2.13 draw hidden elements |
| `fills[]`/`strokes[]`, radial gradients, frames, tokens, components | from 1.3.0; older shells draw the mirrored single `fill`/`stroke` and stored boxes, and keep the rest (CHANGELOG 1.3.0) |
| `theme.codeFontFamily` | from 1.3.0; older shells draw code in the body font |
| Recovery banner ignores key order | from 1.3.0 (#960) |
