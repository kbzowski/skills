Present mode, speaker notes, the `window.bento` API, PDF and PNG export, readonly/template files and comments.

## Present mode

### Starting a show

- The only URL parameter is `#present`. It starts at slide 0 and requests fullscreen. There is no `#slide=`, `?present`, start index or `?print`.
- Without a user gesture `requestFullscreen` fails silently and the show fills the tab.
- `#present` works only in editor mode. `readonly` and audience files always boot into the show.
- Reveal runs with `hash:false, history:false`, so the URL never tracks the slide. To reach slide N in automation, open `deck.html#present` and press ArrowRight N times (state and hidden slides are skipped).
- In the editor, `F5` presents from the start and `Shift+F5` from the current slide.
- Leaving fullscreen (Esc, F, browser UI) ends the show. "Present in this tab" does not use fullscreen.
- A wake lock is requested during the show.

### `doc.present` options

| Field | Default | Effect |
|---|---|---|
| `slideNumber` | `true` | Reveal shows `"<visible idx> / <visible total>"`, counting only paginated slides. Set `false` if a deck draws its own `{{page}}`. Not shown in PDF. |
| `progress` | `true` | Reveal progress bar. |
| `controls` | `false` | Corner arrows. |
| `numberHidden` | `false` | Whether hidden slides take a number. |

`morphSeconds` and `typeWriterSeconds` are covered in `animation.md`.

Reveal config: `embedded`, width/height = `doc.size`, margin 0, minScale 0.1, maxScale 100, `center:false`, default `transition:'fade'`, `touch:false`, `viewDistance:2`.

### Navigation and keys

- Next/Prev skip `stateOf` and `hidden` slides. On a state slide, ← returns to the parent and → continues after the parent. Hidden and state slides are reached only through an element `link` (see `animation.md`).
- Main window (capture phase): `Esc` exits (unless the Reveal overview is open); `S` speaker view; `F` fullscreen; `M` reduce motion; `L` laser; `B` black screen; `→ / PageDown / Space` next (reveals the next step first); `← / PageUp` prev. Other Reveal default keys are not intercepted and bypass the state-aware walk.
- Touch: a horizontal swipe of at least 50 px navigates; swiping past either end exits.
- Reduced motion: localStorage `bento-reduce-motion` = `on|off` (otherwise the OS `prefers-reduced-motion`) skips all transitions and fx. Steps still apply.

### Links in present mode

- Element `link` accepts a slide id or an `http(s)` URL (max 2048 chars). A web URL opens in a new tab (noopener, noreferrer); otherwise the show jumps to that slide.
- `<a href>` in text: only `http(s)` hrefs open; any other href is swallowed. Middle-click is routed the same way. In Offline mode every web link shows a toast instead.
- `validate()` reports a web-URL element link as `broken-link` (error), because it only checks slide ids (`validate.ts`). This is a false positive, and `bento-check --fail-on error` fails on it. Prefer `<a href>` in text for web links, or ignore that finding.

## Speaker notes and presenter view

- `slide.notes` is a required string (non-string becomes `''`). **Plain text only**: rendered via `textContent`, so HTML or markdown shows literally. Newlines are kept (`white-space: pre-wrap`, 24 px; 16 px with fixed-size previews in shells before 1.2.11).
- Limit: 64 KB per slide. Longer notes are dropped by `loadDoc`.
- Empty notes show "— no notes for this slide —".
- The speaker view is Bento's own popup (`window.open('', 'bento-speaker', 'width=1200,height=800')`), not Reveal's notes plugin. A blocked popup only logs a console warning.
- Contents: elapsed timer (click resets it), wall clock, counter `"i / N"` plus `· step/max` on stepped slides, current and next linear slide (or "End of deck"), notes, a thumbnail rail (linear slides only), a grid (`G`), and buttons first/prev/next/last/black/laser/grid/reduce/live/lock. No countdown or target duration.
- Editor (1.3.0): notes are edited in a pane under the canvas (`editor/notespane.ts`), resized from its top edge. Upstream after 1.3.0 (`[Unreleased]`) the pane starts folded, with a notes toggle beside Slideshow (dot = this slide has notes), and the choice is remembered. `render_slides.py` screenshots only `.ed-stage`, so either state works.
- Since 1.2.13 two dividers resize the panes (drag, or focus and arrows/Home/End) and a View menu (eye icon) hides either preview, the notes or the rail. Choices last only while the editor stays open. Older shells have fixed panes.
- Speaker-window keys: `→ PageDown Space n` next; `← PageUp p` prev; `Home`/`End`; `B G L M`; `Esc` closes the grid.
- The view can be opened before the show (Slideshow pill ▴, "Open speaker view"); the show adopts it. This is the recommended order on macOS.
- **Notes travel in every copy of the file.** "Present-only file…" (the readonly package) does not strip notes or comments; it removes only collab secrets. Blank notes in the build script before shipping a hand-out students should not read in full.

