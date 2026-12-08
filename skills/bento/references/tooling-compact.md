# Tooling: bento-check, the compact format, splicing JSON into a file, verify loop, idioms

`$REPO` below is a clone of `github.com/nyblnet/bento`; never write into it.

## Contents
1. bento-check
2. Compact format
3. loadDoc report and round-trip
4. Writing the file from a script
5. Verify loop
6. Starter-deck idioms
7. Fixtures worth reading

## 1. bento-check

`node scripts/bento-check.mjs <deck.bento.html | doc.json> [--shell path] [--png outdir] [--json] [--fail-on error|warning]`

Loads the deck in headless Chrome (real shell, renderer, fonts) through a local http server and reports what
`window.bento.validate()` finds (codes: `schema.md` §6). `--png` writes one PNG per shown slide at the deck's pixel
size plus a contact sheet, using the same rasterizer as *File ▸ Export slides as images…* (≤1.2.13: *Save ▾*). There is no PDF option.

Input modes:
- `.html`/`.htm`: the file is used as is; no built shell needed.
- `.json` (full or compact): passed to `loadDoc()` inside a shell. Default shell is
  `slides/dist-single/Bento_Slides.bento.html` (exit 2 if missing). **Any existing `.bento.html` deck works as
  `--shell`.** loadDoc keeps the shell's `collab`, so an opened deck used as shell always adds an info
  `collab-secrets-present`; ignore it.

### Running on Windows (no npm install, no network)
The script is not standalone. It bundles a probe from `slides/src` and `kernel/src` (no npm deps, any esbuild
works) and needs `slides/node_modules/.bin/esbuild` plus Chrome. Its Chrome lookup has only macOS/Linux paths, so
set `BENTO_CHROME`.

```bash
mkdir -p $W/run && cp -r $REPO/scripts $REPO/slides $REPO/kernel $W/run/
mkdir -p $W/run/slides/node_modules/.bin
# both names needed: existsSync checks "esbuild", Windows spawn resolves esbuild.exe.
# Git-Bash cp treats the two names as one file, so copy with node.
node -e "const f=require('fs'),b=process.argv[1];f.copyFileSync(process.argv[2],b+'/esbuild.exe');f.copyFileSync(process.argv[2],b+'/esbuild')" \
  "$W/run/slides/node_modules/.bin" "<any node_modules/@esbuild/win32-x64/esbuild.exe on the machine>"
# required since Chrome ~157 (checked 2026-11-24): fonts.ready never resolves under --dump-dom (see Gotchas)
sed -i 's/  if (document.fonts?.ready) await document.fonts.ready$/  if (document.fonts?.ready) await Promise.race([document.fonts.ready, sleep(3000)])/' $W/run/scripts/bento-check.mjs
export BENTO_CHROME="C:/Program Files/Google/Chrome/Application/chrome.exe"
node $W/run/scripts/bento-check.mjs deck.bento.html --png out/          # ~5-6 s (3 s of it the fonts.ready cap)
node $W/run/scripts/bento-check.mjs doc.json --shell any.bento.html --json --png out/
```

Building the default shell (`cd slides && npm install && npm run build:single`) needs Git-Bash (POSIX script) and
is unnecessary when another deck serves as `--shell`.

### Gotchas
- **Every deck hangs without the `fonts.ready` patch** (Chrome 157 and Playwright Chromium 1254, 1.2.13 and
  1.3.0 shells alike): the probe stops at `await document.fonts.ready`, which never resolves while the
  load gate (`gate.gif`) holds the page open, and after 90 s prints `no report within 90s` (exit 2). The
  temp profile is still locked then, so a later `rmSync` may crash with `EBUSY`. With the 3 s race from the
  setup above a 2-slide deck takes ~5 s and embedded fonts (Polish glyphs) still render in the PNGs.
  `chrome-headless-shell` hangs the same way. Opening the served page in Playwright (no `--dump-dom`)
  reports normally, so the hang is specific to `--dump-dom`.
- **Check that `title`/`slides` in the report are your deck.** A file whose `#bento-doc` boot rejects (e.g. no
  `format`) silently boots the 19-slide starter showcase (15 shown), and bento-check reports on that.
- A compact JSON on a shell older than 1.2.0 (no `window.bento.compact`) is a fatal error.

