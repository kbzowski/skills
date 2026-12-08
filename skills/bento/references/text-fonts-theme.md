# Text, fonts and theme

Covers the `text` element, what survives in `html`, lists, markdown, links in text, `{{fields}}`, fonts, `doc.theme`,
palette/`themeRefs`, icons and table-cell text. Maths in text: see `code-maths.md`. Load paths and gate limits: see `schema.md`.

A file opened from disk does not check element keys: a misspelled key is kept and silently ignored. Run `validate()` after
writing a file. HTML sanitizing happens at render time on every path (editor, present, thumbnails, print); the model keeps
what you wrote, only the rendered DOM is filtered.

## Text element (`type:"text"`)

Editor defaults: `x:340 y:300 w:600 h:120 rotation:0 opacity:1 fontSize:32 fontFamily:FONT_STACK fontWeight:400
color:'#1E2A3A' align:'center' valign:'middle' lineHeight:1.25`, where
`FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"`.

| key | value | render notes |
|---|---|---|
| `html` | string, required | element dropped without it |
| `placeholder` | string | shown dimmed (opacity 0.38) in the editor only when `html` has no text; present and print hide the empty element |
| `fontSize` | px | |
| `fontFamily` | CSS stack, quotes allowed, no `< > { } ;` | empty or missing falls back to `theme.fontFamily` |
| `fontWeight` | 1..1000 | omit it and CSS gets `"undefined"`: browser default applies |
| `lineHeight` | unitless multiplier | same: always write it |
| `letterSpacing` | px | applied only when non-zero |
| `color` | CSS colour | no fallback to `theme.color`: always write it |
| `colorGradient` | `{angle, stops:[{at:0..1, color}], kind?:"radial", cx?, cy?, r?}` | non-empty stops win over `color` (background-clip text, `color` becomes transparent). Write `angle` for a linear one: without it the CSS is invalid and the text is invisible. 1.3.0 (`cssGradient`, kernel `shape.ts`): `kind:"radial"` draws a radial gradient centred at `cx,cy` with radius `r` (box fractions, default 0.5); older shells draw the same stops linearly along `angle`. Stop colours pass the colour gate (`safeGradient`); a rejected one is `transparent`. |
| `align` | `left`/`center`/`right` | |
| `valign` | `top`/`middle`/`bottom` | flex `justify-content` |
| `textStroke` | `{width, color, fill?}` | only `fill:"none"` does anything (hollow glyphs); other values are not a fill colour |

Every text box gets `dir="auto"`, so RTL works per element.

1.3.0 render keys that also apply to text (`render.ts` `visiblePaint`, `flipContent`; older shells ignore them):
`fillHidden:true` draws the text transparent and drops `colorGradient`, `strokeHidden:true` drops `textStroke`,
`flipX`/`flipY` mirror the glyphs inside the box. Leave them out unless intended.

### Overflow and height

- No auto-shrink (font fitting) exists.
- No `overflow:hidden`: excess text spills out. With `valign:middle` it spills up and down, with `top` only down.
  `overflow-wrap: break-word` applies.
- `h` in a file is used as written. Only compact input (`loadDoc`, Replace from JSON) fits `h` omitted or `"auto"`, and
  only compact accepts `md` instead of `html` (`html` wins if both). See `tooling-compact.md`.
- `window.bento.measure({html, w, h?, fontSize?, fontFamily?, fontWeight?, lineHeight?, letterSpacing?})` or
  `measure('<elementId>')` returns `{height, width, lines, fits?, overflow?}` via the real renderer. Omitted fields take
  the editor defaults above (fontSize 32, lineHeight 1.25, centred), so pass every field the element uses.
  `lines = round(height / (fontSize*lineHeight))`.
- `validate()` reports `text-overflow` when measured height exceeds `h` by more than 1 px (fallback fonts if web fonts
  are still loading).

## What survives in `html`

- Allowed tags: `B I U BR SPAN DIV P STRONG EM S CODE UL OL LI H1 H2 A`.
- Every attribute is removed from every tag (`style`, `class`, `id`, `dir`, `color`…). `<span style>`, `<font color>`,
  `<p align>` have no effect. A part of a box cannot have its own colour, size or weight: split it into separate elements.
