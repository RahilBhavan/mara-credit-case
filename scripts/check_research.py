"""Validate the final site with offline navigation and loopback HTTP downloads."""

import json, threading, sys, shutil, zipfile, os, hashlib

if not __debug__:
    raise SystemExit("Assertions required for browser checks")
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from bs4 import BeautifulSoup

dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True, parents=True)
site = Path(sys.argv[2] if len(sys.argv) > 2 else "research-dist").resolve()
for line in (site / "SHA256SUMS").read_text().splitlines():
    digest, name = line.split("  ", 1)
    assert hashlib.sha256((site / name).read_bytes()).hexdigest() == digest, name


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(site)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/" % server.server_port
pdf = PdfReader(site / "mara-credit-case.pdf")
print(
    "pages",
    len(pdf.pages),
    pdf.pages[0].mediabox,
    "tagged",
    bool(pdf.trailer["/Root"].get("/StructTreeRoot")),
)
print(
    "links",
    [a.get_object().get("/A", {}).get("/URI") for a in pdf.pages[0].get("/Annots", [])],
)
soup = BeautifulSoup((site / "index.html").read_text(), "html.parser")
for a in soup.select("[href]"):
    h = a["href"]
    if h.startswith("data:"):
        continue
    if h.startswith("#"):
        assert soup.find(id=h[1:]), h
    elif not h.startswith("https:"):
        assert (site / h.split("#")[0]).is_file(), h
with zipfile.ZipFile(site / "technical.zip") as z:
    assert not z.testzip()
