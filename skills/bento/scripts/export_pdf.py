# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Export a deck to PDF through Bento's own "Export PDF (print)" button: vector text, clickable links.

Usage: uv run export_pdf.py deck.bento.html [out.pdf]     (default: pdf/<deck name>.pdf)
Bento skips stateOf and hidden slides, shows every fx.step at once, and needs a deck without readonly:true.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

if len(sys.argv) < 2:
    sys.exit(__doc__)
deck = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("pdf") / (deck.name.split(".")[0] + ".pdf")
out.parent.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    # the button title is translated in other UI languages, so pin English
    page = b.new_page(viewport={"width": 1760, "height": 1100}, locale="en-US")
    # Bento builds the print pages and calls window.print(); stub it so no dialog opens
    page.add_init_script("window.print = () => { window.__printed = true }")
    page.goto(deck.as_uri())
    page.wait_for_selector(".ed-stage")
    page.wait_for_timeout(2500)
    # 1.3.0+: data-cmd (same in every locale); older shells: title "Export PDF (print)"
    page.locator('button[data-cmd="export-pdf"], button[title^="Export PDF"]').first.click()
    page.wait_for_function("() => window.__printed", timeout=120000)
    page.evaluate("document.fonts.ready.then(() => true)")
    page.wait_for_timeout(5000)  # images on the print pages must decode
    page.pdf(path=out, prefer_css_page_size=True, print_background=True)
    b.close()
print(out)