## `window.bento` API

Full API exists only in editor mode. Player (readonly) mode exposes `{format, doc, readonly:true}`; audience mode `{format, doc}`; an encrypted deck before unlock `{format, locked:true}`. For automation, open the deck with `readonly` unset.

| Member | Returns / effect |
|---|---|
| `format`, `doc`, `selection` | format string; live doc (getter); copy of selected element ids |
| `read(opts?)` | detached copy of the doc without `collab`; `read({compact:true})` gives compact form. Prefer it over `doc` for inspection. |
| `serialize()` | full `.bento.html` string of the current doc, with a fresh first-page preview. The official way to produce a file in a browser: `loadDoc(json)` then `serialize()`. Does **not** strip `collab` secrets. |
| `loadDoc(json)` | `LoadReport` or `false` (nothing changed). Accepts full or compact JSON, passes the untrusted gate, one undo step. Keeps the open deck's `docId`, `collab`, `readonly`; drops `template`. Report: `{ok, compact, dropped:[{path,reason}], expanded, fitted, findings, refit, laidOut, stacks}` (see `tooling-compact.md`). |
| `compact()` | compact JSON without `collab` |
| `validate(doc?, {measure?, margin?})` | `{ok, counts, findings, measured}`, never mutates. Codes: see `schema.md`. |
| `measure(elementId \| {html, w, fontSize, lineHeight?, h?, …}, {doc?})` | `{height, width, lines}`, plus `fits, overflow` when `h` is given |
| `schema()` | JSON Schema 2020-12 for this version |
| `comments()` | flat list `{slideId, slideIndex, id, anchor, author, at, text, replies[], resolved}`; anchor is `{type:'element',elementId}`, `{type:'point',x,y}` or `{type:'slide'}` |
| `undo()`, `redo()` | |
| `anim`, `i18n`, `sandboxed`, `updates`, `sync` | animation engine, locale, flags, shell update and sync handles |

Not exposed: start show, go to slide, export PDF, export images. The UI button is the only in-app path for exports.

## PDF export

*File ▸ Print or save as PDF…* (File menu = the Bento wordmark), the icon-only toolbar button and `Ctrl/⌘+P` all run `exportPdf()` (`editor/editor.ts`), which calls `window.print()` on a print-only DOM:

