# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Check a deck: print window.bento.validate() and save a PNG of every slide (editor stage, ~1160 px wide on 1.3.0).

Usage: uv run render_slides.py deck.bento.html [out_dir]     (default out_dir: render/<deck name>)
Needs a Chromium for Playwright once: uv run --with playwright playwright install chromium
Expect one false positive: `broken-link` for an element `link` that is an http(s) URL.
"""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

if len(sys.argv) < 2:
    sys.exit(__doc__)
deck = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("render") / deck.name.split(".")[0]
out.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1760, "height": 1100}, locale="en-US")
    page.goto(deck.as_uri())
    page.wait_for_selector(".ed-stage")
    page.wait_for_timeout(2500)

    report = page.evaluate("() => { const v = window.bento.validate();"
                           " return {counts: v.counts, findings: v.findings.filter(f => f.severity !== 'info')}; }")
    print(json.dumps(report, ensure_ascii=False, indent=1))

    thumbs = page.locator(".ed-thumb")
    for i in range(thumbs.count()):
        thumbs.nth(i).click()
        page.wait_for_timeout(1200)  # let fx.enter and countUp finish
        page.locator(".ed-stage").screenshot(path=out / f"{i + 1:02d}.png")
    print(out, thumbs.count(), "slides")
    b.close()
