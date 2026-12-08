# Schema: document, slide and element fields, sanitizer rules, load paths, validate codes

Applies to app 1.3.0 (format `bento/slides` version 1). The machine-readable reference is `schema/slides.json`
in the repo or `window.bento.schema()`; `docs/format.md` there is stale (lists 7 element types; there are 9), though
its 1.3.0 additions (frames, tokens, components, stacks) match the source.

## Contents
1. Load paths (file vs loadDoc)
2. Sanitizer rules and limits
3. Document
4. Slide
5. Elements (common fields, per type, fx)
6. validate() codes
7. Minimal document

## 1. Load paths

| Path | Compact expanded | Unknown keys | Element sanitizer |
|---|---|---|---|
| File on disk (`#bento-doc` at boot, `parseDoc`) | **no** | kept | no (render-time sanitizers only) |
| `window.bento.loadDoc(json)`, *File ▸ Replace from JSON…* (wordmark menu, under Advanced), `bento-check doc.json` | yes, if `"compact": true` | **dropped and reported** | yes |

**A script that writes the file must write the full form.** Compact JSON in the file is never expanded; see
`tooling-compact.md`.

What boot (`parseDoc`) does with the file:
- Requires `format === "bento/slides"` and a non-empty `slides` array; otherwise the shell **silently boots the
  starter deck**. Non-object slides are dropped; zero surviving slides = starter deck.
- Deletes `$schema`, mints `docId` if missing. `template: true` → flag deleted, new `docId`, `collab` deleted.
- Repairs missing or wrong-typed fields (`fillRequired`): `title` "Untitled", `version` 1, `size` 1280×720,
  `theme` and its 4 keys (`background #FFFFFF`, `color #1E2A3A`, `accent #F7A600`, `fontFamily` = default
  stack); per slide `id` (uid), `background` "#FFFFFF", `transition` "fade", `elements` [], `notes` "";
  a table's missing `style` from the theme. Write all of these explicitly anyway: the defaults are rarely
  wanted, and shells < 1.2.6 (the 1.2.5 decks) do not repair and hang on the splash; < 1.2.9 do not fill table `style`.
- **Silently drops an element** that is not an object, has a non-string `type`, or lacks a required key
  (`undefined`/`null`):

  | type | required keys |
  |---|---|
  | text | `html` |
  | shape | `shape`, `fill` (also for `line`) |
  | image | `src` |
  | chart | `option` |
  | table | `columns`, `rows` |
  | media | `kind`, `src` |
  | svg, embed, code | none |

  Unknown element types are kept on disk (forward compat) but dropped by loadDoc.
- `guardOpenedDoc` (`restoregate.ts`) clears a slide/layout/theme `background` that fails the colour rule to `''`,
  trims `fonts` entries failing the CSS-value rule and (1.3.0) normalises `theme.tokens` by the loadDoc rule
  (§5 Design tokens). Nothing else is checked.
- Then boot runs one `derive` pass (`derive.ts`, `main.ts bootWith`; editor, player and audience alike), in this
  order: palette refs, token refs, component copies, frame layout, connector routes, stack fallbacks. It rewrites
  literals in memory (not an edit; saved with the next save). It does not expand compact input and does not
  recompute booleans. Its rules for hand-written files are in §5 under each feature.
- `rotation` and `opacity` are not filled: write `0` and `1`, or the element renders with a broken frame.
- `h` must be a number in a file; `"auto"` exists only in compact input (morph does arithmetic on it).

What loadDoc does:
- Runs the sanitizer (§2) on full and compact input alike; it drops bad keys/elements, never the whole doc.
- Keeps the open deck's `docId`, `collab`, `readonly`; always drops the input's `template`. A deck cannot be turned
  into a player (`readonly`) or template through loadDoc; edit the file JSON instead.
- Returns `false` (not a document, nothing changed) or a report; see `tooling-compact.md`.

## 2. Sanitizer rules (loadDoc, paste, collab ops)

