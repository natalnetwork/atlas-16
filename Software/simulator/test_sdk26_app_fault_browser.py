"""Actual native preview: runtime faults must not look like normal closure."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html, chromium):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(chromium.resolve()), args=["--no-sandbox","--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(html.resolve().as_uri())
        page.locator("#run").click()
        ready="cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]"
        page.wait_for_function(ready+"&&cpu.mem[189]===1&&cpu.mem[3000]===1",timeout=60000)
        original=page.evaluate("Array.from(cpu.disk)")
        def enter(name,source):
            page.locator("#command").fill("NEW "+name);page.locator("#send").click()
            page.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
            for c in source:
                old=page.evaluate("cpu.mem[2806]")
                page.locator("#screen").focus();page.keyboard.press("Enter" if c=="\n" else "Space" if c==" " else c)
                page.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
            snap=page.evaluate("nativeDocumentSnapshot()")
            assert [x.strip() for x in snap["text"].splitlines()]==source.splitlines()
            page.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
            return snap
        source='APP TEXT\nDIM S$(1)\nON START\nS$="A"\nENDON\nON KEY\nS$=S$+"B"\nENDON\nDRAW TEXT\nLABEL 0,0,S$\nENDDRAW'
        snap=enter("FAIL.BAS",source)
        page.locator("#testAppText").click()
        page.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&!appPreviewJob.busy",timeout=60000)
        # Keep a test reference to the real guest, not a mock status value.
        page.evaluate("window.faultGuest=appPreviewJob.controller.guest")
        page.locator("#appPreviewCanvas").focus();page.keyboard.press("X")
        page.wait_for_function("!appPreviewJob",timeout=60000)
        native=page.evaluate("[faultGuest.mem[188],faultGuest.mem[2804],faultGuest.mem[2805],faultGuest.mem[2785]]")
        assert native==[68,6,0,0],native
        assert page.evaluate("nativeDocumentSnapshot()")==snap and page.evaluate("Array.from(cpu.disk)")==original
        status=page.locator("#appPreviewStatus").inner_text()
        print("Native response, VM status, lifecycle:",native,"; visible:",status,flush=True)
        assert "APP_MEMORY" in status and "6" in status and "Editor unverändert" in status,status
        # The same source can be restarted and explicitly closed normally.
        page.locator("#testAppText").click()
        page.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&!appPreviewJob.busy",timeout=60000)
        page.locator("#closeAppPreview").click();page.wait_for_function("!appPreviewJob",timeout=60000)
        assert "APP geschlossen" in page.locator("#appPreviewStatus").inner_text()
        assert page.evaluate("nativeDocumentSnapshot()")==snap and page.evaluate("Array.from(cpu.disk)")==original
        # Invalid START transaction also returns the native status rather
        # than a generic shell number. It never publishes an APP frame.
        page.locator("#screen").focus();page.keyboard.press("Escape")
        page.wait_for_function(ready,timeout=60000)
        start_snap=enter("STARTBAD.BAS",'APP TEXT\nDIM S$(1)\nON START\nS$="A"\nS$=S$+"B"\nENDON\nDRAW TEXT\nLABEL 0,0,S$\nENDDRAW')
        page.locator("#testAppText").click()
        page.wait_for_function("!appPreviewJob",timeout=60000)
        status=page.locator("#appPreviewStatus").inner_text()
        assert "APP_MEMORY" in status and "6" in status and "Editor unverändert" in status,status
        assert page.evaluate("nativeDocumentSnapshot()")==start_snap and page.evaluate("Array.from(cpu.disk)")==original
        assert not errors and not web
        browser.close()
    print("PASS actual native APP start/event fault diagnostics, immutable primary guest and normal closure")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("html",type=Path);p.add_argument("--chromium",type=Path,required=True);a=p.parse_args();run(a.html,a.chromium)
