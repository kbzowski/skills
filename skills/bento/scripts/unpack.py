"""Split a .bento.html (e.g. after hand edits in Bento) back into JSON sources in <deck_dir>.

Usage (from the project root): python unpack.py <deck_dir> [file.bento.html]

- one file per slide, slides/<id>.json; order in deck.json "slides"; files of removed slides are deleted,
- assets: data URI -> file; a key whose known file has the same bytes stays as is, a new or changed asset goes to
  assets/<deck_dir name>/<key>.<ext>,
- stable formatting (sort_keys, indent 1), so diffs show real changes only.
Without a file argument it reads the deck named by "file" in deck.json (first unpack: give the file).
"""

import base64
import json
import sys
from pathlib import Path

from deck import raw_block
from pack import MIME, digest

EXT = {v: k for k, v in MIME.items()} | {"image/jpeg": ".jpg"}


def dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def unpack(deck_dir: Path, html_file: str | None = None) -> None:
    slides_dir = deck_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)
    old = json.loads((deck_dir / "deck.json").read_text(encoding="utf-8")) if (deck_dir / "deck.json").exists() else {}
    src = Path(html_file or old["file"])
    payload = raw_block(src.read_text(encoding="utf-8"))
    doc = json.loads(payload)

    assets = {}
    for key, uri in doc.pop("assets", {}).items():
        head, b64 = uri.split(",", 1)
        data = base64.b64decode(b64)
        known = old.get("assets", {}).get(key)
        if known and Path(known).exists() and Path(known).read_bytes() == data:
            assets[key] = known
            continue
        mime = head[5:].split(";")[0]
        path = Path("assets") / deck_dir.name.lower() / f"{key}{EXT.get(mime, '.bin')}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        assets[key] = path.as_posix()
        print("asset:", assets[key])

    slides = doc.pop("slides")
    keep = set()
    for s in slides:
        f = slides_dir / f"{s['id']}.json"
        keep.add(f.name)
        text = dump(s)
        if not f.exists() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8")
            print("slide:", f.name)
    for f in slides_dir.glob("*.json"):
        if f.name not in keep:
            f.unlink()
            print("removed:", f.name)

    meta = {"file": src.as_posix(), **doc, "assets": assets, "slides": [s["id"] for s in slides]}
    (deck_dir / "deck.json").write_text(dump(meta), encoding="utf-8")
    (deck_dir / ".packed").write_text(digest(payload))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    unpack(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
