"""Download the latest Bento Slides release as a pristine shell for pack.py / deck.write_deck.

Usage: python fetch_runtime.py [out=scripts/bento_runtime.html]
Verifies the SHA-256 against the release manifest and checks the empty #bento-doc block. An existing different
shell is kept as <out>.<old version>.bak. Standard library only.
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

from deck import EMPTY, shell_version

MANIFEST = "https://bento.page/releases/slides/manifest.json"


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "bento-fetch-runtime"})
    return urllib.request.urlopen(req, timeout=60).read()


out = Path(sys.argv[1] if len(sys.argv) > 1 else "scripts/bento_runtime.html")
info = json.loads(json.loads(get(MANIFEST))["payload"])
data = get(info["url"])
assert hashlib.sha256(data).hexdigest() == info["sha256"], "SHA-256 differs from the manifest, not saved"
assert data.decode("utf-8").count(EMPTY) == 1, "release has no empty #bento-doc block, not saved"
if out.exists():
    if out.read_bytes() == data:
        sys.exit(f"{out} is already {info['version']}")
    backup = out.with_name(f"{out.name}.{shell_version(out).split(' ')[0]}.bak")
    out.replace(backup)
    print("previous shell kept as", backup)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(data)
print(f"{out}: Bento Slides {info['version']} (shell {shell_version(out)})")
