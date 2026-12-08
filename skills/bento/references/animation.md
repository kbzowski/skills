Slide transitions, morph, entrances, ken-burns, loops, easing, reveal steps, state/hidden/unnumbered slides, links, hover, reduced motion, and what static exports lose.

## General rules

- All `fx` runs in present mode only. Editor, thumbnails, print/PDF and image export render the static model frame.
- There are no exit effects; `fx` has entrances only. Outgoing elements leave with the slide transition or are cut by morph.
- Unknown `fx.*` keys are reported by `validate()` as `unknown-key`. Out-of-range or wrong-type `fx` values pasted or loaded through the gate are dropped silently.

## Slide transitions (`slide.transition`)

- Values: `none | fade | slide | zoom | morph`. Missing or non-string becomes `fade` at load; an unknown string is kept and not repaired.
- `none/fade/slide/zoom` are reveal.js section transitions (default speed, background transition `fade`). Reveal uses the outgoing slide's transition on exit and the incoming slide's on entry.
- A `morph` slide renders as an instant cut (the morph tween supplies the motion). **The slide immediately before a morph slide is also forced to `none`**, in both directions. So a slide followed in array order by a morph slide (including a morph state placed right after its parent) loses its own fade/slide/zoom toward its other neighbour too.
- Going forward, the transition of the slide arrived at is used; going backward, that of the slide being left. "Forward" means `toIdx > fromIdx` in `doc.slides` array order, link jumps included.

## Morph

- Duration `doc.present.morphSeconds`, default 0.65 s, clamped to 0.1–6. Ease `power2.inOut`. Runs when moving forward into a morph slide or backward out of one.
- **Pairing key = `morphId || id`.** Element type is not checked. Two elements with the same key on one slide are an error (`morph-key-collision`). Slides instantiated from the same layout keep the layout's element ids, so their chrome morphs.
- Generators must emit deterministic, stable element ids; a re-minted id breaks pairing.
- Pairing is by rendered node: a `hidden:true` element (or one inside a hidden frame) has no node, so it never pairs, and its partner on the other slide vanishes or enters as unpaired.
- Editor (1.3.0, `editor/inspector/animate.ts`): the Animate tab's "Morph from the slide before" pairs an element with its look-alike (same Layers name, else the same type nearest in place and size) by **writing `morphId`** = the partner's key, and switches the slide to `transition:"morph"`. Unpairing clears `morphId`, or writes `morphId:"<id>-solo"` when the element's own id is what pairs it. Renaming a morph name renames the partners on the neighbouring slides too. The runtime rule is unchanged.

| Interpolates | Behaviour |
|---|---|
| `x, y, w, h` | translate + scale about the top-left corner. Text scales, does not reflow. Scale is non-uniform (`w/bw`, `h/bh`), so **an aspect-ratio change distorts the content mid-morph** |
| `rotation` | linear about the centre |
| `opacity` | when the values differ |
| shape fill | solid, linear and radial gradients in any combination, layer by layer (details in `charts-tables-shapes.md`) |
| shape stroke (1.3.0) | colour, gradient and width, layer by layer, when both sides have the same number of stroke layers |
| line shape colour | `fill` to `fill` (or `strokeGradient`), width too from 1.3.0 |
| text colour | only when both are `text` and `color` differs |
| frame clip | a child of a `layout.clip` frame stays clipped to the frame's tweening box (1.3.0) |
| image crop | only when both sides have a non-identity crop |
| code tokens, `$…$` symbols | token/symbol travel, see `code-maths.md` |
| chart data | by `id` only, own timing, see `charts-tables-shapes.md` |

**Snaps at frame 0:** text content/html, `fontSize`, `fontFamily`, shape kind, `radius`/`radii`, stroke when the layer count differs (e.g. no stroke to a stroke), `strokeAlign`, dashes, `flipX`/`flipY`, `shadow`, `blur`, `blend`, `backdropFilter`, image `src`, slide background. On a type mismatch the incoming element's content shows from the first frame, scaled from the partner's box; there is no crossfade. Tables morph as a box only.

**Unpaired elements:**
- Outgoing elements without a partner vanish at once.
- Incoming with `fx.enter`: that entrance, delay `morphSeconds*0.4 + min(order ?? i, 24)*0.05`.
- Incoming without it: default rise (opacity 0, y +14px, to model opacity), 0.45 s, delay `morphSeconds*0.4 + spread*i/n` with `spread = min(0.45, n*0.03)`.
- Motion-path elements: opacity fade only.
- `showOnHover` elements outside the active default set stay hidden.

**Paired elements ignore `fx.enter`** (`overridden-enter-fx`) and skip `fx.countUp` (`inert-countup`). To make an element enter or count on a morph slide, give it a key that is new to the slide. On a morph arrival the normal entrance runner does not run; ambient effects and loops still start.

## Entrances (`fx.enter`, `fx.enterDur`, `fx.order`)