"Validates against the schema" = "loads with nothing dropped"; both come from the same tables (`untrusted.ts`).
- Numbers: numeric strings coerced (`"12"` → 12); non-finite or out of range → key **dropped**, not clamped.
- Enums: exact string match or dropped. Unknown key → dropped (`unknown key for a <type> element`).
- Nested object missing a required sub-key → dropped whole: shadow needs `blur,color`; gradient `stops`; stop
  `at,color`; textStroke `width,color`; crop `x,y,scale`; fx.loop `type`; connector end `el`; hover `type`;
  table row `cells`; column `w`.
- **Arrays are all-or-nothing**: one invalid entry drops the list (table rows/cells/columns, gradient stops,
  speeds, comments). One bad table cell → table loses `rows` → element dropped.
- Element without a valid `id` → dropped. id-like strings (`id`, `morphId`, `role`, `group`, `groupId`,
  `showOnHover`, `stateOf`, `asset`, `preset`): ≤200 chars, none of `" ' < > { } ;`.
- **Colour rule** (colours, shadow, stops, table colours, `codePalette`, `palette`, `chartPalette`): ≤64 chars,
  only `[#a-zA-Z0-9(),.%\s/-]`, no `url(`, `expression`, `@`, `\`. Keep colours under 48 chars (render falls back
  beyond). Shells ≥ 1.2.10 also refuse at render `url(`, `image(`, `image-set(`, `cross-fade(`, `element(`,
  `paint(`, `env(`, `attr(` and **`var(`**: `"var(--accent)"` passes loadDoc but renders as the fallback. Chart
  option strings containing such functions are blanked.
- Shape `fill`/`stroke` (paint): colour rule, `url(#id)` / `url("#id")`, or `none`.
- Slide `background`: colour rule at 200 chars, so `linear-gradient(...)` works; `url(...)` does not (also cleared
  on boot and re-checked at draw time).
- `fontFamily`: ≤300, no `< > { } ;` (quotes allowed).
- Path `d` / `fx.loop.path`: only `MmLlHhVvCcSsQqTtAaZz0-9 , . + - e E` and whitespace, ≤64 KiB.
- `src`/`poster`: `data:`, `asset:`, `blob:`, `http(s):`, or a bare relative path without `" ' < > { } ;`.
- `image.fit`/`media.fit` render only `contain|cover|fill|none|scale-down` (1.2.13).
- Chart `option`: plain JSON, ≤20 000 nodes, depth ≤12, strings ≤64 KiB, finite numbers; any violation drops
  the whole option → element dropped.
- `themeRefs`: invalid entries silently skipped, empty map dropped. Since 1.3.0 an entry (palette slot or `$token`)
  survives only if the path's first segment is one of `fill fillGradient fills stroke strokeWidth strokeGradient
  strokes strokeDashes radius radii opacity color colorGradient textStroke fontSize fontFamily fontWeight
  letterSpacing lineHeight shadow blur backdropFilter layout w h style` (`TOKEN_KEYS`); on a slide only
  `background`. Refs into a chart `option` or `html` are dropped. Embed `doc`: `collab`/`docId` stripped.

**Limits**: slides 500 · elements/slide 5000 · assets 2000 · asset 32 MiB · html/notes/code content 64 KiB · svg
markup 4 MiB · svg css 128 KiB · table rows 2000 · cols 200 · comments 500 · gradient stops 64 · speeds 2000 ·
shadow array 16 · prose (name, groupName, alt, placeholder, meta, comment text) 4000 · fill/stroke layers 16 ·
tokens 500, modes 16 (names ≤64) · boolean nesting 8.

## 3. Document

| Key | Type / allowed | Notes |
|---|---|---|
| `$schema` | string | saved files put `"https://bento.page/schema/slides.json"` first; safe to write |
| `format` | `"bento/slides"` | required |
| `version` | integer ≥1 | write 1 |
| `docId` | string ≤200 | omit for a new deck; never change on edit |
| `title` | string ≤4000 | |
| `meta` | `{author,company,subject,event,keywords}` strings | feeds `{{author}}` etc. (`text-fonts-theme.md`) |
| `size` | `{width,height}` 1..100000 | default 1280×720 |
| `theme` | object, below | |
| `present` | `{slideNumber?,controls?,progress?,numberHidden?: bool, morphSeconds?, typeWriterSeconds?}` | `morphSeconds` default 0.65, clamped 0.1..6; `typeWriterSeconds` s/char, default 0.08, 0.08..1 (≥1.2.10); `numberHidden`: hidden slides keep page numbers |
| `slides` | Slide[] 1..500 | required |
| `layouts` | Slide[] ≤500 | custom layouts |
| `assets` | `{key: string}` | data: URI or raw SVG, referenced as `"asset:<key>"` |
| `fonts` | `[{family, asset, weight?, style?}]` | `weight`/`style` are **strings**; `asset` = assets key or `builtin:fraunces-900` / `builtin:instrument-sans` |
| `readonly` | bool | player file |
| `template` | bool | every open = new deck |
| `blobs`, `modified`, `collab` | | runtime; never author |
| `compact` | `true` | input only (loadDoc) |

Any other top-level key → `unknown-key` warning.

**theme**: `background`, `color`, `accent`, `fontFamily` (required) · `headingFamily?` (**not rendered**; set the
heading font per text element) · `palette?` `{bg2,tx2,accent2..accent6,hlink,folHlink}` · `chartPalette?`
colour[] ≤64 (absent = derived from accent) · `table?` partial TableStyle (defaults for new tables only) ·
`codePalette?` `{c,s,n,k,f,p,a,d}` · `codeFontFamily?` (1.3.0, ≤300; font of code elements without their own;
absent = `fontFamily`; new decks get the monospace stack) · `tokens?` (1.3.0, §5 Design tokens). Meaning of
palette, refs, code colours and fonts: `text-fonts-theme.md`, `code-maths.md`.

## 4. Slide

| Key | Type | Default |
|---|---|---|
| `id` | id string | required |
| `background` | colour ≤200 (gradient OK) | "#FFFFFF" (file) / theme.background (compact) |
| `transition` | `none\|fade\|slide\|zoom\|morph` | "fade" |
| `elements` | Element[] ≤5000; array order = z (first = back) | [] |
| `notes` | string ≤64 KiB | "" |
| `name` | string | |
| `stateOf` | parent slide id | state slide |
| `hidden` | bool | out of show and PDF, reachable by link |
| `unnumbered` | bool | in the walk, takes no page number |
| `hover` | `{type: "focus-group"\|"reveal", dim?: 0..1, default?: string}` | an object, not a string |
| `comments` | `[{id,elementId?,x?,y?,author,text,at,resolved?,replies?:[{id,author,text,at}]}]` | editor only |
| `themeRefs` | `{background: token}` | |

Behaviour of states, hidden, unnumbered and hover: `animation.md`.

## 5. Elements

Nine types: `text shape image svg chart table media embed code`.

### Common fields
| Key | Range | Notes |
|---|---|---|
| `type`, `id` | required | `id` unique per slide |
| `x`, `y` | -1e6..1e6 | |
| `w`, `h` | 0..1e6 | numbers only in a file |
| `rotation` | -3600..3600 deg | write 0 |
| `opacity` | 0..1 | write 1 |
| `morphId` | id string | morph key = `morphId \|\| id`; unique per slide |
| `shadow` | `{x?,y?,blur,color}` or array ≤16 | |
| `blur` | 0..1000 px | survives PDF |
| `blend` | CSS mix-blend-mode, ≤64 | e.g. `screen`, `multiply` |
| `backdropFilter` | 0..1000 px | screen only, dropped in print/PDF |
| `fx` | below | |
| `link` | slide id or `http(s)://` URL (≤2048) | URL opens a new tab; `javascript:`/`data:` are not links |
| `group`, `groupId`, `showOnHover`, `role` | id strings | |
| `locked` | bool | editor lock only (≥1.2.11); present/print/export ignore it; handy for a full-slide background; a locked frame locks its children |
| `hidden` | `true` | 1.3.0, Layers eye: not drawn on canvas, thumbnails, show, print, preview; a hidden frame hides its children. Shells < 1.3.0 **draw it**. Not the slide `hidden` |
| `fillHidden` `strokeHidden` `shadowHidden` `blurHidden` | `true` | 1.3.0: that paint is not drawn, its value kept (`model.ts visiblePaint`); on a line `strokeHidden` hides its colour. Older shells draw it |
| `flipX`, `flipY` | `true` | 1.3.0: content mirrored about the box centre, box unchanged. Older shells draw unmirrored |
| `keepAspectRatio` | bool | any element since 1.3.0: `true` = resize keeps proportions; an image reads absent as `true` |
| `name`, `groupName` | string ≤4000 | 1.3.0, Layers display names only (`groupName` on every group member) |
| `alt` | string ≤4000 | 1.3.0: rendered as `role="img"` + `aria-label` on shape, image, svg, chart only (`render.ts ALT_TYPES`) |
| `parentId`, `sizing` | | frame membership, §5 Frames |
| `component` | | §5 Components |
| `themeRefs` | `{propPath: token}` | palette slot or `$token`; `text-fonts-theme.md`, §5 Design tokens |

### text (required `html`)
`html` ≤64 KiB · `fontSize` 0..4000 · `fontFamily` (absent = `theme.fontFamily`, a good way to keep one stack in
one place) · `fontWeight` 1..1000 (number) · `color` · `align` left|center|right · `valign` top|middle|bottom ·
`lineHeight` 0..100 · `letterSpacing` -1000..1000 px · `placeholder` (editor only, when html empty) ·
`colorGradient` `{angle?, stops:[{at 0..1, color}]}` (wins over `color`) · `textStroke`
`{width 0..1000, color, fill?}` (`fill:"none"` = hollow). Editor defaults: fontSize 32, fontWeight 400, align
center, valign middle, lineHeight 1.25, color #1E2A3A. HTML allowlist: `text-fonts-theme.md`.

### shape (required `shape`, `fill`)
`shape` rect|ellipse|triangle|arrow|line|path · `fill` paint · `fillGradient` (wins over fill) · `stroke` paint ·
`strokeWidth` 0..1e4 · `radius` (rect) · `strokeStyle` solid|dashed|dotted (wins over legacy `strokeDash`) ·
`lineStart`/`lineEnd`: `none arrow dot bar arrow-open triangle triangle-open diamond diamond-open square circle-open`
· `heads: 2` (only value; double-headed `arrow`) · `d` + `pathBox [x,y,w,h]` (exactly 4 numbers) · `from`/`to`
`{el, side?: auto|top|right|bottom|left}` (target on the same slide). Defaults: fill #F7A600, stroke
"transparent", strokeWidth 0, radius 12 for rect else 0. Drawing rules: `charts-tables-shapes.md`. 1.3.0 adds
`strokeDashes` `strokeAlign` `strokeGradient` `radii` `fills` `strokes` (§5 Paint), `layout` (§5 Frames), `bool`
(§5 Booleans).

### image (required `src`)
`src` · `fit` contain|cover|fill (default contain) · `radius` · `keepAspectRatio` (editor resize only) · `crop`
`{x 0..1, y 0..1, scale 1..64}` all required; the renderer clamps `scale` to 8 (`charts-tables-shapes.md`).

### svg (no required keys)
`asset` (assets key **without** the `asset:` prefix) · `markup` ≤4 MiB · `css` ≤128 KiB (scoped to the element).
Markup passes a tag allowlist (disallowed elements removed whole) and an attribute allowlist plus `aria-*`/`data-*`.
`data-*` names reserved to the shell (`data-el-id`, `data-flip-id`, `data-bento*`) and, from 1.2.12, every family
Reveal.js reads (`data-preview*`, `data-background*`, `data-src`, `data-id`, `data-index*`, `data-state`,
`data-fragment*`, `data-notes`, `data-transition*`, `data-auto-animate*`, `data-autoslide`, `data-layout` …) are
removed. A diagram whose `<style>` selects `[data-state]` or `[data-id]` loses that styling; use classes.

### chart (required `option`)
`option` plain JSON (charts-lite subset) · `preset` id string (bar|line|pie|scatter by convention) · `source`
`{tableId}` live-binds to a table on the slide. Details: `charts-tables-shapes.md`.

### table (required `columns`, `rows`)
`columns [{w}]` fractional weights ≤200 · `rows [{cells:[{html?, align?, color?, bg?, bold?}]}]` ≤2000 · `header`
bool · `style` `{headerBg, headerColor, zebra?, borderColor, borderWidth 0..1000, cellPadX, cellPadY, fontSize,
fontFamily?, color, radius}`. Defaults: headerBg #1E2A3A, headerColor #FFFFFF, zebra rgba(30,42,58,0.05), border
rgba(30,42,58,0.14)/1, pad 16/11, fontSize 18, color #1E2A3A, radius 10.

### media (required `kind`, `src`)
`kind` video|audio · `src` · `poster` · `fit` · `radius` · `autoplay` `loop` `muted` `controls` bools. Defaults:
controls true, muted = (video), loop/autoplay false, radius 8 video / 12 audio, size 560×315 / 460×56.

### embed (no required keys)
`app` string (`web`, `bento/dash`, …) · `view` raw `<svg>` markup or `"asset:<key>"`, ≤4 MiB: the static render
that always paints (missing → error) · `doc` source JSON or `asset:` string · `url` http(s) only (app `web`) ·
`live` bool: sandboxed iframe, only online with the offline switch off.

### code (no required keys)
`content` ≤64 KiB · `fontSize` · `fontFamily` (absent or `""` = `theme.codeFontFamily`, else `theme.fontFamily`;
`render.ts codeFontStack`; shells < 1.3.0 skip `codeFontFamily`. The editor inserts `ui-monospace, 'SFMono-Regular',
'Berkeley Mono', 'Menlo', 'Consolas', monospace`, so write `fontFamily` or `theme.codeFontFamily`) · `color` (#1E2A3A) · `align` (left) · `valign` (**middle**) · `lineHeight` 1.25 ·
`grammarName`, `themeName` (≤64, no `"'<>{};`) · `grammarAssetId`, `themeAssetId`. No `fontWeight`, no `html`.
Behaviour: `code-maths.md`.

### fx (any type; present mode only)
| Key | Values |
|---|---|
| `enter` | fade-up\|fade\|fade-down\|slide-left\|slide-right\|slide-up\|slide-down |
| `enterDur` | 0..600 s (default slide-* 0.75, fade-* 0.55) |
| `order` | -1e4..1e4 (equal = together) |
| `step` | 0..1e4; ≥1 = hidden until the n-th → |
| `countUp` | bool |
| `typeWriter` | bool, code elements only (≥1.2.10) |
| `ambient` | `"kenburns"` |
| `ken` | `{dir: drift\|out\|in, scale 0..100, duration 0..3600}` |
| `loop` | `{type: dash-march\|motion-path (req), path, duration, delay, distance, ease, speeds:[0.001..1000]}` |

Unknown fx keys → `unknown-key`. Semantics: `animation.md`. Shells 1.2.5 and 1.2.9 keep `fx.typeWriter`,
`present.typeWriterSeconds` and `locked` as unknown keys and ignore them.

### 1.3.0 design features
All additive: a shell < 1.3.0 keeps the keys and draws the plain fields next to them. parseDoc keeps every key
as written; the boot `derive` pass (§1) then rewrites derived values. loadDoc sanitizes each key below by its
rule in `untrusted.ts`; `validate()` checks none of them except `token-unknown`.

**Paint (shape).** Gradient object (`fillGradient`, `strokeGradient`, text `colorGradient`, layer `gradient`):
`{angle, stops, kind?: "radial", cx? cy? -10..10, r? 0..100}`; radial centre and radius are box fractions,
default 0.5 (`kernel/src/shape.ts radialGeom`); older shells draw a radial gradient as linear along `angle`.
- `strokeDashes [dash, gap]` 0..1e4, exactly 2 numbers; wins over `strokeStyle` (what older shells draw).
- `strokeAlign` inside|center|outside; absent = inside on rect/ellipse/triangle, centred on path/arrow.
- `strokeGradient` wins over `stroke` (a line's `fill`), which stays the solid fallback.
- `radii [tl, tr, br, bl]` 0..1e5, rect only, exactly 4; wins over `radius`; keep `radius` = the largest corner
  (older shells draw it).
- `fills [{color, gradient?, hidden?, blend?}]`, `strokes [{color, width, align?, dashes?, hidden?, gradient?,
  blend?}]`, bottom first, ≤16 layers; `color` uses the shape paint rule; `blend` only from the CSS
  mix-blend-mode word list. One bad layer drops the whole list. Use only with ≥2 layers. `fill` stays required:
  boot (`stacks.ts mirrorStacks`) copies the top visible layer into `fill`/`fillGradient` and `stroke`/
  `strokeWidth`/`strokeAlign`/`strokeDashes`/`strokeGradient` (a line's stroke colour into `fill`); no visible
  stroke layer sets `strokeWidth` 0. Refs per layer: `themeRefs["fills.1.color"]`.

**Frames (auto layout).** A frame is a `shape:"rect"` (with `fill`, `"transparent"` for none) carrying
`layout {dir: row|col|grid, gap 0..1e5, pad [t,r,b,l] 0..1e5, justify?: start|center|end|space-between,
align?: start|center|end|stretch, cols? 1..64 (grid, default 2), clip?, hug?, wrap?}`; loadDoc drops `layout`
without `dir`, `gap` and `pad`. A child names it with `parentId` (same slide) and may carry `sizing {w?, h?:
fixed|fill, minW?, minH? 0..1e5}` (fill = share the free space; `min*` = size a fill child counts as when a
`wrap` line breaks). Boot (`layout.ts layoutAll`) writes every child's `x/y/w/h` and, with `hug`, the frame's
size (a wrapping frame keeps its main size and hugs across); nested frames work. Still write all four numbers on
every child. Order along the main axis = the children's current `x` (row) or `y` (col), ties by array order; a
grid reads the nearest cell; `wrap` reads line by line. So give children increasing positions, or all the frame's
`x/y` and rely on array order. Boot never reorders the array: put children after their frame or they paint under
it. A `parentId` naming no frame, or a cycle, is deleted with `sizing`. `clip` is drawn as a clip-path; older
shells lose only `clip` and draw the written boxes.

**Design tokens.** `theme.tokens {modes?: string[], mode?: string, set: {name: {type, values: {mode: value}}}}`.
`type`: `color` (shape paint rule), `number` (any dimension), `fontSize`, `opacity` (0..1), `fontFamily` (text
fontFamily rule), `shadow` (`{x?, y?, blur, color}`). Numbers finite, |v| ≤ 1e6. Without `modes` the one mode is
`"default"`, so values are `{"default": …}`; `mode` absent = first mode; a value missing in the active mode falls
back to the first mode that has one. Names `^[A-Za-z][\w.-]{0,63}$`, no `Object.prototype` names. guardOpenedDoc
(file) and loadDoc drop malformed tokens and values, and drop `tokens` if nothing is left. Bind with
`themeRefs {"<path>": "$name"}` on an element (paths under `TOKEN_KEYS`, §2, e.g. `radius`, `shadow`,
`layout.gap`, `layout.pad.0`, `fills.0.color`) or `{"background": "$name"}` on a slide. **Write the literal equal
to the token's value in the active mode.** Boot treats the tokens as unmoved, so a bound literal that differs is
read as a hand edit: the ref is deleted and the literal kept (`tokens.ts syncTokenRefs`). Colours compare
case-insensitively and keep the literal's own alpha. The same applies to `mode`: switching it in the file
rewrites nothing; rewrite the literals too. A value the property's gate would reject is never written.
`validate()`: `token-unknown` (warning) for `$name` not in `set`.

**Components.** `component {id, key, main?: true, over?: string[], off?: [dx, dy], sig?: /^[0-9a-z]{1,16}$/}`;
loadDoc needs `id` and `key`. Elements sharing `id` with `main: true` are the main (first such group in slide
order; layouts ignored); every other set with that `id` is a copy, one instance per `groupId` per slide, and
`key` pairs each copy element with a main element. Boot (`components.ts syncComponents`): a copy whose `sig`
is absent reads the main as unmoved, so every differing key is added to `over` and kept. Write a copy as a
clone of the main with `sig: "reset"` and no `over` to make it take every key from the main (keys absent on the
main are deleted), except `id groupId groupName name component x y morphId parentId sizing locked hidden`. With
`off`, a copy's `x/y` = main + `off`; without it the written position stays. Detach = delete `component`.
Older shells see ordinary grouped elements.

**Booleans.** A `shape:"path"` whose `d` + `pathBox` hold the computed outline (all any shell draws), plus
`bool {op: union|subtract|intersect|exclude, shapes: [≥2 shape elements]}` with the operands in slide
coordinates. Nothing recomputes `d` on open or render (only the editor's combine/change/release,
`editor/booleans.ts`), so hand-written `bool` with a wrong `d` draws the wrong `d`. loadDoc sanitizes each
operand as a full element (id and shape required keys); a non-shape or invalid operand drops `bool` (the path
stays); nesting ≤8; `component parentId sizing layout locked` are stripped from operands.

## 6. validate() codes

`window.bento.validate()` and bento-check. `ok` = zero errors. Without a DOM, `measured:false` and the overflow
checks are skipped.

**error**
- `duplicate-id` (per slide), `morph-key-collision`, `broken-state-parent`, `embed-missing-view`
- `missing-asset`: `asset:` refs in src/asset/poster/view, fonts, unknown `builtin:`
- `broken-link`: link to a missing slide id. Since 1.3.0 http(s) URLs pass (`isWebUrl`); shells ≤ 1.2.13 still
  flag them (false positive)

**warning**
- `unknown-key` (doc/slide/element/fx), `overridden-enter-fx`, `entrance-on-motion-path`, `dangling-connector`,
  `embed-remote-view`, `embed-live-no-url`, `chart-key-ignored`
- `theme-ref-malformed`, `theme-ref-unknown-slot`, `theme-ref-dangling`, `token-unknown` (1.3.0)
- `out-of-canvas` for text/table ("cropped when presenting")
- `dash-march-no-dash`: needs a visible stroke and `strokeStyle` dashed/dotted
- `text-overflow`: gives the need, e.g. "Text needs 143px but the box is 130px tall — overflows by 13px (1 lines)",
  path `h`; `table-overflow`: rows exceed `h`, path `h` (both measured, DOM only)

**info**
- `out-of-canvas` for other types (deliberate bleed)
- `past-margin`: text/table past the 96 px margin (scaled by width/1280); ignores items < 3 % area and ≥ 90 % full-bleed
- `inert-countup`, `unreachable-hidden-slide`, `theme-ref-stale`
- `font-not-embedded`: first family not in `doc.fonts` and not a system family; checks `theme.fontFamily`,
  `theme.codeFontFamily`, `theme.headingFamily` and text and (1.3.0) code element `fontFamily`
- `collab-secrets-present`: any `collab` key; every deck opened from disk carries `collab.ownerPriv`, so it always
  fires there. Harmless for local decks

## 7. Minimal document

parseDoc accepts `{"format":"bento/slides","slides":[{}]}`; schema-valid minimum is
`{"format":"bento/slides","slides":[{"id":"s1"}]}`. Write the full form for a file on disk (nothing to repair):

```json
{"$schema":"https://bento.page/schema/slides.json","format":"bento/slides","version":1,"title":"Deck",
 "size":{"width":1280,"height":720},
 "theme":{"background":"#101418","color":"#F2F0EA","accent":"#FF9E8A","fontFamily":"system-ui, sans-serif"},
 "slides":[{"id":"s1","background":"#101418","transition":"none","notes":"",
   "elements":[{"id":"t1","type":"text","x":96,"y":260,"w":1088,"h":160,"rotation":0,"opacity":1,
     "html":"Hello","fontSize":88,"fontWeight":800,"color":"#F2F0EA","align":"left","valign":"top","lineHeight":1.1}]}]}
```
`fontFamily` is omitted on the text on purpose (= theme font).
