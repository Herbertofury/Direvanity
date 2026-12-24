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

                # Real keyboard Escape must dismiss the inventory from its
                # search/select controls, not only ordinary modal buttons.
                ctx, page = context()
                try:
                    start(page, "Fixture Keyboard")
                    opener = page.locator("#inventory")
                    modal = page.locator("#modal")
                    expect(page.locator("#pause")).to_have_text("Pause")
                    opener.focus()
                    opener.press("Enter")
                    expect(modal).to_be_visible()
                    search = page.locator("#inventory-search")
                    search.fill("fixture")
                    expect(search).to_be_focused()
                    # Synthetic browser event, not a physical IME test.
                    # Composing Escape belongs to the editor/IME, not the dialog.
                    result = search.evaluate("""el => {
                        const event = new KeyboardEvent('keydown', {
                            key:'Escape', isComposing:true, bubbles:true, cancelable:true
                        });
                        el.dispatchEvent(event);
                        return [event.isComposing, event.defaultPrevented];
                    }""")
                    assert result == [True, False], result
                    expect(modal).to_be_visible()
                    expect(search).to_be_focused()
                    expect(search).to_have_value("fixture")
                    result = search.evaluate("""el => {
                        const event = new KeyboardEvent('keydown', {
                            key:'Escape', bubbles:true, cancelable:true
                        });
                        Object.defineProperty(event, 'keyCode', {value:229});
                        el.dispatchEvent(event);
                        return [event.keyCode, event.defaultPrevented];
                    }""")
                    assert result == [229, False], result
                    expect(modal).to_be_visible()
                    expect(search).to_have_value("fixture")
                    search.press("Escape")
                    expect(modal).to_be_hidden()
                    expect(opener).to_be_focused()
                    expect(page.locator("#pause")).to_have_text("Pause")

                    pause(page)
                    opener.focus()
                    opener.press("Enter")
                    expect(modal).to_be_visible()
                    sort = page.locator("#inventory-sort")
                    sort.focus()
                    expect(sort).to_be_focused()
                    sort.press("Escape")
                    expect(modal).to_be_hidden()
                    expect(opener).to_be_focused()
                    expect(page.locator("#pause")).to_have_text("Resume")

                    opener.press("Enter")
                    expect(modal).to_be_visible()
                    close = page.locator("#close-modal")
                    expect(close).to_be_focused()
                    close.press("Escape")
                    expect(modal).to_be_hidden()
                    expect(opener).to_be_focused()
                    expect(page.locator("#pause")).to_have_text("Resume")
                    cases.append("inventory keyboard Escape from search/select/button and composing guards")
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
                # Create a second valid save through the actual engine, not by
                # editing the seed JSON or reading a real user's character.
                ctx, page = context()
                try:
                    start(page, "Fixture Newer")
                    pause(page)
                    newer_payload = export_character(page, "Fixture Newer")
                    newer_raw = json.dumps(newer_payload)
                finally:
                    ctx.close()

                def select_save(page, filename, content):
                    page.locator("#import-file").set_input_files({
                        "name": filename, "mimeType": "application/json",
                        "buffer": content.encode("utf-8"),
                    })

                def delay_import(page, content):
                    # Delay only the selected real File read in this disposable
                    # browser. App code and engine bytes are never replaced.
                    page.evaluate("""() => {
                      const original = File.prototype.text;
                      File.prototype.text = function(){
                        if(this.name!=='slow.json') return original.call(this);
                        return new Promise((resolve,reject)=>{
                          original.call(this).then(raw=>{
                            window.__finishFixtureImport = fail =>
                              fail ? reject(new Error('synthetic late read failure')) : resolve(raw);
                            document.getElementById('import-file').dataset.fixturePending='true';
                          },reject);
                        });
                      };
                    }""")
                    select_save(page, "slow.json", content)
                    expect(page.locator("#import-file")).to_have_attribute("data-fixture-pending", "true")

                def finish_import(page, fail=False):
                    page.evaluate("""async fail => {
                      const finish=window.__finishFixtureImport;
                      delete window.__finishFixtureImport;
                      delete document.getElementById('import-file').dataset.fixturePending;
                      finish(fail);
                      await new Promise(requestAnimationFrame);
                      await new Promise(requestAnimationFrame);
                    }""", fail)

                def unchanged_after_late_read(page, name, *, fail=False):
                    pause(page)
                    before = storage(page)
                    notice_before = page.locator("#notice").inner_text()
                    finish_import(page, fail)
                    expect(page.locator("#hero-name")).to_have_text(name)
                    expect(page.locator("#hud")).to_be_visible()
                    assert storage(page) == before, "obsolete import changed saved roster or character bytes"
                    assert page.locator("#notice").inner_text() == notice_before
                    export_character(page, name)
                    assert storage(page) == before

                ctx, page = context()
                try:
                    delay_import(page, raw)
                    select_save(page, "newer.json", newer_raw)
                    expect(page.locator("#hero-name")).to_have_text("Fixture Newer")
                    unchanged_after_late_read(page, "Fixture Newer")
                    assert len(json.loads(storage(page)[INDEX])) == 1
                    cases.append("newer import wins delayed older valid file without extra save")
                finally:
                    ctx.close()

                ctx, page = context()
                try:
                    delay_import(page, raw)
                    start(page, PROBE_NAME)
                    unchanged_after_late_read(page, PROBE_NAME)
                    assert len(json.loads(storage(page)[INDEX])) == 1
                    cases.append("explicit new campaign wins delayed older valid import")
                finally:
                    ctx.close()

                ctx, page = context()
                try:
                    page.evaluate("(values) => {for (const [k,v] of Object.entries(values)) localStorage.setItem(k,v)}", saved)
                    page.reload()
                    ready(page)
                    delay_import(page, newer_raw)
                    page.locator("#saved-characters").select_option(slot)
                    page.locator("#continue").click()
                    expect(page.locator("#hero-name")).to_have_text(SEED_NAME)
                    unchanged_after_late_read(page, SEED_NAME)
                    assert storage(page) == saved
                    cases.append("explicit continue wins delayed older valid import")
                finally:
                    ctx.close()

                ctx, page = context()
                try:
                    delay_import(page, raw)
                    start(page, PROBE_NAME)
                    unchanged_after_late_read(page, PROBE_NAME, fail=True)
                    cases.append("obsolete rejected read cannot replace active campaign notice")
                finally:
                    ctx.close()

                print(json.dumps({"completed_before_valid_retry": cases}), flush=True)
                ctx, page = context()
                try:
                    page.locator("#import-file").set_input_files([])
                    expect(page.locator("#creator")).to_be_visible()
                    assert storage(page) == {}
                    select_save(page, "invalid.json", "{bad")
                    expect(page.locator("#notice")).to_contain_text("Import failed:")
                    expect(page.locator("#creator")).to_be_visible()
                    assert storage(page) == {}
                    # A fresh valid selection is still usable after refusal.
                    select_save(page, "valid.json", newer_raw)
                    expect(page.locator("#hero-name")).to_have_text("Fixture Newer")
                    # Diagnose the observed pause locator timeout without
                    # weakening actual mounted control readiness or operation.
                    hud = page.locator("#hud")
                    pause_control = page.locator("#pause")
                    expect(hud).to_be_attached()
                    expect(hud).to_be_visible()
                    expect(page.locator("#creator")).to_be_hidden()
                    expect(pause_control).to_be_attached()
                    expect(pause_control).to_be_visible()
                    expect(pause_control).to_be_enabled()
                    current = pause_control.text_content()
                    assert current in ("Pause", "Resume")
                    if current == "Pause":
                        pause_control.click()
                    expect(pause_control).to_have_text("Resume")
                    export_character(page, "Fixture Newer")
                    assert len(json.loads(storage(page)[INDEX])) == 1
                    cases.append("cancel and latest malformed import preserve roster; valid retry works")
                except Exception:
                    # Bounded synthetic diagnostics, never the character save,
                    # storage contents, screenshots or private browser data.
                    try:
                        diagnostic = page.locator("html").evaluate("""el=>{
                          const info=id=>{
                            const node=document.getElementById(id);
                            return {present:!!node, visible:!!node&&node.getClientRects().length>0,
                                    disabled:!!node&&Boolean(node.disabled)};
                          };
                          return {engineReady:el.dataset.engineReady==='true',
                                  ready:document.readyState,
                                  hud:info('hud'), creator:info('creator'), pause:info('pause'),
                                  pauseText:(document.getElementById('pause')?.textContent||'').slice(0,24)};
                        }""", timeout=1000)
                        print(json.dumps({"valid_retry_failure_fixture": diagnostic}), flush=True)
                    except Exception as error:
                        print(json.dumps({"valid_retry_failure_fixture": "diagnostic unavailable",
                                          "error_type": type(error).__name__}), flush=True)
                    raise
                finally:
                    ctx.close()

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
