"""Capture screenshots of the running app and check for horizontal overflow.

Requires the app to be running (python run.py) and Microsoft Edge or Chrome.
    python scripts/take_screenshots.py [--base http://localhost:5000] [--out docs/screenshots]
"""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOTS = [
    # name, path, viewport width, full page?
    ("01_home_all_restaurants", "/restaurants", 1440, False),
    ("02_search_kiku", "/restaurants?q=Kiku+Ramen+House", 1440, False),
    ("03_filter_tempe", "/restaurants?city=Tempe", 1440, False),
    ("04_combined_filters", "/restaurants?q=lime&city=Phoenix&cuisine=Vietnamese", 1440, False),
    ("05_empty_state", "/restaurants?q=Burger+Palace&city=Mesa", 1440, False),
    ("06_detail_kiku", "DETAIL:Kiku Ramen House", 1440, True),
    ("07_mobile_home", "/restaurants", 390, False),
    ("08_mobile_detail", "DETAIL:Sonoran Sun Taqueria", 390, True),
    ("09_tablet_filter_cuisine", "/restaurants?cuisine=Thai", 900, False),
    ("10_full_listing", "/restaurants", 1280, True),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:5000")
    ap.add_argument("--error-base", default="", help="optional server with DB down, for the error page")
    ap.add_argument("--out", default="docs/screenshots")
    ap.add_argument("--channel", default="msedge")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        for name, path, width, full in SHOTS:
            page = browser.new_page(viewport={"width": width, "height": 900 if width > 600 else 844},
                                    device_scale_factor=1 if width > 600 else 2)
            if path.startswith("DETAIL:"):
                page.goto(f"{args.base}/restaurants?q=" + path[7:].replace(" ", "+"))
                page.click(".card-link")
            else:
                page.goto(args.base + path)
            page.wait_for_load_state("networkidle")
            overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            report[name] = {"url": page.url, "width": width, "horizontal_overflow_px": overflow,
                            "title": page.title()}
            page.screenshot(path=str(out / f"{name}.png"), full_page=full)
            page.close()

        if args.error_base:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(args.error_base + "/restaurants")
            page.screenshot(path=str(out / "11_database_error.png"))
            report["11_database_error"] = {"url": page.url, "title": page.title()}
            page.close()
        browser.close()

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
