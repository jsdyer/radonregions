"""Exercise the published search and a saved result at the project subpath."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SLUG = ROOT.name


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
        shutil.copytree(ROOT / "dist", Path(tmp) / SLUG)
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(QuietHandler, directory=tmp)
        )
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = api.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        try:
            for width in (1280, 390, 320):
                page = browser.new_page(viewport={"width": width, "height": 844})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                base = f"http://127.0.0.1:{server.server_port}/{SLUG}/"
                page.goto(base)
                page.screenshot(path=str(screenshots / f"{width}.png"))
                expect(page.locator("#summary")).to_contain_text(
                    "14.4 percentage points"
                )
                chart = page.locator("#ranked li:visible")
                expect(chart).to_have_count(5)
                expect(chart.first).to_contain_text("Brandon")
                page.select_option("#order", "size")
                sizes = [int(s.split()[0]) for s in chart.locator("small").all_text_contents()]
                assert sizes==sorted(sizes, reverse=True)
                page.select_option("#order", "name")
                page.locator("#reset").click()
                expect(page.locator("#order")).to_have_value("share")
                expect(chart.first).to_contain_text("Brandon")
                page.locator("#more").click()
                expect(chart).to_have_count(121)
                page.select_option("#level", "high")
                expect(chart.first).to_contain_text("16.5%")
                page.select_option("#province", "ON")
                page.fill("#find", "Durham")
                expect(chart).to_have_count(1)
                expect(chart).to_contain_text("95 homes")
                page.fill("#minimum", "96")
                expect(page.locator("#found")).to_contain_text("No matching")
                page.fill("#minimum", "95")
                chart.first.locator("button").click()
                expect(page.locator("#a")).to_have_value("3530")
                expect(page.locator("#samples")).to_contain_text("4.6% of residents")
                assert "a=3530&b=5913#compare" in page.url
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.reload()
                expect(page.locator("#a")).to_have_value("3530")
                expect(page.locator("#samples .high-track")).to_have_count(2)
                page.locator("#swap").click()
                expect(page.locator("#a")).to_have_value("5913")
                expect(page.locator("#b")).to_have_value("3530")
                page.go_back()
                expect(page.locator("#a")).to_have_value("3530")
                page.select_option("#a", "6001")
                page.select_option("#b", "6101")
                page.get_by_role("button", name="Compare regions").click()
                expect(page.locator("#summary")).to_contain_text(
                    "14.2 percentage points"
                )
                page.reload()
                expect(page.locator("#a")).to_have_value("6001")
                page.locator("#profile-links a").first.click()
                expect(page.locator("h1")).to_contain_text("Yukon")
                expect(page.locator("main")).to_contain_text("225")
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                assert not errors, errors
                page.close()
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
