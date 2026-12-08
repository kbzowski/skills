---
name: bento
description: >-
  Complete working knowledge of Bento Slides (.bento.html decks) taken from the nyblnet/bento source code,
  plus a ready workflow and scripts: deck source as JSON files (deck.json + one file per slide) packed into
  the .bento.html, validation with PNG renders, PDF export via the Export PDF button + Playwright. Covers every
  document field, what the sanitizer silently drops, file-splice and autosave traps, the code element (exact
  grammar ids, codePalette, Polish letters), charts-lite, tables, shapes, morph, fx.step, fonts with Polish
  glyphs, bento-check, compact JSON, PPTX. Use it whenever you create, build, edit, fix, check, review or
  export a Bento deck or lecture slides (wykład, slajdy, deck, prezentacja), together with the generic
  bento-slides skill or instead of it whenever details matter.
---

# Bento Slides: knowledge from the source code

Scope: Bento as a tool (format, pitfalls, project layout, scripts). Decisions about a lecture (audience,
outline, visual style, content rules, page numbers) belong to the `tworz-wyklad` skill, reviews to
`deck-review`, course conventions to the course's `CLAUDE.md`.

This skill is written in English, but it says nothing about the language of the decks. Write slide text and
speaker notes in the language the user works in. Several rules below exist because of Polish text (fonts,
code tokenizer, date fields).

## 1. Version check (do this first)

Latest Bento Slides release according to the signed manifest:
!`v=$(curl -s --max-time 8 https://bento.page/releases/slides/manifest.json | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1); echo "${v:-check failed}"`