- Disallowed tags are unwrapped, text kept: `<h3>`, `<mark>`, `<sub>`, `<sup>`, `<small>`, `<font>`, `<blockquote>`,
  `<pre>`, `<table>` become plain text. `<img>` vanishes. Comments are removed.
- `<a>` keeps only `href`, and only a web URL (see Links); otherwise it is unwrapped.
- Normal CSS whitespace: `\n` collapses to a space, runs of spaces collapse. Use `<br>` or `&nbsp;`.
- `html` goes through `innerHTML`: write literal `<`, `>`, `&` in prose as `&lt;` `&gt;` `&amp;` (separate from escaping
  `<` in the script block).
- Typographic quotes „…” and dashes need no escaping.

### Built-in styling (in `em`, relative to the element `fontSize`)

- `ul/ol`: margin 0, `padding-inline-start:1.35em`, markers outside; with `align:center|right` markers go inside, padding 0.
  `li` margin `0.12em 0`; `ul` disc, `ol` decimal, `ul ul` circle (no nested-`ol` style).
- `h1` 1.55em, `h2` 1.25em, weight 700, `line-height:1.15`, margin `0 0 0.2em`; the first child gets `margin-top:0`.
- `code`: monospace, 0.9em, 16 % grey background, padding `0 0.28em`, radius 3px. Not highlighted.
- `a[href]`: `color:inherit` (not `palette.hlink`), underlined.
- `<p>` is not reset: browser default `margin:1em 0` adds about one line around each paragraph. Prefer `<br>` or `<div>`.
- `<b>`/`<strong>` are `bolder`; a single-weight embedded face gets synthesized bold or a fallback.

### Lists

- Write real `<ul><li>…</li></ul>` / `<ol>`. Nest inside the parent `<li>`: `<li>A<ul><li>a1</li></ul></li>`.
- Glyph bullets (`• ` lines) written into JSON stay plain text with no hanging indent. Only the editor turns typed
  `- `/`* ` or glyph lines into real lists.

### Markdown

Raw markdown in `html` is not converted (`**x**` shows literally). `markdownToHtml` runs only for the compact `md` field,
pasted plain text and typing in the editor. It supports:
- `**b**`/`__b__` to `<b>`, `*i*`/`_i_` to `<i>`, `~~s~~` to `<s>`, `` `c` `` to `<code>`, `[caption](https://…)` to `<a>`
  (http/https only).
- `- `/`* ` at line start to a `• ` glyph, 2+ leading spaces to a `◦ ` sub-glyph (glyphs, not `<ul>`).
- Lines joined with `<br>`. No headings, numbered lists, blockquotes or tables.
- Escapes `\* \_ \~ \` \-`; formulas and ``` fences are kept literal.

## Links

- In text: `<a href>` survives only if it matches `^https?://[^\s"'<>]+$` (≤2048 chars, case-insensitive). `mailto:`,
  `tel:`, relative URLs, `#slide`, `javascript:` and `data:` are unwrapped to plain text. Present mode opens the link in a
  new tab (`noopener,noreferrer`); the editor never follows it; offline mode blocks it.
- Element `link` (slide id or http(s) URL) is covered in `animation.md`. An `<a>` inside a text element that also has
  `link` wins.

## Dynamic fields

Text elements only, resolved at render; not in table cells. Pattern
`{{page|pages|title|date|time|author|company|subject|event}}` with optional `:arg`, case-insensitive, spaces allowed.

- `{{page}}`, `{{pages}}`; `{{page:2}}` zero-pads (`06`). Counts slides that are not `stateOf`, not `unnumbered`, and not
  `hidden` unless `doc.present.numberHidden`.
- `{{title}}` = `doc.title`; `{{author}} {{company}} {{subject}} {{event}}` from `doc.meta.*`. Values are HTML-escaped.
- `{{date}}`/`{{time}}` show the viewer's current date/time, not a fixed one. Bare form uses the viewer's locale.
- `{{date:…}}` tokens: `YYYY YY MMMM MMM MM M DD D HH H hh h mm ss A a`, longest first; `[literal]` escapes words.
  Month names come from the viewer's browser locale. In Polish `MMMM` is nominative, so `{{date:D MMMM YYYY}}` renders
  "20 październik 2026", which is wrong. In decks in Polish or another inflected language use `DD.MM.YYYY` or plain text.