| `enter` | From | Default dur | Ease |
|---|---|---|---|
| `fade` | opacity 0 | 0.55 | power2.out |
| `fade-up` / `fade-down` | y +16 / −16 | 0.55 | power2.out |
| `slide-left` / `slide-right` | x +120 (starts right) / −120 | 0.75 | power3.out |
| `slide-up` / `slide-down` | y +120 / −120 | 0.75 | power3.out |

- Ends at the element's model `opacity`. `enterDur` (s, 0–600) overrides the duration.
- Delay = `0.12 + min(order ?? i, 24) * 0.05` s, elements sorted by `fx.order ?? 0`. Equal `order` enters together. Without `order`, the index `i` among animated elements is used, so **set `order` on all staggered elements or on none**. Orders above 24 add no delay; a negative order starts at once.
- Replays on every non-morph arrival, forward or backward.
- Skipped for `showOnHover` elements, motion-path elements (`entrance-on-motion-path`; never combine them) and morph-paired elements.
- **2.8 s settle guarantee:** 2.8 s after entrances start, any unfinished entrance tween is killed and the element snaps to its final frame. **Keep `delay + enterDur` under ~2.8 s.** Elements with `fx.loop` or ken-burns are exempt.

`fx.countUp` (number animation and its parsing): see `charts-tables-shapes.md`.

## Ken-burns (`fx.ambient:"kenburns"` + `fx.ken`)

`fx.ken: {dir, scale (0–100), duration (0–3600 s)}`

| `dir` | Scale | Default scale | Default duration | Ease | Repeat | Origin |
|---|---|---|---|---|---|---|
| `drift` (default) | 1.02 to `scale` | 1.1 | 26 s | none | forever, yoyo | 50% 40% |
| `out` | `scale` to 1 | 1.06 | 2.5 s | power2.out | once per entry | 50% 50% |
| `in` | 1 to `scale` | 1.06 | 2.5 s | power2.out | once per entry | 50% 50% |

- Scales the whole element box; only the slide clips, so the image grows past its own frame. Use it on full-bleed images.
- Combines with `fx.enter` (separate channels), e.g. `enter:"fade-up"` + `ken:{dir:"out"}`. Runs on morph arrivals too.

## Loops (`fx.loop`)

Two types; `type` is required or the loop is dropped.

**`dash-march`** `{type:"dash-march", distance?=18, duration?=1.4}`
- Animates `strokeDashoffset` forever, ease none. Target: the last direct child of the shape's `<svg>` that has `stroke-width` (the top stroke layer, never a mask, clip or marker; 1.3.0), else the first `path/line/rect/ellipse/polygon` inside the element (an `svg` element).
- Needs a dashed stroke: `strokeStyle:"dashed"|"dotted"` (or legacy `strokeDash`, or `strokeDashes` from 1.3.0), a visible `stroke` and `strokeWidth > 0`. On a solid stroke nothing moves (`dash-march-no-dash`, checked for `shape` only; it reads `strokeStyle` alone, so `strokeDashes` gets a false warning).
- Travel snaps to whole dash periods: `max(1, round(distance/period)) * period`. A negative `distance` becomes +1 period, so **direction cannot be reversed this way**; it follows the path's drawing direction. Reverse the path instead.

**`motion-path`** `{type:"motion-path", path, duration, delay?=0, ease?="none", speeds?}`
- `path` coordinates are translate offsets in slide px relative to the element's rest x/y. **Start at `M 0 0`**, or the element jumps each lap. It repeats forever without yoyo, so close the path or the element snaps back.
- Always set `duration`; if missing the engine uses 0.5 s.
- Allowed characters `[MmLlHhVvCcSsQqTtAaZz0-9 ,.+-eE]`. An invalid or zero-length path does nothing.
- `speeds`: one multiplier per on-curve anchor, anchors counted only for `M/L/C/Q`. **A length mismatch, or any `H/V/S/T/A` in the path, silently ignores `speeds`.** Values clamp to ≥ 0.05; uniform values are a no-op.
- Disables `fx.enter` and `fx.countUp` on the same element. Static exports show the element at rest.

```json
"fx": {"loop": {"type": "motion-path", "path": "M 0 0 L 200 0 L 200 80 L 0 0", "duration": 4, "speeds": [1, 0.5, 2, 1]}}
```

## Easing names

`none`, `linear`, `power1.in/out/inOut`, `power2.*`, `power3.*`, `sine.in/out/inOut`, `spring` (gentle overshoot, settles at 1). `powerN` uses exponent N+1. **Unknown names fall back to linear silently**; shells < 1.2.11 treat `spring` as linear. Motion-path `ease` accepts any string ≤ 64 chars and defaults to `none`.

## Reveal steps (`fx.step`)