Compare it with the "Bento Slides" row below. If they differ, tell the user in one sentence before the
actual work ("Latest Bento is X, the skill knows Y; I can update the skill (section 8) and the project's
runtime"), then continue unless the user wants the update first. If the line above shows "check failed" or
the raw command, run it in Bash; without network, say the version was not checked.

| | |
|---|---|
| Source | https://github.com/nyblnet/bento, commit `29b5c8003bf27d8c5a01697653eab0b2964391ba` (2026-11-22) |
| Bento Slides | **1.3.0**; schema `schema/slides-1.3.0.json`, format `bento/slides` v1 |
| Agent guide | `https://bento.page/agents.md` (= `docs/agents.md`) |

The generic `bento-slides:bento-slides` skill (plugin 1.0.6) covers the basics; this skill adds detail and
corrects it (section 4).

## 2. Workflow: JSON sources, packed into the deck

Keep the deck's source as JSON files and treat the `.bento.html` as a build product. Small per-slide files
diff cleanly, survive edits made in the Bento editor (unpack) and never require touching the runtime.

```
<project>/
  scripts/bento_runtime.html        pristine Bento shell (empty #bento-doc)
  decks/<DECK>/deck.json            the doc without slides, plus "file", "slides", "assets" (below)
  decks/<DECK>/slides/<id>.json     one slide each; file name = slide id
  assets/...                        images, fonts (paths in deck.json, relative to <project>)
  <file>.bento.html                 built deck
```

`deck.json` is a normal Bento document except for three keys: `file` (output path), `slides` (slide ids in
show order) and `assets` (`{key: file path}`, turned into data URIs on pack):

```json
{"file": "W07_Topic.bento.html", "format": "bento/slides", "version": 1, "title": "W07 Topic",
 "size": {"width": 1280, "height": 720},
 "theme": {"background": "#0F1419", "color": "#EDEAE3", "accent": "#FF6B4A",
           "fontFamily": "'Space Grotesk', 'Segoe UI', Roboto, Arial, sans-serif",
           "codePalette": {"c": "#7A8794", "s": "#A5D6A7", "n": "#FFCC80", "k": "#FF8A65", "f": "#81D4FA", "p": "#B0BEC5"}},
 "fonts": [{"family": "Space Grotesk", "asset": "font-SpaceGrotesk-400", "weight": "400"}],
 "assets": {"font-SpaceGrotesk-400": "assets/fonts/SpaceGrotesk-400.woff2"},
 "slides": ["s-title", "s-why"]}
```

A slide file holds one full slide: `{"id": "s-title", "background": "#0F1419", "transition": "none",
"notes": "…", "elements": [ … ]}`, every element fully specified (`references/schema.md`).

Steps (run from `<project>`; `S` = this skill's folder, `D:/ZAJECIA/.claude/skills/bento`; on Windows set
`PYTHONIOENCODING=utf-8`):

1. **Runtime:** `python S/scripts/fetch_runtime.py` writes `scripts/bento_runtime.html` (SHA-256 checked
   against the release manifest). Once per project, and again when upgrading Bento.
2. **Before editing an existing deck:** `python S/scripts/unpack.py decks/<DECK>` if the deck may have been
   saved in Bento since the last pack (pack refuses otherwise, so hand edits are never lost). A deck without
   JSON sources yet: `python S/scripts/unpack.py decks/<DECK> <file>.bento.html` creates them.
3. **Edit** `deck.json` and the slide files, by hand or with a throwaway Python generator for a first draft.
   Theme and fonts live in `deck.json` (`theme`, `fonts`), so a new deck can copy them from a sibling deck.
   JSON stays the source of truth: once someone has edited the deck in Bento, unpack instead of re-running a
   generator. Keep slide and element ids stable (morph pairs and file names depend on them).
4. **Pack:** `python S/scripts/pack.py decks/<DECK>` (`--runtime path` if the shell lives elsewhere,
   `--force` only to discard Bento edits deliberately). It sets `modified`, keeps `docId`/`collab` and
   re-reads the file to confirm title and slide count. Reload the deck's browser tab afterwards (section 3, rule 7).
5. **Check:** `uv run S/scripts/render_slides.py <file>.bento.html` prints `validate()` findings and saves a
   PNG per slide in `render/<deck>/`. Fix every non-info finding, then look at every PNG.
6. **Export:** `uv run S/scripts/export_pdf.py <file>.bento.html` writes `pdf/<deck>.pdf` (section 7).

If a project already builds its decks another way (for example a script that regenerates the whole file),
work within that pipeline and keep the rules below; propose migrating (one `unpack.py` per deck) rather
than switching silently.

Other scripts: `deck.py` is a library and CLI (`read_doc(path, assets=False)`, `write_deck(doc, target,
runtime)`, `shell_version(path)`; `python S/scripts/deck.py info <deck>` prints title, slide count and shell
version; import it after `sys.path.insert(0, "D:/ZAJECIA/.claude/skills/bento/scripts")`). `build_fonts.py`
builds embeddable fonts (section 6). Playwright needs Chromium once:
`uv run --with playwright playwright install chromium`.

## Reference files (read only the one you need)

| File | Read when |
|---|---|
| `references/schema.md` | Any field question: doc, slide, all 9 element types, required keys, defaults, ranges, limits, sanitizer rules, `validate()` codes, minimal document |
| `references/text-fonts-theme.md` | Text element, allowed HTML, lists, markdown, links, `{{page}}`/`{{date}}` fields, fonts and glyph coverage, theme, palette, `themeRefs` |
| `references/code-maths.md` | Code element, exact `grammarName` ids, `codePalette`, Polish letters in code, code morph, typewriter, LaTeX/Typst formulas |
| `references/charts-tables-shapes.md` | charts-lite option keys, tables, shapes, lines, paths, connectors, image crop, countUp, groups and z-order |
| `references/animation.md` | Transitions, morph rules, entrances, `fx.step`, ken-burns, loops, state/hidden/unnumbered slides, what PDF loses |
| `references/present-export.md` | Present mode, speaker notes, `window.bento` API, PDF and PNG export, readonly/template, comments |
| `references/tooling-compact.md` | `bento-check.mjs` on Windows, compact format and `loadDoc` report, splice recipe, verify loop |
| `references/file-saving-assets.md` | File layout, what the browser changes on open/save, autosave and recovery, outside-edit detection, assets, PPTX, older shells |

## 3. Writing the file (most silent failures start here)

`pack.py` / `deck.write_deck()` already apply rules 2, 3, 5 and 6; they matter when writing a file any other way.

1. **Write the full JSON form to disk.** Opening a file runs only `parseDoc`; `"compact": true`, `md`,
   `h:"auto"`, `layout`+`role` and nested element arrays are not expanded there. Compact works only through
   `window.bento.loadDoc()`, *File ▸ Replace from JSON…* (File = the menu under the Bento wordmark) and `bento-check doc.json`.
2. **Splice safely in Python:** `json.dumps(doc, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c")`
   and substitute with `re.subn(pat, lambda m: ..., html, count=1)`. A plain replacement string containing
   `\u003c` makes `re.sub` raise `bad escape \u`. Assert `n == 1`.
3. **A broken document raises no error.** Invalid JSON, `format` other than `bento/slides`, or zero slides
   boots the 19-slide starter deck, and a later ⌘S overwrites the file with it. After every build check the
   title and slide count.
4. **Elements missing a required key vanish silently:** text `html`; shape `shape` **and `fill`** (lines
   too); image `src`; chart `option`; table `columns`+`rows`; media `kind`+`src`.
5. **Set `doc.modified` to the current ISO time on every rebuild.** Otherwise the browser's IndexedDB copy
   shows up as "Unsaved changes" with Restore as the default button, and Restore overwrites the rebuilt deck.
6. **Never change `docId`** (key for recovery copies, tab sync and file handles). Omit `docId` and `collab`
   in new decks. If a file already has `collab`, read the doc without it and write it back unchanged.
7. **Close the deck's tab before rebuilding**, then reload it. A 1.2.13+ tab notices the outside change and
   asks *Load the version on disk* or *Keep mine*; *Keep mine* overwrites the rebuild. Tabs on 1.2.9 or older
   shells overwrite the file without asking. Two tabs with the same `docId` sync live.
8. **Saving from the browser rewrites the JSON:** unused assets are pruned, `$schema` is added as the first
   key, and since 1.2.13 `"assets":{…}` sits alone on a second line. Parse the JSON and `doc.pop("assets")`
   instead of reading megabytes of base64. Browser-added fields (`$schema`, `docId`, `modified`, `collab`,
   filled defaults) are expected; compare parsed JSON, never text.
9. **The first-slide preview** (`<div data-bento-preview>` outside the doc block) goes stale after a splice.
   Only file-manager thumbnails show it; remove `[data-bento-preview]` nodes or save the deck in Bento.
10. Nothing signs the `#bento-doc` block, so editing it breaks no check. Never touch `#bento-rt`; always build
    from a pristine shell, never from an existing deck.

## 4. Where bento-slides (1.0.6) and older notes are wrong

- `size` and `theme` are no longer needed to boot (defaults: white background, orange accent). Still set
  them explicitly.
- Element `link` takes a **slide id or an http(s) URL** (opens a new tab in the show). Shells up to 1.2.13
  report the URL as `broken-link` in `validate()` (false positive, fixed in 1.3.0).
- Assets use two conventions: `"asset:<key>"` for `image.src`, `media.src/poster`, `embed.view/doc`;
  a **bare key** for `svg.asset`, `fonts[].asset`, `code.*AssetId`.
- Fonts need not be embedded: `builtin:instrument-sans` and `builtin:fraunces-900` cost zero bytes, but
  they **lack Polish letters** (section 6).
- Images may use external URLs (blocked only in Offline mode), but they come out blank in PNG export.
- `theme.headingFamily` does nothing; `theme.background`/`theme.color` are not inherited by slides and
  elements. Set colour and font on each element (text without `fontFamily` uses `theme.fontFamily`;
  code without one uses `theme.codeFontFamily` since 1.3.0, older shells fall back to the body font).
- Charts are not ECharts but the in-house SVG engine charts-lite, which ignores unknown keys.

## 5. Gotchas that most often break a slide

- **`grammarName` takes short ids only:** `py`, `ts`, `js`, `sh`, `sql`, `json`, `html`, `css`, `yaml`, `md`,
  `diff`, `cpp`, `csharp`, `powershell`, `dockerfile`… An unknown name (`python`, `typescript`,
  `javascript`, `bash`, `text`) **silently uses JS rules** (`#` comments not greyed, `import`/`do`
  highlighted). Aliases work only when pasting a ``` fence in the editor. No highlighting: `md`. Existing
  helper scripts often pass long names; map them (`typescript`→`ts`, `python`→`py`, `bash`/`shell`→`sh`).
- **Polish letters in code:** the tokenizer knows ASCII letters only, so a letter with a diacritic outside a
  comment or string becomes grey punctuation and splits the word. Inside comments and strings it is safe
  (with the right `grammarName`). Normalize text to NFC.
- `code` has no line numbers, line highlighting or wrapping (long lines are clipped and `validate()` does
  not report it). Highlight a line with a translucent `rect` underneath. Token colours come from
  `doc.theme.codePalette` `{c,s,n,k,f,p,a,d}`; `themeName`/`themeAssetId` do nothing.
- **Text HTML:** only `b i u br span div p strong em s code ul ol li h1 h2 a` survive, and every attribute
  is stripped except an http(s) `href` on `<a>` (no `style`, no coloured runs: a coloured fragment needs
  its own element). A newline in `html` is a space; break lines with `<br>`. Nothing shrinks text to fit;
  overflow spills out of the frame (`validate()` reports `text-overflow` with the missing px). Escape
  `< > &` as entities in text content.
- `{{date:D MMMM YYYY}}` in Polish gives the nominative ("20 październik"); prefer numeric dates. Fields and
  formulas do not work inside table cells.
- **Charts:** `legend.show:false` does not hide the legend (omit `legend`); every `pie` series draws a full
  circle; no stacking, horizontal bars or value labels above bars (put values in text elements); `grid`
  takes numbers only; the theme is not applied, so set `option.color`, `textStyle.fontFamily` and label
  colours on dark backgrounds.
- **Tables:** no merged cells; a partial `style` is not merged with the default (missing keys become
  transparent/0), so always give the whole object; one bad cell in `loadDoc` drops the whole table.
- **Lines** (`shape:"line"`) are drawn in the `fill` colour, always horizontally at half the frame height
  (`h` > 0); other directions need `rotation` or `shape:"path"`. An open path is filled too; set
  `fill:"none"`. A line's `strokeGradient` (1.3.0) takes precedence over `fill`. Connectors `from/to` are routed on open since 1.2.8.
- **Images:** anchor a crop with `image.crop {x,y,scale}` (`{x:0.5,y:0,scale:1}` = cover anchored to the
  top) instead of cropping pixels; still downscale big screenshots (e.g. to WebP) to keep the file small.
- **Morph:** a pair = same `morphId || id` + `transition:"morph"` on the later slide. Position, size
  (aspect change stretches content), rotation, opacity, fill, stroke (colour, gradient, width; 1.3.0), text colour, code tokens and
  formula symbols animate; text content and font size jump. The slide **before** a morph slide loses its own transition.
  Hidden elements never pair. A chart morphs only with the same `id` and equal data length. For code morphs raise
  `present.morphSeconds` to ~1–1.5 s.
- **Entrances:** elements paired by morph skip `fx.enter` and `countUp`. An unfinished entrance jumps to its
  end after 2.8 s. `countUp` flattens rich text, so keep the number in its own element.
- **Steps:** `fx.step: n` shows the element on the n-th → press. In PDF and PNG every step and every
  `showOnHover` set is visible at once (they overlap). A hidden element with `fx.step` still takes a
  press; `fx.step`/`fx.enter` on a frame does not reach its children (put them on the children).
- **Slides:** `stateOf` = variant reached by link, ← returns to the parent; `hidden` = out of the show and
  PDF, ← does nothing, so add a link back; `unnumbered` = in the show without a number, but a PDF page.
- `fx.typeWriter:true` (code only) types the code in the show (pace `present.typeWriterSeconds`, whole run
  ≤6 s; PDF shows it complete). `locked:true` locks an element in the editor only (useful for full-slide
  backgrounds; a locked frame locks its children). `hidden:true` (1.3.0) skips the element, but older
  shells still draw it.
- Colours containing `var(`, `url(`, `env(`, `attr(` render as the fallback, chart options included. SVG
  loses `data-*` attributes read by Reveal (`data-state`, `data-id`, `data-index`, `data-src`,
  `data-background*`…), so diagram styles keyed on them disappear; use classes.
- **Speaker notes** are plain text (HTML shows literally, newlines are kept). A readonly file ("Present-only
  file") **still contains notes and comments**; clear `notes` and `comments` before handing a
  `readonly:true` copy to students.

## 6. Fonts for Polish text

- **Bento's built-in faces lack Polish letters.** `builtin:instrument-sans` and `builtin:fraunces-900`
  contain only `ó/Ó`; the browser takes the other letters from the next font in the stack, so "Zażółć"
  renders in two faces. `validate()` does not warn about it.
- **Embed a font with Latin Extended-A** (U+0100–017F):
  ```json
  "assets": {"font-SpaceGrotesk-400": "data:font/woff2;base64,..."},
  "fonts": [{"family": "Space Grotesk", "asset": "font-SpaceGrotesk-400", "weight": "400"}]
  ```
  `asset` is a bare key (with the `asset:` prefix the font does not load and `missing-asset` fires). The
  value must be a `data:` URI (in `deck.json` a file path, which pack converts); a URL is skipped silently.
  One entry per file: a static font needs one entry per weight with the same `family`, a variable one may
  use `"weight": "400 700"`. `weight`/`style` are strings. A number (`"weight": 400`) is dropped since
  1.2.9: every face loads as `normal`, the last one wins and 400 text renders in the 600/700 face (wider,
  so text overflows). `validate()` does not report it.
- Name the font in `theme.fontFamily` and in elements, with a system fallback that also has Polish glyphs:
  `"'Space Grotesk', 'Segoe UI', Roboto, Arial, sans-serif"`.
- Build the files with `uv run S/scripts/build_fonts.py assets/fonts "Name=<variable-font url or path>:400,700"`
  (static woff2 subset with Polish glyphs; it reports missing ones). Bento never disables ligatures, so a
  code font like JetBrains Mono turns `!=` into `≠`: build it with `--no-ligatures` or use Consolas.
  Since 1.3.0 `theme.codeFontFamily` sets the code font once for code elements with no `fontFamily`
  (details in `references/code-maths.md`).
- Coverage check of any font file:
  ```python
  from fontTools.ttLib import TTFont
  cmap = TTFont(path).getBestCmap()
  print([c for c in "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ„”–…" if ord(c) not in cmap])  # [] = complete
  ```

## 7. Checking and exporting

- **Render and validate:** `uv run S/scripts/render_slides.py <deck>` (Playwright on `file://`,
  `window.bento.validate()` + one PNG per slide). `http.server` is needed only for the Chrome MCP extension.
  Then look at every slide. On 1.3.0 a clean deck reports no errors (older shells: `broken-link` for
  http(s) links).
- `validate()` on the file is the only way to see key typos (`unknown-key`); opening the file keeps them.
- Official checker: `node scripts/bento-check.mjs deck.bento.html --png out/ [--json] [--fail-on warning]`
  from a repo clone; Windows setup without `npm install` in `references/tooling-compact.md`, including a
  one-line patch without which every deck hangs 90 s on current Chrome.
- Present-mode screenshots: `deck.html#present` with localStorage `bento-reduce-motion=on` (final frames).
- **PDF:** there is no headless export API. The only path is the toolbar button (1.3.0:
  `button[data-cmd="export-pdf"]`, title "Print or save as PDF…", also *File ▸ Print or save as PDF…* and
  Ctrl/⌘+P; up to 1.2.13: `button[title^="Export PDF"]`), which builds
  `#bento-print` and calls `window.print()`. `S/scripts/export_pdf.py` automates it with Playwright:
  ```python
  ctx = browser.new_context(locale="en-US")          # the button title is translated in other locales
  page = ctx.new_page()
  page.add_init_script("window.print = () => { window.__printed = true }")
  page.goto(deck.as_uri()); btn = 'button[data-cmd="export-pdf"], button[title^="Export PDF"]'
  page.wait_for_selector(btn); page.locator(btn).first.click()
  page.wait_for_function("() => window.__printed")
  page.evaluate("document.fonts.ready.then(() => true)"); page.wait_for_timeout(5000)
  page.pdf(path=out, prefer_css_page_size=True, print_background=True)
  ```
  Vector text, clickable links. Bento's slide counter (`present.slideNumber`) appears only in the show,
  never in the PDF. Page size is 1600 × 1600·h/w; `stateOf` and `hidden` slides and `hidden:true` elements are skipped.
  The deck must not be `readonly:true` (the player has no editor or button). **Never assemble a PDF from
  PNG renders** (links and text are lost).
- PPTX: `node convert/cli.mjs deck.bento.html --to pptx` (details in `references/file-saving-assets.md`).

## 8. Updating the skill to a newer Bento

1. Clone the repo in full (not `--depth 1`) into the scratchpad.
2. `git diff --stat 29b5c8003bf27d8c5a01697653eab0b2964391ba..HEAD -- slides/src kernel/src convert schema scripts/bento-check.mjs docs/agents.md AGENTS.md CLAUDE.md slides/CLAUDE.md CHANGELOG.md`
3. Read the `CHANGELOG.md` entries above 1.3.0 (including `[Unreleased]`) and
   `diff schema/slides-1.3.0.json schema/slides.json` for new fields.
4. Map changed source files to references and re-check the claims there that name those files:

| Changed in the repo | Update |
|---|---|
| `slides/src/model.ts`, `schema.ts`, `untrusted.ts`, `validate.ts`, `schema/`, `kernel/src/svgsafe.ts`, `components.ts`, `tokens.ts`, `layout.ts`, `stacks.ts`, `derive.ts`, `vector-bool.ts` | `schema.md` |
| `slides/src/render.ts`, `fonts.ts`, `fontdata.ts`, `palette.ts`, `datefmt.ts`, `editor/markdown.ts`, `kernel/src/theme.ts` | `text-fonts-theme.md` |
| `kernel/src/tokenize.ts`, `slides/src/code.ts`, `diff.ts`, `editor/codefence.ts`, `slides/src/maths/` | `code-maths.md` |
| `kernel/src/charts.ts`, `shape.ts`, `slides/src/charts.ts`, `geom.ts`, `connectors.ts`, `crop.ts`, `countnumber.ts` | `charts-tables-shapes.md` |
| `slides/src/present.ts`, `steps.ts`, `kernel/src/anim.ts` | `animation.md` |
| `slides/src/main.ts`, `editor/editor.ts` (exportPdf, File menu), `exportimages.ts`, `editor/svgexport.ts`, `editor/inspector/export.ts`, `audience.ts`, `preview.ts`, `styles.css` | `present-export.md` |
| `scripts/bento-check.mjs`, `slides/src/compact.ts`, `compactload.ts`, `starterdeck.ts` | `tooling-compact.md` |
| `kernel/src/save.ts`, `autosave.ts`, `slides/src/save.ts`, `assets.ts`, `restoregate.ts`, `store.ts`, `envelope.ts`, `convert/` | `file-saving-assets.md` |
| `CHANGELOG.md`, `AGENTS.md`, `CLAUDE.md`, `slides/CLAUDE.md`, `docs/DECISIONS.md` | whichever topic the change concerns; SKILL.md sections 3–5 |

5. Update the version table in section 1 (commit, date, version). The version check reads the live number,
   so leave its command alone.
6. Add the new shell to `KNOWN_SHELLS` in `scripts/deck.py` (`python S/scripts/deck.py check-runtime
   <shell>` prints the hash). To upgrade a project: `python S/scripts/fetch_runtime.py`, then re-pack every
   deck and re-render.
