"""Take the app screenshots in docs/img.

    crosswalk app --headless --port 8501
    pip install playwright
    python scripts/screenshots.py --url http://localhost:8501

It drives an installed Edge or Chrome (--channel), so Playwright does not
need to download a browser.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

# Tab to open, and text that shows once that tab has drawn.
TABS = {
    "app-map": ("Map", "split source units"),
    "app-crosswalk": ("Crosswalk", "Download crosswalk CSV"),
    "app-quality": ("Quality report", "Overall:"),
}
WIDTH, HEIGHT = 1400, 1000


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:8501")
    ap.add_argument("--out", type=Path, default=Path("docs/img"))
    ap.add_argument("--channel", default="msedge", help="msedge or chrome")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        page = browser.new_page(color_scheme="light", viewport={"width": WIDTH, "height": HEIGHT})
        page.goto(args.url)
        # The first build intersects the layers, which takes a few seconds.
        page.get_by_text("Crosswalk rows").wait_for(timeout=180_000)
        for name, (tab, ready_text) in TABS.items():
            page.get_by_role("tab", name=tab).click()
            page.get_by_text(ready_text).first.wait_for(timeout=60_000)
            # Leaflet fetches map tiles after the page reports ready.
            page.wait_for_timeout(4000)
            path = args.out / f"{name}.png"
            page.screenshot(path=str(path))
            print(f"wrote {path}")
        browser.close()


if __name__ == "__main__":
    main()
