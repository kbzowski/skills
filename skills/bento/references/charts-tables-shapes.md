Charts (charts-lite), tables, shapes (gradients, stacks, stroke alignment, flips, frames, booleans, hidden elements), lines, paths, connectors, image crop, `fx.countUp`, z-order, grouping and locking.

## Charts (`type:"chart"`)

Fields: `option` (required), `preset` (`bar|line|pie|scatter`, editor panel only), `source:{tableId}`. Editor insert size 800×520.

The renderer is charts-lite, Bento's own SVG engine: a subset of the ECharts option shape, every other key silently ignored. `validate()` reports `chart-key-ignored`, but `series.barWidth`, scatter `symbol`, `legend.show`, `legend.data`, `xAxis.min/max` and `xAxis.name` pass validate and still do nothing.

### Series types
- Only `bar`, `line`, `pie`, `scatter` render; other types leave the chart blank. Bar, line and scatter mix on one plot.
- Any `pie` series makes the chart a pie: only the first pie is drawn, bar/line series are dropped.
- Scatter draws only when `xAxis.data` is absent or empty; with category data its points stretch the y-range but are not drawn. `data` is `[[x,y],…]`.
- No stacking (`stack` ignored). No horizontal bars (categories come only from `xAxis.data`).

### Option keys read
| Key | Behaviour |
|---|---|
| `color[]` | series palette; default stock ECharts palette |
| `textStyle.fontFamily` | only `textStyle` key; default `'sans-serif'`, not the theme font |
| `grid.{left,right,top,bottom}` | numbers only (`'10%'` falls back). Defaults 48 / 16 (56 with two y-axes) / 24 / 44 + legend height |
| `tooltip` | present = on; `trigger:'item'` item tips, else axis tips; `formatter` ignored |
| `dataZoom` | non-empty array = wheel zoom and drag-pan in present mode. Presets include it; omit it if the chart must not zoom during a talk |
| `legend` | any object turns it on; **`show:false` does not hide it**, omit the key. Reads `textStyle.{color,fontSize,fontWeight}`, `itemWidth` 14, `itemHeight` 10, `itemGap` 16, `top`/`bottom` (numbers). One centred row, no wrapping; drawn only if a series has `name` or is a pie |

**xAxis** (single object): `data` (category labels), `axisLabel.{color,fontSize,fontWeight}`, `axisLine.lineStyle.{color,width}`. Ignored: `name`, `min/max`, `axisLabel.rotate/interval/formatter`. Labels thin to every `ceil(nCat / floor(gridW/56))`-th and never rotate, so long labels overlap.

**yAxis** (object, or array of at most 2):
- `name` above the axis, fixed 11px. `axisLabel.{color,fontSize,fontWeight}`.
- `min`/`max`: when either is set, exactly 6 linear ticks (labels may be non-round); otherwise ~5 "nice" ticks.
- `axisLabel.formatter` substitutes only the literal `{value}` (e.g. `"{value}%"`).
- `splitLine.lineStyle.{color,width}` from yAxis[0] only. Series pick an axis with `yAxisIndex` 0/1.

Numbers are rounded to 2 decimals with US `,` thousands separators, not localisable: a Polish deck shows `1,250.5`. Put locale-formatted values in text elements if that matters.

### Series keys
Common: `type`, `name`, `data`, `yAxisIndex`, `itemStyle.color` (string only).

