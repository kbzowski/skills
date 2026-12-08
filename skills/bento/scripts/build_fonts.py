# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools[woff]", "brotli"]
# ///
"""Build static .woff2 (+ .ttf) font files with Polish glyphs for embedding in a Bento deck.

Usage: uv run build_fonts.py <out_dir> <Name>=<url-or-path>:<w1,w2,...> [...] [--no-ligatures]
Example:
  uv run build_fonts.py assets/fonts \
    "SpaceGrotesk=https://github.com/google/fonts/raw/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf:400,500,700"
The source must be a variable font with a wght axis (google/fonts "[wght]" files). Subset: ASCII, Latin-1,
Latin Extended-A (Polish letters), typographic punctuation, arrows. --no-ligatures drops calt/liga (Bento never
turns ligatures off, so a code font would show != as one glyph). Prints missing Polish glyphs, if any.
"""

import io
import sys
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

UNICODES = "U+0020-007E,U+00A0-00FF,U+0100-017F,U+2010-2027,U+2030-203A,U+20AC,U+2122,U+2190-2199,U+2713,U+2717"
POLISH = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ„”–…"


def build(raw: bytes, name: str, weight: int, out_dir: Path, ligatures: bool) -> Path:
    font = instancer.instantiateVariableFont(TTFont(io.BytesIO(raw)), {"wght": weight})
    opts = subset.Options()
    opts.layout_features = ["*"] if ligatures else ["kern", "mark", "mkmk", "ccmp", "locl"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=subset.parse_unicodes(UNICODES))
    sub.subset(font)
    missing = [c for c in POLISH if ord(c) not in font.getBestCmap()]
    if missing:
        print(f"  {name} {weight}: missing {''.join(missing)}")
    font.flavor = None
    font.save(out_dir / f"{name}-{weight}.ttf")  # for Graphviz/matplotlib
    out = out_dir / f"{name}-{weight}.woff2"
    font.flavor = "woff2"
    font.save(out)
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        sys.exit(__doc__)
    out_dir = Path(args[0])
    out_dir.mkdir(parents=True, exist_ok=True)
    for spec in args[1:]:
        name, rest = spec.split("=", 1)
        src, weights = rest.rsplit(":", 1)
        raw = urllib.request.urlopen(src).read() if src.startswith("http") else Path(src).read_bytes()
        for w in weights.split(","):
            p = build(raw, name, int(w), out_dir, ligatures="--no-ligatures" not in sys.argv)
            print(p.name, p.stat().st_size // 1024, "KB")
