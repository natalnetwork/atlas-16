"""Actual offline Chromium: native string relations and atomic errors."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]

def run(html,chromium,disk_name="APPS15.IMG"):
    source=(ROOT/"Software/sdk/CMP.BAS").read_text()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=browser.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri());p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.mem[14461]&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        assert p.locator("#atlasConfStatus").inner_text()=="Automount: "+disk_name
        original=p.evaluate("Array.from(cpu.disk)")
        def shell(s,status):
            old=p.evaluate("cpu.mem[187]");p.locator("#command").fill(s);p.locator("#send").click()
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            assert p.evaluate("cpu.mem[188]")==status
        def app(s):
            p.locator("#command").fill(s);p.locator("#send").click()
            p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
            p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        def key(k):
            old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press(k)
            p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        def close():
            p.locator("#screen").focus();p.keyboard.press("Escape")
            p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        def direct():
            p.locator("#testBasic").click()
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            return p.locator("#basicTestOutput").inner_text()
        shell("BASIC CMP.BAS",73)
        assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,15,5,0]
        app("OPEN CMP.BAS");snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==source
        expected="Same\nCase\nQuote\nOrder\nLoop\nBASIC OK 15"
        assert expected in direct()
        assert p.evaluate("nativeDocumentSnapshot()")==snap
        p.screenshot(path=str(html.parent/"editor-compare-test.png"),full_page=True)
        key("F1");assert p.evaluate("cpu.graphics")
        assert expected in direct() and p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("cpu.graphics")
        close()
        app("OPEN CMPERR.BAS");snap=p.evaluate("nativeDocumentSnapshot()")
        output=direct()
        assert "BASIC ERROR 2 LINE 3" in output and "Withheld" not in output
        assert p.evaluate("nativeDocumentSnapshot()")==snap
        close()
        assert p.evaluate("Array.from(cpu.disk)")==original
        assert p.evaluate("cpu.unmodeledWrites===0&&cpu.unmodeledReads===0") and not errors and not web,(errors,web)
        browser.close()
    print("PASS SDK0.15 actual Chromium: native IF/WHILE string relations, quote and ordering, direct TEXT/GUI tests, mixed-type atomic error, image/editor immutable")
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--disk-name",default="APPS15.IMG");x=a.parse_args();run(x.html,x.chromium,x.disk_name)
if __name__=="__main__":main()