### Exit codes and output
| code | meaning |
|---|---|
| 0 | nothing at or above `--fail-on` (default `error`); `info` never fails |
| 1 | an error (or, with `--fail-on warning`, an error or warning) |
| 2 | usage error, missing file, non-JSON, refused doc, shell did not boot, 90 s timeout, Chrome or esbuild missing |

- Human output: slide count, `N shown`, errors, warnings, dropped-on-load list, "compact expansion filled N
  fields", then findings per slide as `severity code [elementId]: message (path)`.
- `--json`: `{ ok, file, title, slides, shown, counts:{error,warning,info}, measured, findings[], overflow[],
  dropped[], expanded, pages[], contact, ms }`; `overflow` holds `text-overflow` and `table-overflow`.
- `--png DIR`: `page-01.png …` (shown slides in show order; `hidden` and `stateOf` slides excluded) and
  `contact.png` (≤4 columns, 320 px thumbnails numbered 01..).
- `BENTO_CHECK_DEBUG=1` logs server requests with timings.

## 2. Compact format

An authoring shape for agents: the full document with every field equal to the editor's insert default left out,
plus conveniences. Top-level `"compact": true` turns it on; without the flag nothing is inferred.

**Accepted only by** `window.bento.loadDoc(json)`, *File ▸ Replace from JSON…*, `bento-check doc.json` and
bento.page/convert. **Not in a file's `#bento-doc`**: compact without `format` boots the starter deck; compact with
`format` stops the shell from booting at all. A script writing the file writes the full form or expands first (§4).

Conveniences:
1. **Omitted defaults** come from the editor's insert defaults (`schema.md` §5). Text and code colour come from
   `readableInk(slide background)`; a table on a dark slide gets ink colour, zebra `rgba(255,255,255,0.06)`, border
   `rgba(255,255,255,0.16)`. Missing text `fontFamily` becomes the editor font stack, not the theme font (unlike
   the full form). `svg` and `embed` have no defaults; write them in full. Slide defaults: `background` = theme
   background, `transition` "fade", `notes` "", `elements` []. Doc defaults: title "Untitled", 1280×720, theme
   from a new doc; invalid `size`/`title` replaced.
2. **Nested element arrays** (`elements: [title, [cardBg, cardTitle, cardBody], …]`) are flattened.
3. **Missing ids** are minted deterministically: slides `s1, s2…` (1-based), elements `<slideId>-<type>-<index>`.
   Re-runs give the same ids, so morph pairing is stable.
4. **`type` omitted** on an element with `role`, `md` or `html` → text.
5. **Text `h` omitted or `"auto"`**: provisional one-line height `ceil(fontSize*lineHeight)`, then measured in the
   browser with the deck's fonts; re-fitted after `document.fonts.ready` as one undo step. **Without a DOM (Node)
   it stays one line.** Saved as a number.
6. **`md` instead of `html`** (`html` wins if both): `**b**`/`__b__`, `*i*`/`_i_`, `~~s~~`, `` `code` ``,
   `[cap](https://…)` (http/https only); `- `/`* ` → "• "; 2+ spaces + `- ` → "◦ " sub-bullet; newline → `<br>`;
   `\*` escapes a marker; fenced blocks kept literally; `$…$`, `$$…$$`, `\(..\)`, `\[..\]` protected. **Not
   converted**: `1.` lists (stay literal), `#` headings, `<ul>/<li>`.
7. **Slide `layout` + element `role`**:
   - Built-in ids (with or without the `layout-` prefix): `title`, `title-content` (alias `title-body`), `two-col`
     (alias `two-column`), `section`, `three-cards` (alias `cards`), `quote`, `image-left`, `image-right`, `blank`.
     Also the doc's own `layouts` by id or case-insensitive `name`.
   - Roles: title (title, subtitle) · title-content (title, body) · two-col (title, body, left, right) · section
     (title, kicker) · three-cards (title, card1..3) · quote (quote, attribution) · image-left/right (image, title,
     body).
   - Geometry is authored at 1600×900 and scaled to `doc.size` (at 1280×720 the title-content body slot is
     x96 y166 w1088 h480).
   - The layout supplies slide `background`/`transition` unless set. Layout element ids are kept (e.g.
     `ltc-title`), so slides from one layout morph their chrome.
   - An element with explicit `x,y,w,h` is placed as given, on top, even with a role.
   - Extra `body` elements stack into the body slot (`ltc-body`, `ltc-body-2`…), measured, 16 px gap. Overflow is
     not scaled or clipped; validate reports it.
   - Unknown role → body slot; unknown layout → placed as given. Both are listed in `dropped`.
   - Layout styles are light-theme (body `#586A80`, white bg, section bg `#1E2A3A`, kicker `#F7A600`). On a dark
     theme set slide `background` and colours yourself, or use explicit frames.