## Fonts

### Built-in faces (no bytes in the file)

| asset key | face | starter-deck entry |
|---|---|---|
| `builtin:fraunces-900` | Fraunces Black, weight 900 only, `opsz` 9..144, latin subset | `{family:'Fraunces', asset:'builtin:fraunces-900', weight:'900'}` |
| `builtin:instrument-sans` | Instrument Sans variable, wght 400..700, latin subset | `{family:'Instrument Sans', asset:'builtin:instrument-sans', weight:'400 700'}` |

Add the entry to `doc.fonts` to use the family. Both faces lack `ą ć ę ł ń ś ź ż` and their capitals (only `ó/Ó`
present); missing glyphs fall back per character, so text mixes fonts. For decks in Polish or another language with
non-ASCII letters, embed a latin-ext font or use a system stack (Segoe UI, Roboto, Arial, Georgia cover Polish).

### Embedding a font

`doc.fonts: [{family, asset, weight?, style?}]`; each entry becomes
`@font-face{font-family:"<family>";src:url("<data>");font-weight:<weight|normal>;font-style:<style|normal>;font-display:swap}`.

- `asset` is a bare key into `doc.assets` (`"asset":"inter-latinext"`), not `"asset:inter-latinext"`. With the prefix the
  face silently fails to load and validate reports `missing-asset`.
- The asset value must be a `data:` URI; a URL is skipped and the family falls back silently.
- `weight`/`style` must be strings (a number is dropped and the face loads as `normal`) inserted into CSS: `"400"`, `"700"`, `"400 700"` (variable range), `"italic"`. A value with
  `" ' < > { } ;` or over 64 chars is dropped. An entry without `family` and `asset` is dropped.
- One entry per face file; a static family needs one entry per weight/style with the same `family`. The editor's
  "＋ Embed font file…" reads weight/style from the file.
- On save, an embedded asset byte-identical to a built-in face is replaced by its `builtin:` key.
- Reference the family in a stack, quoted if it has spaces: `"'Inter', 'Segoe UI', sans-serif"`.
- `validate()` gives `font-not-embedded` (info) when a stack's first family is neither in `doc.fonts` nor a known system
  family. It checks `theme.fontFamily`, `theme.codeFontFamily` (1.3.0), `theme.headingFamily` and element stacks.
- An embedded family works in any stack, `theme.codeFontFamily` included: `@font-face` is document-wide.

Editor picker stacks (safe system fonts): System UI, Helvetica, Verdana, Trebuchet, Georgia, Palatino, Times, Monospace,
Impact.

## Theme (`doc.theme`)

Fields: `background`, `color`, `accent`, `fontFamily` (required), `codeFontFamily?` (1.3.0), `headingFamily?`,
`palette?{bg2,tx2,accent2..accent6,hlink,folHlink}`, `chartPalette?: string[]`, `table?: Partial<TableStyle>`,
`codePalette?` (see `code-maths.md`), `tokens?` (1.3.0, see Design tokens).

What the renderer does with them:
- `fontFamily`: fallback for text and table when the element has none, and for code when `codeFontFamily` is also
  absent. The only render-time use of the theme body font.
- `codeFontFamily`: fallback for code elements only (`render.ts` `codeFontStack`); details in `code-maths.md`.
- `accent`: present-overlay accent (`--bento-accent`; on 1.2.13 an invalid value falls back to `#f7a600`); seeds the
  derived chart palette when `chartPalette` is absent.
- `background`: not a slide fallback. A slide paints only `slide.background`; give every slide its own. An invalid
  theme background is cleared to `''` on open.
- `color`: not a text fallback; every text element needs its own `color`.
- `chartPalette`, `table`: used only when the editor inserts a chart/table. JSON-written charts and tables carry their
  own colours.
- `headingFamily`: not used by the renderer. `<h1>/<h2>` use the element font; set heading fonts per element.
- The viewer's light/dark chrome preference is not in the document and does not invert slides.

### Palette slots and `themeRefs`

