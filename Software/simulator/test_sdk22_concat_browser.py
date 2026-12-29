"""Actual native BASIC concatenation from INPUT and STR$, TEXT and GUI."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]

def run(html,chromium):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri());p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        original=p.evaluate("Array.from(cpu.disk)")
        def command(s):
            old=p.evaluate("cpu.mem[187]");p.locator("#command").fill(s);p.locator("#send").click();return old
        def done(old,want):
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            got=p.evaluate("Array.from(cpu.mem.slice(9990,9994))");assert got==want,(got,want)
        old=command("BASIC CONCAT.BAS")
        p.wait_for_function("cpu.mem[155]===19&&cpu.mem[5866]===6&&!cpu.mem[13619]",timeout=60000)
        p.locator("#screen").focus();p.keyboard.type("Atlas");p.keyboard.press("Enter");done(old,[1,12,3,0])
        done(command("BASIC CONCAP.BAS"),[6,0,0,4])
        command("OPEN CONCAT.BAS")
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==(ROOT/"Software/sdk/CONCAT.BAS").read_text()
        def direct():
            p.locator("#testBasic").click()
            p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            p.locator("#basicInputValue").fill("Atlas");p.locator("#basicInputValue").press("Enter")
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            assert "Hello Atlas!\nAnswer: 42\nHello Atlas!\nBASIC OK 12" in p.locator("#basicTestOutput").inner_text()
            assert p.evaluate("nativeDocumentSnapshot()")==snap
        direct();p.screenshot(path=str(html.parent/"editor-concat-test.png"),full_page=True)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        direct();assert p.evaluate("cpu.graphics")
        p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        command("OPEN CONCAP.BAS")
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        p.locator("#testBasic").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "BASIC ERROR 6 LINE 4" in p.locator("#basicTestOutput").inner_text() and "Withheld" not in p.locator("#basicTestOutput").inner_text()
        assert p.evaluate("Array.from(cpu.disk)")==original and not errors and not web
        b.close()
    print("PASS native concat shell/direct TEXT and GUI, typed INPUT and STR, immutable snapshot and capacity error")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