Minimal compact deck:
```json
{ "compact": true, "title": "Q4",
  "slides": [
    { "layout": "title", "elements": [ { "role": "title", "md": "Platform roadmap" }, { "role": "subtitle", "md": "Q4" } ] },
    { "layout": "title-body", "elements": [
      { "role": "title", "md": "Three things went right" },
      { "role": "body", "md": "**Latency** fell 40%." },
      { "role": "body", "md": "- a\n- b\n  - sub" } ] },
    { "layout": "two-column", "elements": [ { "role": "title", "md": "Before / after" },
      { "role": "left", "md": "- six screens" }, { "role": "right", "md": "- two screens" } ] } ] }
```

## 3. loadDoc report and round-trip

`loadDoc` returns `false` (not a document, nothing changed) or
`{ ok:true, compact, dropped:[{path,reason}], expanded, fitted, findings, refit, laidOut, stacks }`.
- `dropped` paths look like `/slides/0/elements/2/fontSze`. Reasons: `unknown key for a text element` (key the
  format lacks: typo or wrong type), `invalid value` (right key, wrong type/range), `unknown element type …`.
- Full docs pass the same gate. Loop: load, read `dropped` and `findings`, fix, reload.

Getting compact back: `window.bento.compact()` or *File ▸ Copy compact JSON (for agents)* (both without `collab`). Since 1.3.0 these JSON items sit under the File menu's
Advanced caption (the Bento wordmark opens it; `buildFileItems` in `editor/editor.ts`); *Save ▾* keeps only save variants.
The inspector's ⋯ *Copy as JSON* is clipboard JSON for pasting elements/slides, not a document.
`expandDoc(compactDoc(d))` deep-equals `d` for every valid full doc; `compactDoc` always keeps
`id type x y w h html shape kind src option content columns rows`.

`scripts/compact-measure.mjs [deck.bento.html…]` prints full vs compact bytes/tokens. On Windows it crashes with
`ERR_UNSUPPORTED_ESM_URL_SCHEME`; wrap its `import(join(root,…))` in `pathToFileURL`.

## 4. Writing the file from a script

Write the **full** form (`schema.md` §1, §7). No `docId` for a new deck; `template: true` makes every open a
fresh deck. Any deck file works as the shell: only the `#bento-doc` block is replaced.

### Python splice (safe)
```python
import json, re, pathlib
html = pathlib.Path(shell).read_text(encoding="utf-8")
block = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
pat = re.compile(r'(<script type="application/bento\+json" id="bento-doc">)[\s\S]*?(</script>)')
new, n = pat.subn(lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), html, count=1)
assert n == 1 and block in new
pathlib.Path(out).write_text(new, encoding="utf-8")
```
- Escape every `<` as `\u003c`; a literal `</script>` in the JSON breaks the file.
- Use a **function** replacement. `re.sub(pat, block, html)` with `\u003c` in `block` raises `bad escape \u`; in JS
  a string replacement interprets `$&`, `$1`. The `block in new` guard catches a mangled splice.

### Builder habits (from the authors' `scripts/build-*-deck.mjs`)
- Deterministic ids: a counter reset per deck, e.g. `id = p => f"{p}-{n}"`. Stable ids keep morph pairs across
  rebuilds.
- Factories (`text()`, `shape()`, `img()`, `slide()`) write every required field with defaults (`rotation 0,
  opacity 1, fontWeight 400, align left, valign top, lineHeight 1.3, stroke 'none', strokeWidth 0, radius 0`) and
  add optional keys only when set, never as `None`/`undefined`.
