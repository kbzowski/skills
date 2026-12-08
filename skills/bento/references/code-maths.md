# Code element and maths

Covers the `code` element (fields, grammar ids, `codePalette`, tokenizer and diacritics, layout limits, code morph,
typewriter) and formulas in text (LaTeX, Typst, formula morph).

## Code element fields

| field | value | editor default | notes |
|---|---|---|---|
| `type` | `"code"` | | |
| `content` | raw source | `'Double-click to edit'` | Set as `textContent`, so `<`, `&`, `$` are literal (escape `<` only for the script block). Missing `content` degrades to plain text. |
| `grammarName` | language id | absent = `js` | see Grammar ids |
| `fontSize` | px | 32 | |
| `fontFamily` | CSS stack | `ui-monospace, 'SFMono-Regular', 'Berkeley Mono', 'Menlo', 'Consolas', monospace` | Missing or empty: `theme.codeFontFamily` (1.3.0), else `theme.fontFamily`, usually proportional. See Deck-wide code font. |
| `color` | CSS colour | `#1E2A3A` | Colour of plain tokens (identifiers, whitespace). `themeRefs.color` works. |
| `align` | `left`/`center`/`right` | `left` | `text-align` of the `<pre>` |
| `valign` | `top`/`middle`/`bottom` | `middle` | Use `top` for code that morphs between states of different length, or the block re-centres and every line shifts. |
| `lineHeight` | number | 1.25 | editor panel clamps to ≥ 0.5 |
| `morphId` | string | | morph group key = `morphId ?? id` |
| `fx.typeWriter` | `true` | | see Typewriter |
| `grammarAssetId`, `themeAssetId`, `themeName` | string | | Inert; nothing reads them at render. |

Not supported (ignored, flagged `unknown-key`): `fontWeight`, line numbers, highlighted lines, wrapping, `startLine`,
per-line colour. Weight is fixed: scopes `k` and `f` render at 600, the rest normal.

## Deck-wide code font (`theme.codeFontFamily`, 1.3.0)

- `render.ts` `codeFontStack`: element `fontFamily` if a non-empty string, else `theme.codeFontFamily` if non-empty and
  it passes the element font rule (string ≤300 chars without `< > { } ;`, else skipped silently), else
  `theme.fontFamily`. Only code elements read it; text, tables and inline `<code>` in text do not.
- The element wins. The editor's insert and the ``` fence conversion (`defaultCode`) write the monospace stack into
  the element, and compact expansion does the same for a code element without `fontFamily`, so the theme value reaches
  only code elements whose `fontFamily` is absent or `""` in the written file.
- New decks (`newDoc`) set it to the monospace stack above. No editor control sets it; write it in JSON.
- Shells before 1.3.0 ignore it (no `unknown-key`, theme keys are not checked) and draw such elements in
  `theme.fontFamily`. While any viewer may use an older shell, keep `fontFamily` on each element.
- An embedded font works: name a `doc.fonts` family (`"'JetBrains Mono', Consolas, monospace"`). `validate()` reports
  `font-not-embedded` at `theme.codeFontFamily` when its first family is neither embedded nor a system family.
- Ligatures: nothing in the renderer sets `font-variant-ligatures` or `font-feature-settings`, so a ligature font
  still turns `!=` into `≠`. Use a ligature-free build or Consolas, as before.

## Grammar ids

`js ts py rust go java sh sql c cpp csharp kotlin swift scala dart zig php ruby perl lua r julia powershell haskell
elixir erlang clojure ocaml fsharp json yaml toml ini xml html css graphql proto dockerfile makefile asm elm nim crystal
solidity hcl nix matlab fortran pascal groovy verilog vhdl latex objc scheme lisp prolog ada d gleam batch awk tcl vb
scss nginx jinja sparql cypher fish apex purescript odin zsh`, plus line modes `diff` (alias `patch`) and `md`
(alias `markdown`).

