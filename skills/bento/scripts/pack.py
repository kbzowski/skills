"""Assemble a deck from JSON sources: <deck_dir>/deck.json + <deck_dir>/slides/<id>.json -> <file>.bento.html.

Usage (from the project root): python pack.py <deck_dir> [--runtime scripts/bento_runtime.html] [--force]

deck.json is the Bento document without slides, plus:
  "file":   output .bento.html, relative to the project root (current directory),
  "slides": slide ids in show order (slide file = slides/<id>.json, its "id" must match),
  "assets": {key: file path relative to the project root}; pack turns them into data URIs.
Guard: if the .bento.html was saved in Bento after the last pack/unpack, pack refuses (run unpack.py first so
the hand edits land in JSON). --force overwrites them.
"""

import base64
import hashlib
import json
import sys
from pathlib import Path

from deck import raw_block, write_deck

MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif",
        ".svg": "image/svg+xml", ".woff2": "font/woff2", ".ttf": "font/ttf", ".mp4": "video/mp4", ".webm": "video/webm"}


def digest(payload: str) -> str:
    return hashlib.sha1(payload.encode()).hexdigest()


def build_doc(deck_dir: Path) -> tuple[dict, str]:
    meta = json.loads((deck_dir / "deck.json").read_text(encoding="utf-8"))
    out_name = meta.pop("file")
    order = meta.pop("slides")
    doc = dict(meta)
    doc["assets"] = {}
    for key, rel in meta.get("assets", {}).items():
        p = Path(rel)
        doc["assets"][key] = f"data:{MIME[p.suffix.lower()]};base64," + base64.b64encode(p.read_bytes()).decode()
    doc["slides"] = [json.loads((deck_dir / "slides" / f"{sid}.json").read_text(encoding="utf-8")) for sid in order]
    ids = [s["id"] for s in doc["slides"]]
    assert ids == order, f"slide file id differs from its file name: {set(ids) ^ set(order)}"
    return doc, out_name


def pack(deck_dir: Path, runtime: Path, force: bool = False) -> Path:
    doc, out_name = build_doc(deck_dir)
    target = Path(out_name)
    stamp = deck_dir / ".packed"
    if target.exists() and not force:
        current = digest(raw_block(target.read_text(encoding="utf-8")))
        if not stamp.exists() or stamp.read_text().strip() != current:
            sys.exit(f"{out_name} was edited in Bento since the last pack/unpack; run unpack.py {deck_dir} first"
                     " (or --force to overwrite the hand edits)")
    payload = write_deck(doc, target, runtime)
    stamp.write_text(digest(payload))
    print(f"{target.name}: {len(doc['slides'])} slides, {len(doc['assets'])} assets, {target.stat().st_size // 1024} KB")
    return target


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    rt = sys.argv[sys.argv.index("--runtime") + 1] if "--runtime" in sys.argv else "scripts/bento_runtime.html"
    if rt in args:
        args.remove(rt)
    pack(Path(args[0]), Path(rt), force="--force" in sys.argv)