- Slots: `bg1 tx1 bg2 tx2 accent1..accent6 hlink folHlink`. `bg1=theme.background`, `tx1=theme.color`,
  `accent1=theme.accent`; `bg2 = palette.bg2 ?? theme.color`, `tx2 = palette.tx2 ?? theme.background` (swapped),
  `accent2..6 = palette.accentN ?? theme.accent`; `hlink`/`folHlink` have no default.
- Element, slide or layout `themeRefs: {"<dotted.path>": "<token>"}`. Token = slot with an optional lightness shift:
  `accent1`, `accent1 -20%`, `tx1 +40%` (clamped to ±100). Paths: `"color"`, `"fill"`, `"fillGradient.stops.0.color"`.
  At most 64 refs per holder.
- The shift moves HSL lightness toward white (+) or black (−) in proportion to the room left. It works only on hex bases
  (`#rgb/#rgba/#rrggbb/#rrggbbaa`, alpha kept); other values pass unchanged.
- The literal must exist: refs only overwrite an existing string, never create one. Write both
  `"color":"#123456"` and `"themeRefs":{"color":"tx1"}`. Boot re-derives every literal once, so a stale literal is fixed
  on open. validate codes: `theme-ref-malformed`, `-unknown-slot`, `-dangling`, `-stale`.
- 1.3.0 keeps the field's own opacity (`palette.ts` `keepAlpha`): when the slot colour has no alpha, the alpha of the
  current literal (`#rrggbbaa`, or `rgba()` with a < 1) is carried onto the re-derived one (`rgba()` stays `rgba()`).
  Older shells re-derive it opaque. To stop them, 1.3.0 appends ` /a` to such a ref (`"color":"accent1 /a"`,
  `canonicalAlphaRefs`, on every derive pass, so also on open); older parsers reject that token and leave the literal
  alone. Write ` /a` yourself on translucent linked fields, or the first open in 1.3.0 changes the file.
- Gated input (paste, `loadDoc`, Replace from JSON; not a file open) keeps a ref only when its first path segment is a
  bindable key (`untrusted.ts` `TOKEN_KEYS`): `fill fillGradient fills stroke strokeWidth strokeGradient strokes
  strokeDashes radius radii opacity color colorGradient textStroke fontSize fontFamily fontWeight letterSpacing
  lineHeight shadow blur backdropFilter layout w h style`; on a slide only `background`.

### Design tokens (1.3.0, `slides/src/tokens.ts`)

- `theme.tokens = {modes?: string[], mode?: string, set: {"<name>": {type, values: {"<mode>": value}}}}`; `type` is
  `color number fontSize opacity fontFamily shadow`; no `modes` = the single mode `default`. Value = active mode, else
  the first mode that has one.
- Bind with `themeRefs: {"<path>": "$<name>"}` (name: letter, then `[\w.-]`, ≤64). Same paths as palette refs, so a
  text's `color`, `fontSize`, `fontFamily`, `fontWeight`, `lineHeight`, `letterSpacing` and a code element's
  `color`/`fontSize`/`fontFamily` can follow a token. A colour token keeps the field's alpha.
- On open nothing has "moved" (`derive.ts` `deriveMemory`), so a bound literal that differs from its token is taken as
  a hand edit: the binding is dropped and the literal kept. Always write the literal equal to the token value.
  Writes are refused when the element gate would reject or alter the value.
- validate: `token-unknown` (warning) for a `$name` missing from `theme.tokens.set`. Older shells draw the literal; their
  parser rejects `$name` (validate `theme-ref-malformed`, dropped by their paste/`loadDoc` gate).

## Icons

No icon element or icon reference in text exists; the editor's toolbar icons are not exposed to documents. Use an `svg`
element (markup or `asset:` key) or a shape.

## Table cells

Cell keys: `html`, `align` (`left`/`center`/`right`), `color`, `bg`, `bold`. Cell `html` uses the same sanitizer but gets
no `{{fields}}`, no maths and no list styling. Cells have `overflow:hidden`, `word-break:break-word`,
`vertical-align:middle`, `dir="auto"`; header row and `bold` cells weigh 700, others 400. Table structure: see
`charts-tables-shapes.md`.