- Builds `#bento-print` with one `.bp-page` per **linear** slide (state and hidden slides skipped), rendered static (`svgAsImage`, placeholders hidden).
- Injects `@page { size: 1600px <pageH>px }` with `pageH = round(1600 * doc.size.height / doc.size.width)`, scaling slides by `1600/doc.size.width`. Pages are 1600×900 only for 16:9.
- Calls `window.print()` after 250 ms. An `afterprint` listener removes `#bento-print`; a stale one is removed before each export, so repeated exports are safe.
- Print CSS hides `#app`, `#bento-splash`, `.bento-present-overlay`, `.ed-toast` and shows `#bento-print`.
- **1.3.0 renamed the button.** It is `cmdButton('export-pdf', …)`: `data-cmd="export-pdf"`, title `t('Print or save as PDF…') + ' (' + keys + ')'` ("Print or save as PDF… (CtrlP)" on Windows, `⌘P` on macOS; `editor/commands.ts` `titleFor`). The old title "Export PDF (print)" is gone, so `button[title^="Export PDF"]` matches nothing (≤1.2.13 shells: that title, no `data-cmd`). The title is translated (`pl`: "Drukuj lub zapisz jako PDF…"; locale = `navigator.language` or localStorage `bento-lang`). Select `button[data-cmd="export-pdf"]`, which ignores locale. On a narrow window the button folds into the ⋯ menu (`applyPhoneChrome`); keep the viewport wide (the skill's scripts use 1760 px).

Static renders (PDF, PNG, bento-check, thumbnails) show every `fx.step` and every hover reveal set at once, and run no entrances, count-ups, loops or ken-burns (see `animation.md`). Speaker notes and comments never appear. An element with `hidden: true` (1.3.0, Layers' eye; a hidden frame hides its children) is drawn nowhere, show and exports included (`render.ts`); shells ≤1.2.13 draw it.

### Playwright recipe

1. Serve the deck over a local HTTP server (as bento-check does).
2. Create the context with `locale: 'en-US'`.
3. Click `button[data-cmd="export-pdf"]` (1.3.0+; `button[title^="Export PDF"]` on ≤1.2.13).
4. Wait until `#bento-print .bp-page` count equals the number of linear slides, then at least 250 ms and `document.fonts.ready`.
5. Call `page.pdf({preferCSSPageSize: true, printBackground: true})`.

For screenshots that match present mode: set localStorage `bento-reduce-motion=on` before load, open `deck.html#present`, press ArrowRight. Every element then shows its final frame immediately.

## PNG export

- *File ▸ Export slides as images…* (≤1.2.13: *Save ▾*): PNG or JPEG, scale 1× or 2×, linear slides only. JPEG gets a white matte; PNG keeps transparency. File names `<sanitised title>-page-NN.png|jpg`. "All" uses `showDirectoryPicker` in Chromium, otherwise one download per page 400 ms apart; Safari exports only the current slide.
- Limits: charts drawn from a static SVG snapshot; video/audio as poster or icon; embeds as a placeholder card. **Images with an http(s) `src` draw blank or taint the canvas** (SecurityError toast "links to an image on the web"). Embed images as assets.
- **Inspector Export (1.3.0, `editor/inspector/export.ts`)**, at the foot of the Format tab: the selection, or the current slide when nothing is selected. Scale 0.5/1/1.5/2/3/4× (`SCALES`; the slides dialog still offers 1×/2×), format PNG, JPG or SVG; one download named `<title>[-<element name|type>|-selection][@<s>x].<ext>`. The region is the elements' cover box including rotation, shadow, blur and stroke spill. Hidden elements cannot be exported. **SVG** (`editor/svgexport.ts`) is native vectors, not a `foreignObject`: shapes/charts/svg inlined, text cut into `<text>` runs per rendered line, pictures as `<image>`, formulas as embedded pictures, embedded `@font-face` rules carried; design tools substitute installed fonts. ⋯ *Copy as JSON* puts Bento clipboard JSON (what Ctrl+C writes; `serializeElements`/`serializeSlides`) on the clipboard, not a document. Same section: contrast grade (AA/AAA) and alt text. UI-only, nothing on `window.bento`.
- Headless: `bento-check --png outdir` writes `page-NN.png` per exportable slide at 1× plus `contact.png`, using the same rasteriser (setup in `tooling-compact.md`). bento-check has no PDF option; `convert/cli.mjs` exports only PPTX.

## Readonly and template flags

- `readonly: true` boots player mode: a card, then the show starts from slide 0 with a fullscreen request. Leaving the show returns to a card with Present and "Save a copy" (the copy keeps `readonly`). No editor, no autosave. It is honour-system only: the JSON, including notes and comments, is in the file.
- `template: true`: every open deletes `template`, mints a new `docId` and deletes `collab`.
- Boot precedence: `collab.role === 'audience'` gives audience mode, else `readonly` gives player mode, else the editor.
- `loadDoc` cannot set `readonly` or `template`. Write them into the file's JSON directly.

## Comments

- Stored in `slide.comments[]`: `{id, elementId?, x?, y?, author, text, at (ISO), resolved?, replies?:[{id, author, text, at}]}`. Anchor: `elementId` (a dangling one falls back to the slide), else point `x/y`, else the slide.
- Saved with the file, **never rendered in present, PDF or PNG**. They travel in every shared copy, including the readonly package.
- Gate limits: at most 500 threads per slide and 500 replies; `text` and `author` up to 4000 chars; ids and `elementId` must not contain `" ' < > { } ;`.
- The editor takes the author name from localStorage `bento-author`; new ids are `cmt-…`. `C` toggles comment mode.
- An agent can write review threads into the JSON to flag slides for the lecturer, and read them back with `window.bento.comments()`.

## Audience copies (live broadcast)

"Save audience copy…" sets `collab.role: 'audience'`, blanks `notes`, removes comments and clears `readonly`/`template`. **Hidden slides are kept.** Live broadcast needs an owner-shared deck and the network relay. Never hand-craft `collab` or audience fields.
