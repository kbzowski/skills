"""Read and write the JSON document inside a Bento deck (.bento.html). Standard library only.

Library (scripts in this folder import it; from elsewhere add the folder to sys.path):
    from deck import read_doc, write_deck, shell_version
CLI:
    python deck.py info deck.bento.html      title, slide count, shell version, top-level keys
    python deck.py check-runtime shell.html  confirm a pristine shell (empty #bento-doc) and its version
"""

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DOC_RE = re.compile(r'(<script type="application/bento\+json" id="bento-doc">)(.*?)(</script>)', re.S)
RT_RE = re.compile(r'<script id="bento-rt"[^>]*>(.*?)</script>', re.S)
EMPTY = '<script type="application/bento+json" id="bento-doc"></script>'

# SHA-1 (first 16 hex) of the bento-rt block; add a row when a new release is adopted
KNOWN_SHELLS = {
    "523d1692c01c80ea": "1.3.0",
    "217e9306c089eae8": "1.2.13",
    "96951ffd8ddfec92": "1.2.9",
    "890b9791e96c7f1f": "1.2.6",
    "957f628ef0479880": "1.2.5",
}


def raw_block(html: str) -> str:
    m = DOC_RE.search(html)
    assert m, "no #bento-doc block"
    return m.group(2)


def read_doc(path, assets: bool = False) -> dict:
    """Parsed document; `assets` (megabytes of base64) is dropped unless asked for."""
    doc = json.loads(raw_block(Path(path).read_text(encoding="utf-8")))
    if not assets:
        doc.pop("assets", None)
    return doc


def shell_version(path) -> str:
    m = RT_RE.search(Path(path).read_text(encoding="utf-8"))
    if not m:
        return "no bento-rt block"
    h = hashlib.sha1(m.group(1).encode()).hexdigest()[:16]
    return KNOWN_SHELLS.get(h, f"unknown ({h})")


def write_deck(doc: dict, target, runtime) -> str:
    """Splice `doc` into a fresh copy of the pristine shell `runtime` and write `target`.

    Sets `modified` (otherwise the browser offers to restore its older IndexedDB copy over the rebuild) and
    carries `docId`/`collab` over from an existing target when `doc` lacks them (never mint or drop them).
    Returns the payload written, so callers can hash it.
    """
    target = Path(target)
    if target.exists():
        old = read_doc(target)
        for key in ("docId", "collab"):
            if key in old and key not in doc:
                doc[key] = old[key]
    doc["modified"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    assert doc.get("format") == "bento/slides" and doc.get("slides"), "not a bento/slides document with slides"
    payload = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    shell = Path(runtime).read_text(encoding="utf-8")
    assert shell.count(EMPTY) == 1, f"{runtime} is not a pristine shell (needs exactly one empty #bento-doc)"
    target.write_text(shell.replace(EMPTY, EMPTY[:-9] + payload + "</script>"), encoding="utf-8")
    back = read_doc(target)  # a broken document would boot the starter deck without any error
    assert back.get("title") == doc.get("title") and len(back["slides"]) == len(doc["slides"])
    return payload


def _info(path):
    doc = read_doc(path)
    print(f"{Path(path).name}: \"{doc.get('title')}\", {len(doc.get('slides', []))} slides, "
          f"shell {shell_version(path)}")
    print("keys:", ", ".join(doc))


def _check_runtime(path):
    html = Path(path).read_text(encoding="utf-8")
    print(f"empty #bento-doc: {html.count(EMPTY) == 1}, shell {shell_version(path)}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("info", "check-runtime"):
        sys.exit(__doc__)
    (_info if sys.argv[1] == "info" else _check_runtime)(sys.argv[2])