- `grad(angle, (at, color)…)` → `{angle, stops:[{at,color}]}` for `fillGradient`.
- Motion paths for `fx.loop {type:'motion-path', path, duration}`: a closed `M0,0 L…Z` orbit relative to the rest
  position. Desync a field of drifters with phase offsets in the path, not start delays (delayed particles sit
  frozen at entry).
- Fonts: `text-fonts-theme.md`. Assets as `asset:<key>` data URIs: `file-saving-assets.md`.

### Compact to full offline (Node, no browser)
Bundle the real loader (gate, expansion, unmeasured validate):
```ts
// c2f.ts
import fs from 'node:fs'
import { parseDocInputReport } from '$REPO/slides/src/compactload.ts'
const [, , input, out] = process.argv
const r = parseDocInputReport(fs.readFileSync(input, 'utf8'), { fit: false })
if (!r) { console.error('refused'); process.exit(2) }
console.error(JSON.stringify({ dropped: r.report.dropped, expanded: r.report.expanded }))
fs.writeFileSync(out, JSON.stringify(r.doc))
```
`esbuild c2f.ts --bundle --platform=node --format=esm --outfile=c2f.mjs && node c2f.mjs deck.compact.json full.json`.
Delete the minted `docId` for a fresh deck. **Auto heights stay one line**: give explicit `h`, or run bento-check on
the JSON to get the needed px. Without the gate:
`(await import(pathToFileURL(repo+'/slides/src/compact.ts').href)).expandDocWithStats(raw)` runs directly under
Node 24 (type stripping).

## 5. Verify loop

`node $W/run/scripts/bento-check.mjs deck.bento.html --png shots/` exits 0 with no errors. Read every warning
(`text-overflow` gives the px needed), look at `shots/contact.png` and the pages, fix, rerun. Strict mode:
`--fail-on warning`. If the deck names only system fonts, check the JSON with `--shell` (§1).

Animations "do nothing" in a hidden or occluded browser tab (requestAnimationFrame is throttled to zero there).
When driving a tab with Playwright or Chrome MCP, verify motion with `getBoundingClientRect` or the
`window.bento.anim` manual clock, not by reading styles back.

## 6. Starter-deck idioms (`slides/src/starterdeck.ts`)

- Page number in text: `html: '{{page:2}}'` (zero-padded, renumbers itself).
- Click into a state slide: one invisible hit rect over the button and its label, so the label never swallows
  the click; never put `link` on both rect and text, or on tiny text:
  `{type:'shape',shape:'rect',x,y,w,h,radius:26,fill:'rgba(0,0,0,0)',link:'<stateSlideId>'}`. The state slide has
  `stateOf:'<base>'`, a `name`, and the same chart `id` with a different `option`, so bar morphs into pie. Its back
  button links to the base.
- Hover focus: slide `hover: {type:'focus-group', dim:0.22}` dims everything but the hovered group.
- Count-up: text `html:'100%'` with `fx:{enter:'fade-up', order:4, countUp:true}`.
- `$…$` maths in a text box morphs symbol by symbol between slides; a `code` element with the same id morphs token
  by token.

## 7. Fixtures worth reading

`$REPO/scripts/fixtures/agent-decks/*.json`: **compact** decks that load with 0 drops and 0 errors.
- `title-and-bullets.json`: explicit frames, dark theme override (`theme:{background,color,accent}` only), `md`
  bullets, a `1.` list left literal.
- `three-cards.json`: nested arrays as cards (`[bgRect, title, body]` ×3), `line` shape with `fill`, minted ids.
- `markdown-auto-height.json`: no `h` and `"h":"auto"`, `md` with bold, bullets, sub-bullet, code, link.
- `layouts-and-roles.json`: one slide per built-in layout, including `image-right` with
  `{type:'image', role:'image', src:'data:image/svg+xml,…'}`.

`$REPO/scripts/fixtures/compact-decks/*.json`: **full** gallery docs (assets blanked to `data:,`), good full-form
references. `orbital-dark-immersive.json` has `template:true`, `present:{progress:true}`, ken-burns image
`fx:{ambient:'kenburns',ken:{dir:'drift',scale:1.09,duration:28}}`, a `fillGradient` scrim, `motion-path`
satellites with `shadow` glow, embedded fonts. Also `signal-editorial-type.json`. Both show 3–4 warnings
(text-overflow, out-of-canvas) as they are.
