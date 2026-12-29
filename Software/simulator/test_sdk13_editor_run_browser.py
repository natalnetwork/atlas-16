"""Actual offline Chromium: test BASIC from a committed editor snapshot."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chromium):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=browser.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        assert p.locator("#testBasic").count()==1,"Editor needs BASIC test action"
        assert p.locator("#testBasic").is_disabled()
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.mem[14461]&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        def app():
            p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        def send(s):
            p.locator("#command").fill(s);p.locator("#send").click();app()
        def key(k):
            old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press(k)
            p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        def close():
            p.locator("#screen").focus();p.keyboard.press("Escape")
            p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        original_disk=p.evaluate("Array.from(cpu.disk)")
        send("NEW WELT.BAS")
        for c in 'PRINT "Hello World"':key("Space" if c==" " else c)
        key("Enter")
        for c in "EXIT 0":key("Space" if c==" " else c)
        snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]=='PRINT "Hello World"\nEXIT 0'
        assert p.locator("#testBasic").is_enabled()
        p.locator("#testBasic").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "Hello World\nBASIC OK 0" in p.locator("#basicTestOutput").inner_text()
        assert p.evaluate("nativeDocumentSnapshot()")==snap
        assert p.evaluate("cpu.mem[155]===14") and p.evaluate("Array.from(cpu.disk)")==original_disk
        p.screenshot(path=str(html.parent/"editor-basic-test.png"),full_page=True)
        key("F1");assert p.evaluate("cpu.graphics")
        p.locator("#testBasic").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "Hello World\nBASIC OK 0" in p.locator("#basicTestOutput").inner_text()
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("cpu.graphics")
        close()
        send("OPEN STRERR.BAS");snap=p.evaluate("nativeDocumentSnapshot()")
        p.locator("#testBasic").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "BASIC ERROR 4 LINE 3" in p.locator("#basicTestOutput").inner_text()
        assert "First" not in p.locator("#basicTestOutput").inner_text()
        assert p.evaluate("nativeDocumentSnapshot()")==snap
        close()
        send("OPEN STRINGS.BAS")
        p.locator("#testBasic").click();p.locator("#cancelBasicTest").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Abgebrochen')",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot().text.includes('Hello World')")
        assert p.evaluate("Array.from(cpu.disk)")==original_disk
        close();send("NEW TEST.PY");assert p.locator("#testBasic").is_disabled();close()
        send("WOPEN LETTER.TXT");assert p.locator("#testBasic").is_disabled()
        assert not errors and not web,(errors,web)
        print("PASS actual Chromium BASIC test action in TEXT and GUI; source/caret/disk unchanged, atomic error, cancellation, other profiles disabled, no web/JS errors")
        browser.close()
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
