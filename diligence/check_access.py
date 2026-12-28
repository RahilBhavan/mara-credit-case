"""Inspect the rendered accessibility tree without representing a screen-reader session."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

if not __debug__:
    raise SystemExit("Browser assertions must be enabled")

with sync_playwright() as pw:
    for engine in [pw.chromium, pw.firefox, pw.webkit]:
        browser = engine.launch(executable_path=os.getenv(engine.name.upper() + "_BIN"))
        print(engine.name, browser.version, flush=True)
        for width in [390, 1440]:
            page = browser.new_page(
                viewport={"width": width, "height": 844}, forced_colors="active"
            )
            page.goto(Path(sys.argv[1]).resolve().as_uri())
            heading = page.get_by_role("heading", level=1).aria_snapshot()
            selector = page.get_by_role("combobox")
            label = selector.aria_snapshot().splitlines()[0]
            assert "$3 million" in heading and "$0 drawable" in heading, heading
            assert "Choose a scenario" in label, label
            assert page.get_by_role("link", name="One-page memo").count() == 1
            for scenario, expected in [
                ("base", "$3,870,600"),
                ("correlated_portfolio_stress", "$2,661,000"),
            ]:
                selector.select_option(scenario)
                status = page.get_by_role("status").aria_snapshot()
                assert expected in status and "Drawable" in status, status
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            print(width, heading, label, "status changes exposed", flush=True)
            page.close()
        browser.close()