- Unknown ids silently use the JS rules. No error, no warning.
- Other aliases work only in the editor's ``` fence conversion, not in JSON. `"python"`, `"javascript"`, `"bash"`,
  `"c++"`, `"typescript"`, `"yml"` all get JS rules. Use canonical ids (`py`, `js`, `ts`, `sh`, `cpp`, `csharp`, `yaml`…).
- No plain-text id exists; `md` is the closest (prose lines become one plain token).
- Case-insensitive keywords: `sql fortran pascal vhdl ada batch sparql cypher apex vb`.
- `xml` has no keywords (only comments and strings coloured); `html` keywords are tag names; `css` keywords are a fixed
  list of property names.

## `theme.codePalette`

| key | scope | default |
|---|---|---|
| `c` | comment | `#6b7f8f` |
| `s` | string | `#c98a3e` |
| `n` | number | `#b0688f` |
| `k` | keyword (600) | `#5b8def` |
| `f` | call: word followed by optional spaces and `(` (600) | `#3fa9a0` |
| `p` | punctuation, operators | `#7c8794` |
| `a` | diff added line | `#3f9142` |
| `d` | diff removed line | `#c25a43` |

- Lookup is per key: `codePalette?.[scope] ?? default`. Partial palettes are fine. `""` is not nullish, so `"k":""`
  makes keywords inherit the element `color`.
- Only these 8 keys exist. Plain tokens (scope `x`) use the element `color`; do not add `x`.
- The palette is deck-wide; no per-element palette. The defaults are mid-tones for light and dark backgrounds. On a dark
  slide set the element `color` light (e.g. `#DCE3EC`).

## Tokenizer behaviour