- **bar**: `data` numbers only (`{value}` objects become 0). `itemStyle.borderRadius` number (array: `[0]` only). `barWidth` ignored: the group is 62% of the band. Negatives point down from y=0. No value labels.
- **line**: `lineStyle.{color,width=2}`, `smooth`, `symbol:'none'`, `symbolSize` 7. `areaStyle:{}` fills at 0.25 opacity; `areaStyle.color` string or gradient `{x,y,x2,y2,colorStops:[{offset,color}]}` (opacity 1). `null` becomes 0. **Fewer than 2 points: not drawn.**
- **pie**: `data:[{name,value}]`. **Slice colours come only from `option.color[i]`**, not per-datum `itemStyle.color`. `radius` default `'70%'`, or `[inner,outer]` as `'%'` strings or px. `itemStyle.borderColor/borderWidth`. `label.formatter` with `{b}`, `{c}`, `{d}` (default `'{b}'`), `label:false` hides, `label.color` default `#6B7280`, fixed 12px outside labels. `center`, `roseType`, `startAngle`, `labelLine` ignored (centred, starts at 12 o'clock).
- **scatter**: `symbolSize` 10, fixed 0.85 opacity.

### Theming is never automatic
- The renderer never reads `doc.theme`; only the editor copies `theme.chartPalette` into `option.color` on insert or preset swap. **A script-written chart must set `option.color` itself.**
- Chart text defaults to grey `#6B7280`. On a dark slide set `xAxis.axisLabel.color`, `yAxis.axisLabel.color`, `legend.textStyle.color`, pie `label.color` and `splitLine.lineStyle.color`.
- Set `option.textStyle.fontFamily`; check it has glyphs for the deck's language (see `text-fonts-theme.md`).
- Colours must be literal: from shell 1.2.10, any `option` string containing `url(`, `var(`, `env(`, `attr(` or an image function is blanked.

### Rendering
Editor, thumbnails and print use a static SVG snapshot in element px. If rendering throws, the chart is an empty `<svg>`. Present mode adds tooltips and zoom. No entrance of its own; `animation*` keys are ignored.

### Chart morph
- Partner matched by **`id` only, not `morphId`**, both `type:"chart"`, later slide `transition:"morph"`. Via `morphId` only the box morphs.
- Same series-type list: numeric leaves tween over a fixed 0.65 s (ignores `morphSeconds`). **Arrays of different length and non-numeric leaves hold the old value and snap at the end.** Keep data lengths equal.
- Different type list (bar to pie): fade out, then sweep in, 0.8 s total.
- Grow-in: same chart `id` on the previous slide with all-zero data. Runs even with reduced motion.

### `source:{tableId}`
- Re-derived only in the editor when a table on the current slide changes; never at boot, present or print. A script must write the chart data itself.
- First column becomes `xAxis.data`; each mostly-numeric column feeds `series[i].data` by position.
- **Commas are stripped before `parseFloat`**: decimal comma `12,5` becomes 125. Use dots in linked tables, even in Polish decks.

## Tables (`type:"table"`)

Required: `columns`, `rows`.
- `columns: [{w}]`: relative weights, normalised to %.
- `rows: [{cells:[{html, align?, color?, bg?, bold?}]}]`. Keep `cells.length == columns.length` in every row; there is no padding or truncation.
- `header: bool`: row 0 is the header.
- `style: {headerBg, headerColor, zebra?, borderColor, borderWidth, cellPadX, cellPadY, fontSize, fontFamily?, color, radius}`.

Default style: headerBg `#1E2A3A`, headerColor `#FFFFFF`, zebra `rgba(30,42,58,0.05)`, borderColor `rgba(30,42,58,0.14)`, borderWidth 1, cellPadX 16, cellPadY 11, fontSize 18, color `#1E2A3A`, radius 10.

**Always write the full `style` object.** A missing `style` is filled at load from `theme.table` plus defaults, but a partial one is not merged (also in compact input): no `borderWidth` means no borders, no `cellPadX/Y` 0 padding, no `fontSize` 16px, no `headerBg` a transparent header.

Not supported: merged cells (colspan/rowspan), per-cell `fontSize`/`valign`/`italic`, per-column alignment (set `align` on every cell). Weight is 400 or 700.

Rendering:
- The header is always bold. Zebra stripes the 2nd, 4th … body rows; a cell `bg` overrides header/zebra.
- Cells: `vertical-align:middle`, `line-height:1.3`, `overflow:hidden`, `word-break:break-word`. Cell `html` uses the text sanitizer (see `text-fonts-theme.md`).
- Borders form a full grid. For horizontal-only rules, set `borderWidth:0` and use zebra or `bg`.
- **The table fills the box height**: rows stretch in a tall box; in a short box rows overflow the bottom visibly. `validate()` reports `table-overflow` with the shortfall. Shells < 1.2.8 clip the overflowing rows under a radius instead.
- Colours pass `cssColor` at render time (the loadDoc gate accepts 64 characters, the renderer only 48): at most 48 characters from `[#a-zA-Z0-9(),.%\s/-]`, no `url(`, `@`, `\`, and from 1.2.10 no `var(`/`env(`/`attr(`/image functions. Anything else falls back silently to transparent (bg) or inherit (text); a long `linear-gradient(...)` is dropped.
- `fontFamily` falls back to `theme.fontFamily`; a value containing `; { } < > ( ) \` is rejected.
- Morph: the table morphs as a box (position, size, style colours). Cell content does not morph.

## Shapes (`type:"shape"`)

Required: `shape`, `fill` (lines too). Kinds: `rect | ellipse | triangle | arrow | line | path`; any other kind is not drawn. Editor insert defaults: fill `#F7A600`, stroke `transparent`, strokeWidth 0, radius 12 for rect else 0, 300×200.

| Kind | Geometry |
|---|---|
| `rect` | `radius` = rx. `radii:[tl,tr,br,bl]` (1.3.0) wins over `radius`: drawn as a `<path>` with arcs, each corner clamped to half the side. Stroke inside by default (see `strokeAlign`) |
| `ellipse` | fills the box |
| `triangle` | isosceles, apex at top-centre; use `rotation` for other orientations |
| `arrow` | filled polygon pointing right; shaft 44% of h, head width `min(0.38w, h)`. `heads:2` adds a head at both ends (head `min(0.3w,h)`) |

**`line`**: drawn in the **`fill` colour; `stroke` is ignored**. Width `max(strokeWidth, 2)`. Always horizontal at y = h/2; `fillGradient`, `fills`, `radius` and `strokeAlign` ignored; `strokeDashes` works. From 1.3.0 a `strokeGradient` wins over `fill` and is painted across the whole box (`userSpaceOnUse`, since a horizontal line's own bounding box has no height); tips keep the plain `fill` colour. From (x1,y1) to (x2,y2):
```
cx, cy = midpoint;  dx, dy = x2-x1, y2-y1
w = hypot(dx, dy);  h = 4
x = cx - w/2;  y = cy - h/2;  rotation = degrees(atan2(dy, dx))
```
A vertical line is `rotation:90`.

**`path`**: `d` is SVG path data in `pathBox:[x,y,w,h]` units (default `[0,0,w,h]`), stretched non-uniformly into the box. The stroke has `vector-effect:non-scaling-stroke`, so `strokeWidth` stays in slide px. **`fill` also fills open paths**: for a plain curve set `"fill":"none"`. The stroke draws only if `stroke` is not `transparent` and `strokeWidth > 0`.

Fill and stroke (`kernel/src/shape.ts`; field definitions in `schema.md`):
- `fillGradient {angle, stops:[{at 0..1, color}]}` wins over `fill`. CSS angle convention (0 = bottom to top, 90 = left to right), in objectBoundingBox units, so the visible angle skews on non-square boxes.
- Radial (1.3.0): `kind:"radial"` plus `cx`, `cy`, `r` as box fractions (default 0.5 each); `angle` is then unused. `r` is a fraction of width and of height, so on a non-square box the circle becomes an ellipse. Shells < 1.3.0 draw a radial gradient as linear at `angle`.
- `strokeGradient` (1.3.0, same shape) wins over `stroke`. It is painted across the box (or `pathBox`), not the node's bounding box. Tips on a path keep the solid `stroke` colour.
- Shape `fill`/`stroke` accept only colours, `url(#id)` and `none` (1.2.10+). Gradient stop colours and layer colours pass the same gate (`render.ts paintSafeShape`).
- `strokeStyle`: `dashed` (dash `max(2.4sw,7)`, gap `max(1.8sw,5)`) or `dotted` (round dots every `max(2.2sw,5)`); overrides the legacy `strokeDash` (px). Needed for `fx.loop` dash-march (see `animation.md`). `strokeDashes:[dash, gap]` (px, 1.3.0) wins over both.
- `strokeAlign` (1.3.0): `inside | center | outside`. Absent means inside on rect, ellipse and triangle (the old inset by sw/2) and centred on arrow and path, so old decks draw as before. Rect and ellipse move the outline (inset sw/2, 0 or −sw/2); for `outside` the fill stays on the box and the stroke is a separate node, so the stroke grows past `w×h`. Triangle (`outside`), arrow and closed paths (`inside`/`outside`) draw a doubled stroke on the outline and clip it to the shape (inside) or mask the shape out (outside). An open path ignores the alignment (centred).

**Fill and stroke stacks (`fills`, `strokes`, 1.3.0).** When present they are drawn **instead of** `fill`/`fillGradient` and `stroke`/`strokeWidth`/`strokeAlign`/`strokeDashes`/`strokeGradient`:
- Layers paint bottom first, all fills under all strokes. A layer with `hidden:true` is skipped; `blend` sets CSS `mix-blend-mode` on that layer's node.
- Fill layers cover the shape's own outline (no stroke inset) and never carry tips. Each stroke layer is drawn as the shape with only that stroke (its own `width`, `align`, `dashes`, `gradient`).
- `line`: `fills` are ignored; each stroke layer is a line in that layer's colour. Line and open-path tips ride only the top visible stroke layer.
- The plain fields mirror the top visible layer (`stacks.ts mirrorStacks`, run at boot and on every editor change). Shells < 1.3.0 draw only those, so a script should write them as the top layer too. The editor folds a stack of one layer back into the plain fields.

**Mirror (`flipX`, `flipY`, 1.3.0).** The content inside the box is mirrored (`scale(-1,1)` / `scale(1,-1)` on the node's children); `x, y, w, h` and `rotation` are unchanged. Works on every element type (text reads mirrored too), on live charts in the show, and in thumbnails and print. Shells < 1.3.0 ignore it.

**Paint switched off (`fillHidden`, `strokeHidden`, `shadowHidden`, `blurHidden`).** Set by the inspector's eye icons: the paint stays in the file but is not drawn (`model.ts visiblePaint`). On a line `strokeHidden` hides the line itself.

**Hidden elements (`hidden:true` on an element, 1.3.0).** Not drawn anywhere: canvas, thumbnails, show, print/PDF (`render.ts renderSlide`). A hidden frame hides everything inside it (`layout.ts flagged`). Shells < 1.3.0 draw hidden elements. Animation consequences in `animation.md`.

**Frames (rect with `layout`, children via `parentId`; fields in `schema.md`).** The layout is computed into the children's own `x, y, w, h` (and the frame's size when it hugs) at boot (`main.ts bootWith` → `derive`) and on every editor change, so a script can write approximate child boxes. Children are rendered as ordinary sibling elements, not nested; a frame with `layout.clip` clips each child with a CSS `clip-path`. A hidden child still takes its slot in the layout. Older shells draw the children at the boxes last saved.

**Boolean shapes (1.3.0, `vector-bool.ts`).** The editor stores the result as a plain `shape:"path"` whose `d` is the outline: absolute `M … L … Z` polygons (curves flattened to chords within 0.25 px), `pathBox:[0,0,w,h]`, `rotation:0`, contours wound so the default nonzero fill shows holes. The operands in `bool:{op, shapes}` are only for the editor's re-edit and release; nothing recomputes `d` at open, so writing `bool` without a matching `d` draws nothing new. Operands must be rect, ellipse, triangle or closed path (no line, arrow or open path); their `radii` and flips are not taken into account. The result gets a new id (`bool-…`) and the bottom operand's paint, effects, `fx` and `link`.
- `lineStart` / `lineEnd` on `line` and **open** `path` (no trailing `Z`): `none`, `arrow`, `dot`, `bar`, `arrow-open`, `triangle`, `triangle-open`, `diamond`, `diamond-open`, `square`, `circle-open`. Markers scale with the stroke (`arrow` 5.5×sw, `triangle` 7.5×sw), so a thin line gets a tiny head. On a path, tips need `strokeWidth > 0` and take the stroke colour (fill colour if the stroke is transparent).

Morph (`present.ts shapePaintSteps`): box, rotation, opacity, fills and, from 1.3.0, strokes tween (colour, gradient and width; a line's colour and width too). Solid to gradient works; two linear gradients sweep the angle, two radial ones move centre and radius, linear to radial crossfades. Fills and strokes pair layer by layer only when both sides have the same number of layers with the same `hidden` flags (a plain fill or a stroke with `strokeWidth > 0` counts as one layer); otherwise the destination paint appears at once, so stroke 0 to 2 px snaps. Colour tweening parses only hex, rgb(a), `transparent` and `none`; any other colour (named, `hsl()`, `oklch()`) tweens from or to black, also for solid fills, and lands on the exact colour at the end. Polygon points do not tween, so arrow `heads` 1↔2 snaps; `radius`, `radii`, `strokeAlign`, dashes and flips snap too.

## Path data (`d`)

- Without tips or connectors, `d` goes straight to SVG: any syntax works.
- **With `lineStart/lineEnd` or `from/to`, `d` is re-parsed** and only absolute `M`, `L`, `C` and a trailing `Z` survive: lowercase commands are read as absolute, `H`, `V`, `A`, `Q`, `S`, `T` are garbled. **Write such paths as absolute M/L/C only.** The editor's own form is `M x y C c1x c1y c2x c2y x y …` with `pathBox:[0,0,w,h]`.
- Smooth curve through points P (Catmull-Rom): for segment i, `c1 = P[i] + (P[i+1] - P[i-1])/6`, `c2 = P[i+1] - (P[i+2] - P[i])/6`.
- The `fx.loop` motion-path `path` is a different thing (see `animation.md`).

## Connectors

- Only `shape:"line"` or open `shape:"path"` (at least 2 nodes). Add `from:{el:"<id>", side?}` and/or `to:{el:"<id>", side?}`; `side` is `auto | top | right | bottom | left`.
- Geometry is derived at open and on every editor change, without dirtying the deck, so a script can write approximate `x, y, w, h, rotation` or `d`. Shells < 1.2.8 route only after an edit, so write correct geometry for those.
  - Line connector: `x`, `y`, `w`, `rotation` rewritten, `h` kept (`h||4`).
  - Path connector: only the first and last anchors move; interior points stay; `d` and `pathBox` are renormalised.
- An explicit side pins the end to that side's midpoint. `auto` (or none) puts it where the ray from the box centre toward the other end (or the other box's centre) crosses the border. The target's `rotation` is ignored.
- The target must be on the same slide, matched by `id`. A dangling ref is removed silently and that end becomes free; `validate()` reports `dangling-connector`.
- Arrowhead: `lineEnd:"arrow"` (or another tip) on the connector.

## Image crop (`image.crop`)

- `crop:{x, y, scale}`: `x`, `y` 0..1 (aligned edge: 0 left/top, 0.5 centre, 1 right/bottom), `scale` rendered 1..8 (the loadDoc gate accepts up to 64, the renderer clamps to 8); values clamp, missing ones default to 0.5, 0.5, 1 (identity).
- A non-identity crop ignores `fit`: cover-fit, then zoom; the frame clips and carries `radius`.
- Visible window as fractions of the cover box: `[(1-1/s)x, (1-1/s)y, 1/s, 1/s]`. Top-right quarter: `{x:1, y:0, scale:2}`.
- Morph tweens the crop only when both sides have a non-identity crop; otherwise it snaps.
- `keepAspectRatio` affects editor resizing only.

## `fx.countUp`

- Present mode only: on entrance, on a reveal step, and on a morph arrival only without a morph partner (else `inert-countup`). Not on motion-path elements. 1.15 s, 0.15 s delay, `power2.out`, from 0.
- It rewrites the text box's `textContent`, so **rich formatting is flattened for the rest of the show**. Put the number alone in its own plain text element.
- Every number in the text animates; other characters stay. Output keeps the author's separators and decimals, so a decimal comma works. Parsing:
  - both `.` and `,`: the last one is the decimal mark (`1,234.5`, `1.234,5`)
  - only `,`: grouping if several, or exactly 3 digits follow (`1,234`); otherwise decimal (`12,5`)
  - only `.`: decimal (`12.500` = 12.5), except `\d{1,3}(\.\d{3}){2,}` (`1.250.000`), which is grouping
  - not animated: `1.2.3`, `192.168.1.1`, `1,2,3`

## Z-order, grouping, locking

- Z-order is array order in `slide.elements`: later elements paint on top. There is no z-index field.
- `groupId`: editor-only grouping (members select and move together). `group`: presentation semantics for hover focus and reveal (see `animation.md`).
- `locked:true` (any element): editor lock only (canvas clicks and marquee skip it); present, print and export ignore it. Useful for full-slide backgrounds. Shells < 1.2.11 keep it as an unknown key.