with sync_playwright() as pw:
    for name in ["chromium", "firefox"]:
        b = getattr(pw, name).launch(
            **(
                {"executable_path": shutil.which("chromium")}
                if name == "chromium"
                else ({"executable_path": os.environ["FIREFOX_BIN"]} if os.getenv("FIREFOX_BIN") else {})
            )
        )
        print(name, b.version)
        p = b.new_page(reduced_motion="reduce", viewport={"width": 390, "height": 844})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        if name == "chromium":
            client = p.context.new_cdp_session(p)
            client.send("Network.enable")
            client.send("Network.setCacheDisabled", {"cacheDisabled": True})
            client.send(
                "Network.emulateNetworkConditions",
                dict(
                    offline=False,
                    latency=150,
                    downloadThroughput=200000,
                    uploadThroughput=100000,
                ),
            )
            p.goto(url)
            p.evaluate("document.fonts.ready")
            p.wait_for_timeout(250)
            print(
                "cold HTTP 1.6 Mbps 150ms",
                p.evaluate(
                    """()=>[performance.getEntriesByType("navigation")[0].loadEventEnd,performance.getEntriesByType("paint").map(x=>[x.name,x.startTime]),performance.getEntriesByType("resource").map(x=>[x.name.split('/').pop(),x.transferSize])]"""
                ),
            )
            client.send(
                "Network.emulateNetworkConditions",
                dict(
                    offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1
                ),
            )
            ax = client.send("Accessibility.getFullAXTree")["nodes"]
            print(
                "AX",
                [
                    (n["role"]["value"], n.get("name", {}).get("value", ""))
                    for n in ax
                    if n["role"]["value"] in ("heading", "combobox", "status")
                ],
            )
        p.goto((site / "index.html").as_uri())
        p.evaluate("document.fonts.ready")
        for width in [320, 390, 640, 768, 1024, 1440]:
            p.set_viewport_size(dict(width=width, height=900))
            overflow = p.evaluate("document.documentElement.scrollWidth-innerWidth")
            print("width", width, "overflow", overflow)
            assert overflow <= 0
            if name == "chromium" and width in [390, 1440]:
                p.screenshot(path=dest / f"view-{width}.png", full_page=True)
        p.set_viewport_size(dict(width=1280, height=960))
        p.evaluate('document.documentElement.style.zoom="200%"')
        assert p.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0
        print(
            "CSS zoom 200% overflow",
            p.evaluate("document.documentElement.scrollWidth-innerWidth"),
        )
        p.evaluate('document.documentElement.style.zoom=""')
        p.keyboard.press("Tab")
        print(
            "first focus",
            p.evaluate(
                "[document.activeElement.textContent, getComputedStyle(document.activeElement).outline]"
            ),
        )
        for _ in range(14):
            if p.evaluate('document.activeElement.id=="scenario"'):
                break
            p.keyboard.press("Tab")
        assert p.evaluate('document.activeElement.id=="scenario"')
        for key, expected in [
            ("Home", "$3,000,000"),
            ("End", "$2,389,000"),
            ("ArrowUp", "$2,000,000"),
            ("ArrowUp", "Unavailable"),
            ("ArrowUp", "Unavailable"),
        ]:
            p.keyboard.press(key)
            p.wait_for_timeout(100)
            print(
                key,
                p.locator("select").input_value(),
                p.locator("#result").inner_text().replace("\n", " "),
            )
            assert expected in p.locator("#result").inner_text()
        p.locator("details summary").first.focus()
        p.keyboard.press("Enter")
        assert p.locator("details[open]").count() == 1
        if name == "chromium":
            p.add_script_tag(
                path=str(
                    Path(os.getenv("AXE_PATH", "node_modules/axe-core/axe.min.js"))
                )
            )
            violations = p.evaluate(
                """async()=> (await axe.run()).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"""
            )
            print("axe", violations)
            assert not violations
            p.goto(url)
            for a in p.locator("a[download]").all():
                with p.expect_download(timeout=5000) as dl:
                    a.click()
                filename = dl.value.suggested_filename
                if a.get_attribute("id") == "export":
                    assert (
                        json.loads(dl.value.path().read_text())["result"]["scenario_id"]
                        == "route_delay_24h"
                    )
                else:
                    assert (
                        dl.value.path().read_bytes() == (site / filename).read_bytes()
                    )
                print(filename, "verified")
        p.goto(url)
        for row in json.loads(Path("artifacts/scenario-results.json").read_text()):
            key = row["scenario_id"]
            p.select_option("#scenario", key)
            assert key in p.url and key in p.locator("#export").get_attribute(
                "download"
            )
            for field in [
                "available_proceeds_usd",
                "recommended_amount_usd",
                "shortfall_usd",
                "cash_by_deadline_usd",
            ]:
                assert f"${float(row[field]):,.0f}" in p.locator("#result").inner_text()
        p.reload()
        assert p.locator("#scenario").input_value() == "correlated_portfolio_stress"
        p.goto(url + "decision-view.html?scenario=route_delay_24h#decisionSummary")
        assert p.locator("#amount").inner_text() == "$2,900,000"
        assert "3,940,267" in p.locator("#thresholdQty").inner_text()
        for quantity, expected in [(3940266, "$2,900,000"), (3940267, "$3,000,000")]:
            p.fill("#labQuantity", str(quantity))
            assert p.locator("#labRecommendation").inner_text() == expected
        p.fill("#labQuantity", "4000000")
        p.fill("#labStress", "0.03463476")
        assert p.locator("#labRecommendation").inner_text() == "$3,000,000"
        p.fill("#labStress", "0.034635")
        assert p.locator("#labRecommendation").inner_text() == "$2,900,000"
        p.fill("#labStress", "0.02")
        p.locator("#labDelay").focus()
        p.keyboard.press("Home")
        for _ in range(11):
            p.keyboard.press("ArrowRight")
        assert p.locator("#labRecommendation").inner_text() == "$3,000,000"
        p.keyboard.press("ArrowRight")
        assert p.locator("#labRecommendation").inner_text() == "$2,900,000"
        p.goto(url + "#whatIfLab")
        p.wait_for_url("**/decision-view.html*")
        assert p.locator("#whatIfLab").is_visible()
        assert not errors, errors
        print(
            "11 cases, reload, links, exact quantity, price and hour boundaries passed"
        )
        b.close()
server.shutdown()
(dest / "browser-receipt.json").write_text(
    json.dumps(
        {
            "status": "pass",
            "site_manifest": hashlib.sha256(
                (site / "SHA256SUMS").read_bytes()
            ).hexdigest(),
            "browsers": ["chromium", "firefox"],
        },
        indent=2,
    )
    + "\n"
)