Order per position: whitespace, line comment, block comment, triple quote (py only), string with `\` escapes, number,
word, punctuation run.

- Words: `[A-Za-z_$]` then `[\w$]`, ASCII only (see Diacritics).
- Number: a digit, then `[0-9a-fA-FxXoObB._]*`. `-1` is `p:-` + `n:1`.
- Call: the next non-space character after the word is `(`. A keyword followed by `(` stays `k`.
- Unterminated strings and comments run to the end of the snippet: one stray `"` colours the rest as a string.
- Strings end only at the same quote character. A JS template literal is one string token; `${}` is not highlighted.
- Line comment markers match anywhere mid-line (sh `echo a#b` makes `#b` a comment).
- Python `'''`/`"""` docstrings are strings, not comments.
- `diff` mode, whole line is one token, prefix stays visible: `@@…` is `k`; `diff `, `index `, `--- `, `+++ `,
  `new file`, `deleted file`, `similarity `, `rename ` are `c`; `+…` is `a`; `-…` is `d`; else plain. No syntax
  highlighting inside diff lines.
- `md` mode: fences, `#` headings and `---` rules are `k`; `>` quotes `c`; list markers `p`; inline `` `code` `` `s`,
  `**bold**` `k`, `*em*` `f`, `[link](url)` `n`. Only colour changes, not weight or style.
- Tabs render at the browser default of 8 columns. Indent with spaces.

### Diacritics break highlighting

Identifiers are ASCII-only and the punctuation branch `[^\w\s$]` swallows every non-ASCII letter, so one identifier
splits into several tokens:

```
js: const zażółć = liczŚrednią(x)
  k:const  x:za  p:żółć  p:=  x:licz  p:Ś  x:redni  p:ą(  x:x  p:)
py: def średnia(lista):
  k:def  p:ś  f:rednia  p:(  x:lista  p:):
```

On the slide, diacritics turn grey mid-word, ASCII remainders get misclassified (`rednia(` becomes a bold call, `żfor`
shows `for` as a keyword), `ą(` loses bracket pairing for the morph, and one word becomes several boxes that morph
independently. NFD text (letter + combining mark, common from macOS input) detaches the mark into its own box; normalize
in build scripts with `unicodedata.normalize('NFC', s)`.

Unaffected: comments (`// komentarz ąę`), strings (`"gęś"`), `diff` and `md` modes. The tokenizer is compiled into the
shell, so JSON cannot fix it:
- Keep identifiers ASCII; put text in Polish or another language with non-ASCII letters only in comments and strings.
- For prose shown as code, use `grammarName:"md"`.
- `codePalette.p` equal to the element `color` only hides the grey; real punctuation loses colour too.

## Layout: no wrap, silent clipping

- `white-space: pre`: long lines never wrap. The box is `overflow:hidden`, so text past `w`/`h` is clipped silently.
- `validate()` does not measure code; `out-of-canvas` is only info for code. Nothing warns about clipped code.
- Estimate: a mono glyph is about 0.6 em wide, so columns ≈ `w / (0.6 × fontSize)` (1088 px at 26 px ≈ 69 columns);
  height ≈ `lines × fontSize × lineHeight`. Leave slack and render the slide to check.

### Line numbers and highlighted lines (workarounds)

- Line numbers: a separate narrow `code` or `text` element with the same `fontSize`, `lineHeight`, `valign:"top"` and `y`.
  Do not put numbers in `content`: they become `n` tokens and morph.
- Highlighted line: a semi-transparent `shape` rect behind the code at `y + lineIndex × fontSize × lineHeight`
  (`valign:"top"`). Keep its id stable across morph slides so the highlight travels.
- Added/removed emphasis: `grammarName:"diff"` with visible `+`/`-` prefixes.

## Code morph (per token)

- All code elements with the same `morphId ?? id` across the deck form one group. Repeating the same `id` on
  consecutive slides is enough; `morphId` is needed only when ids differ.
- Slides pair in deck order among slides containing the group; slides without it in between are skipped, not reset. The
  tween still needs the element morph: the next slide has `transition:"morph"` and the element matches by morph key.
- Never put two code elements with the same morph key on one slide: their tokens are concatenated and each element
  renders the combined text. validate: `morph-key-collision` (error).
- Tokens match by content + scope (`f` and `x` count as one, so a call that becomes a reference still travels); `{}[]()`
  pair with each other. Inserted tokens fade in, deleted ones fade out with the slide.
- Swapping two lines that share a prefix can build one line from two origins. Distinctive tokens per line morph best.
- Duration: `doc.present.morphSeconds`, default 0.65, clamped 0.1..6. For visible travel upstream demos use 1.4 s,
  `fontSize` 34 and long jumps.

Upstream build-script pattern:
```js
{ id, type:'code', morphId:'m', x:96, y:210, w:1088, h:400, rotation:0, opacity:1,
  content, grammarName:'ts', color:'#DCE3EC', fontSize:26, lineHeight:1.55,
  align:'left', valign:'top',
  fontFamily:"ui-monospace, 'SFMono-Regular', 'Menlo', 'Consolas', monospace" }
// before-slide transition:'fade', after-slide transition:'morph'
// written with JSON.stringify(doc).replace(/</g,'\\u003c')
```

## Typewriter

`fx.typeWriter: true` on a code element types the code in during the show. Across a morph between code slides only new
tokens type; kept ones travel. Pace `doc.present.typeWriterSeconds` (0.08..1 s per character, a run capped at 6 s).
Shells older than 1.2.10 (local 1.2.5 and 1.2.9 decks) ignore both keys and show the code at once. More in `animation.md`.

## Code inside a text element

- Inline `<code>` in text `html` is allowed, attribute-free and not highlighted.
- A ``` fence written into `html` stays literal backticks; conversion to a code element is an editor action. Write a
  real `type:"code"` element.

## Maths

- Text elements only. Formulas in table cells, code elements, chart labels and notes are not rendered.
- Engine in 1.2.13 and 1.3.0 shells (unchanged): Bento's maths-lite, outputting native MathML (`<math display="block">` for display) in the
  browser's `math` font (Cambria Math on Windows, STIX on macOS), not configurable. Size and colour come from the text
  element. MathML is generated after the sanitizer, so the attribute-free tag rule does not apply to it.

### Delimiters

- Display `$$…$$`, `\[…\]`; inline `$…$`, `\(…\)`.
- Inline `$` is strict: no whitespace just inside (`$ x^2 $` stays prose), no digit right after the closing `$`
  (`$5 and $10` stays prose).
- Escapes: `\$` is a literal dollar; `\\(`/`\\[` give literal `\(`/`\[`.
- Formulas never cross tags. A display formula may span line-break tags only (`<br>`, or `<div>`/`</div>`, or
  `<p>`/`</p>`, not mixed, at most 20 lines). Inline formulas cannot contain `<b>` or other markup.
- In JSON every TeX backslash is doubled: `"html":"$$\\frac{a}{b}$$"`. In Python, `json.dumps` of an `r"..."` string
  does this.
- `<` in a formula: write `\lt` (verified), `&lt;`, or `a < b` with spaces. A bare `a<b` is parsed as a tag first.
  Entities are decoded before TeX, so `x &lt; y` works.
- Typst: start the formula with `typst:` (case-sensitive, optional space): `$typst: (a+b)/c$`,
  `$$typst: sum_(i=1)^n x_i$$`. Anything else is LaTeX.

### LaTeX coverage

- The full Temml 0.13.3 vocabulary (1237 commands and environments) renders, including all matrix, `cases`, `align`,
  `gather`, `array`, `split` and `CD` environments (starred forms too), `\newcommand`/`\def` within a formula, the
  physics package (`\abs`, `\norm`, `\bra`/`\ket`, `\dd`, `\qty`), mhchem `\ce{}`/`\pu{}`, `\color`/`\textcolor`,
  `\boxed`, `\cancel`, `\xrightarrow`, `\overset`/`\stackrel`, `\large`…`\Huge`, `\mathbb`/`\mathcal`/`\mathfrak`.
- `\ref`/`\eqref` render as plain text; TeX primitives (`\relax`, `\expandafter`…) render as nothing. `\label`, `\tag`,
  `\nonumber`, `\notag` are accepted.
- Unknown command (`\href`, `\url`, `\includegraphics`, siunitx `\SI`, `\verb`, `\intertext`, `\tikz`, any typo): the
  formula renders, but the command name is drawn as a red word (`#D14343`) the audience sees in present mode and PDF.
  Only the editor shows a dotted-underline hint. Use `\qty` or `\text{}` instead of `\SI`.
- Unknown environment (`tabular`) or malformed input (`\frac{a}{`, unbalanced braces, stray `\end`): the whole formula
  stays as raw source text.
- Non-ASCII letters work in LaTeX: `\text{średnia}`, `\mathrm{ą}` and bare `ść` render.

### Typst coverage

- Supported: `a/b` (parentheses around operands dropped), `x^2`, `x_1`, `sqrt()`, `root(n,x)`, `frac`, `binom`,
  `abs`/`norm`/`floor`/`ceil`/`round`, accents (`hat tilde bar vec dot overline underline arrow`…),
  `overbrace(x,"t")`/`underbrace`, `mat(1,2;3,4)`, `vec`, `cases(a "if" x, b)`, fonts
  `bb cal scr frak bold italic sans mono upright`, `"text"`, `lr()`, `op("x")`, spacing `thin med thick quad wide`, `oo`,
  `dif`, named symbols (`pi`, `RR`, `arrow.r`, `in`…).
- Non-ASCII outside quotes fails ("unexpected α") and the formula stays raw: write `alpha` or `"ś"`. No `#` code mode.
- `color(...)`, `attach(...)` and other unknown functions render as an upright word followed by the arguments, unstyled.

### Formula morph

Across a `transition:"morph"`, text elements matched by morph key move MathML leaves (`mi`, `mn`, `mo`, keyed by
`text#occurrence`) symbol by symbol; `mfrac`, `msqrt` and other containers fade instead of moving. Keep the element id and
edit the `html` to rearrange an equation; terms travel across the `=`. 1.2.13 shells use a `spring` ease (slight
overshoot); 1.2.5/1.2.9 shells do not have it.