- `fx.step: n` (n ≥ 1): hidden when the slide appears, shown on the n-th press of next. Absent or 0 = shown with the slide. Non-integers are floored; negatives count as 0. Range 0–10000.
- Steps need not be contiguous: one press goes to the next existing step, revealing everything up to it. Equal n = together.
- Next leaves the slide only after all steps are shown. Previous hides the last step instantly before leaving.
- A revealed element runs its `fx.enter` (or a plain `fade`) with delay `min(order ?? i, 24)*0.05` (no 0.12 s base). `countUp` runs too.
- Hidden = `visibility:hidden`: the element keeps its space, and its `link` cannot be clicked.
- Steps are counted from the model (`steps.ts stepsOf`), so a `hidden:true` element with `fx.step` still adds a press that reveals nothing.
- Frames (1.3.0): children are rendered as sibling elements, so `fx.step` or `fx.enter` on a frame hides or animates only the frame's own rectangle. Give each child the same `step` (and `enter`).
- **Any backward arrival shows all steps at once**, including a link jump to an earlier slide in the array.
- One slide, one page number, one morph pairing. On a morph arrival stepped elements stay hidden during the morph and fade in on their step.
- With reduced motion a step only toggles visibility.
- Alternative build: one slide per beat with `transition:"morph"` and `unnumbered:true`, so the audience sees one page number. Unlike steps, every beat prints as its own PDF page.

## State slides, hidden slides, links

- **Element `link`**: a slide id, or an `http(s)://` URL (≤ 2048 chars, `^https?://[^\s"'<>]+$`). A URL opens in a new tab (noopener/noreferrer; blocked in offline mode). `javascript:`, `data:`, `file:` are not links. Since 1.3.0 `validate()` accepts URL links (`isWebUrl`); 1.2.x reported them as `broken-link`.
- **Clickable overlays:** put `link` on one transparent hit-rect above the button and its label, never on both the rect and the text (double hover pill), and never on tiny text.
- **`stateOf: "<parentSlideId>"`**: out of linear navigation and page numbering, reachable only via `link`. On a state, next goes to the first linear slide after the parent; previous returns to the parent.
- **Morph to and from a state:** place the state after its parent in the array and give the state `transition:"morph"`. The link then morphs forward and previous morphs back. Remember that this forces the parent's own transition to `none`. Keep element ids identical between parent and state.
- **`hidden: true`** (without `stateOf`): reachable only via link; next continues after the hidden slide itself. **Previous does nothing on a hidden slide**, so give hidden appendix slides an explicit back link.
- **`unnumbered: true`**: in the walk, takes no page number.
- `validate()`: `broken-state-parent` (error), `unreachable-hidden-slide` (info).
- Rule of thumb: click reveals a state slide, hover reveals a set.

## Hover (`slide.hover`)

- Object `{type: "focus-group" | "reveal", dim?: 0..1, default?: "<group>"}`, not a string.
- Elements join with `group`. In `reveal`, an element with `showOnHover:"<group>"` is visible only while an element of that group is hovered; `default` is the set shown when nothing is hovered.
- Present mode only, via inline opacity transitions (0.18 s / 0.25 s, not suppressed by reduced motion). `showOnHover` elements skip entrances.

## Reduced motion

- Viewer preference, never in the document. Follows OS `prefers-reduced-motion`; key **M** or the speaker-view button toggles it (localStorage `bento-reduce-motion` = `on|off`).
- When on: section transitions cut; morph, entrances, count-ups, ken-burns, loops and SVG animation restarts are skipped; elements show their final state. CSS animations inside SVG are disabled.
- Still animated: chart data morph and hover opacity transitions.

## What PDF, print and image export lose

Static exports render every slide in the linear flow without `fx`:
- Entrances at their final frame, count-ups show the authored number, ken-burns at scale 1, motion-path elements at rest, dash-march frozen, `svg` elements as a static image.
- **Every `fx.step` element is visible**: a build prints as one fully revealed page.
- **All `showOnHover` sets print at once, overlapping.**
- Charts as the static snapshot of their own option.
- `stateOf` and `hidden` slides are skipped. **`unnumbered` slides are printed**, so each morph-build beat is its own page.
- `backdropFilter` is dropped; `blur` survives.
- `hidden:true` elements (and everything in a hidden frame) are not printed; flips, frame clips, gradients and fill/stroke stacks print as on the canvas (same `renderSlide`).

## Checklist

1. Morph pair = same `morphId || id` on both slides + `transition:"morph"` on the later slide.
2. Keep a morphing box's aspect ratio; content changes snap.
3. Chart morph: same `id` (not `morphId`), same series types, equal data lengths.
4. Entrance or count-up on a morph slide only for elements with new keys.
5. `delay + enterDur` < 2.8 s; `order` on all staggered elements or none.
6. Count-up text = the number alone.
7. Motion-path: starts `M 0 0`, closed, `duration` set, `speeds` only with M/L/C/Q anchors.
8. Dash-march: dashed or dotted stroke; reverse the path, not the distance.
9. State after its parent with `transition:"morph"`; hidden slides need a back link.
10. PDF shows all steps and hover sets; morph builds print every beat.
