"""Mounted Chromium smoke for the exact self-contained campaign, using synthetic saves only."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright

INDEX = "dreadmarch-characters-v1"
LEGACY = "dreadmarch-campaign-v1"
SENTINEL = "direvanity-browser-test-sentinel"
SEED_NAME = "Fixture Seed"
PROBE_NAME = "Storage Probe"


def storage(page):
    return page.evaluate("Object.fromEntries(Object.entries(localStorage))")


def ready(page):
    page.wait_for_function("document.documentElement.dataset.engineReady === 'true'")
    expect(page.locator("#creator")).to_be_visible()
    expect(page.locator("#begin")).to_be_enabled()


def start(page, name):
    page.locator("#character-name").fill(name)
    page.locator("#begin").click()
    expect(page.locator("#hero-name")).to_have_text(name)
    expect(page.locator("#hud")).to_be_visible()
    expect(page.locator("#creator")).to_be_hidden()


def pause(page):
    if page.locator("#pause").inner_text() == "Pause":
        page.locator("#pause").click()
    expect(page.locator("#pause")).to_have_text("Resume")


def export_character(page, name):
    with page.expect_download() as event:
        page.locator("#export").click()
    download = event.value
    assert download.suggested_filename == "direvanity-character-save.json"
    payload = json.loads(download.path().read_bytes())
    assert payload["campaign"]["character"]["name"] == name
    download.delete()
    return payload


def main():
    path = Path(sys.argv[1])
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    build = json.loads(path.with_name("campaign-build.json").read_bytes())
    assert build["sha256"] == digest and build["bytes"] == len(data), "campaign build receipt mismatch"

    class CampaignHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/campaign.html":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), CampaignHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        origin = f"http://127.0.0.1:{server.server_port}"
        url = origin + "/campaign.html"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                errors = []
                cases = []

                def context():
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
                    # The artifact is self-contained. Never navigate or fetch outside
                    # this isolated loopback fixture, even if the source changes.
                    ctx.route("**/*", lambda route: route.continue_()
                              if route.request.url == url else route.abort())
                    page = ctx.new_page()
                    page.set_default_timeout(15000)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(url)
                    ready(page)
                    return ctx, page

                ctx, page = context()
                try:
                    start(page, SEED_NAME)
                    pause(page)
                    page.locator("#save").click()
                    expect(page.locator("#notice")).to_contain_text("world state saved")
                    saved = storage(page)
                    [entry] = json.loads(saved[INDEX])
                    slot = entry["id"]
                    raw = saved["dreadmarch-character:" + slot]
                    assert json.loads(raw)["campaign"]["character"]["name"] == SEED_NAME
                    export_character(page, SEED_NAME)
                    page.reload()
                    ready(page)
                    expect(page.locator("#saved-characters option")).to_have_count(1)
                    page.locator("#saved-characters").select_option(slot)
                    page.locator("#continue").click()
                    expect(page.locator("#hero-name")).to_have_text(SEED_NAME)
                    assert storage(page) == saved
                    cases.append("real save, export, reload, and continue")
                finally:
                    ctx.close()

                def malformed(label, index, usable, *, legacy=False, denied=False):
                    ctx, page = context()
                    try:
                        before = {**saved, INDEX: index, SENTINEL: "preserve unrelated bytes"}
                        if legacy:
                            before[LEGACY] = raw
                        page.evaluate(
                            "(values) => {for (const [k,v] of Object.entries(values)) localStorage.setItem(k,v)}",
                            before,
                        )
                        if denied:
                            # Fault injection on this disposable origin only, not a
                            # claim of testing browser policy or a real user profile.
                            page.add_init_script("""
                              const original = Storage.prototype.getItem;
                              Storage.prototype.getItem = function (key) {
                                if (this === localStorage && key.startsWith('dreadmarch-'))
                                  throw new DOMException('Storage denied by fixture', 'SecurityError');
                                return original.call(this, key);
                              };
                            """)
                        page.reload()
                        ready(page)
                        expect(page.locator("#creator-status")).to_contain_text("Local save access needs attention")
                        if denied:
                            expect(page.locator("#creator-status")).to_contain_text("Storage denied by fixture")
                        expect(page.locator("#saved-characters option")).to_have_count(usable)
                        if usable or legacy:
                            expect(page.locator("#continue")).to_be_enabled()
                            if usable:
                                page.locator("#saved-characters").select_option(slot)
                            page.locator("#continue").click()
                            name = SEED_NAME
                        else:
                            expect(page.locator("#continue")).to_be_disabled()
                            start(page, PROBE_NAME)
                            name = PROBE_NAME
                        expect(page.locator("#hero-name")).to_have_text(name)
                        expect(page.locator("#hud")).to_be_visible()
                        pause(page)
                        page.locator("#save").click()
                        expect(page.locator("#notice")).to_have_text(
                            re.compile(r"Save failed: .*export a portable save")
                        )
                        assert storage(page) == before, label
                        export_character(page, name)
                        assert storage(page) == before, label + " export"
                        cases.append(label)
                    finally:
                        ctx.close()

                malformed("invalid JSON", "{broken", 0)
                malformed("non-list index", "null", 0)
                malformed("mixed valid and invalid entries", json.dumps([entry, None]), 1)
                malformed("duplicate identities", json.dumps([entry, entry]), 1)
                malformed("legacy continue with invalid index", "{}", 0, legacy=True)
                malformed("synthetic denied reads", saved[INDEX], 0, denied=True)
                assert not errors, errors
                print(json.dumps({
                    "browser": browser.version,
                    "campaign_sha256": digest,
                    "case_count": len(cases), "cases": cases,
                    "fixture": "real mounted Chromium, isolated loopback, synthetic saves only",
                }))
                browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
