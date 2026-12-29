"""Actual offline Chromium: cooperative native BASIC INPUT in console/editor."""
import argparse,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image,build_image

def run(html,chromium,baseline_disk=None):
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as td:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=browser.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        if baseline_disk:
            # Load the same fixtures through the real file input into prior SDK.
            entries={e.name:e.data for e in parse_image(baseline_disk.read_bytes()).entries}
            for name in ("INPUT.BAS","INERR.BAS"):entries[name]=(ROOT/"Software/sdk"/name).read_bytes()
            path=Path(td)/"BASELINE.IMG";path.write_bytes(build_image(entries))
            p.locator("#disk").set_input_files(str(path))
            p.wait_for_function("document.getElementById('diskname').textContent.startsWith('BASELINE.IMG')")
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.mem[14461]&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        original=p.evaluate("Array.from(cpu.disk)")
        def screen():
            return p.evaluate("Array.from(cpu.textFront,v=>String.fromCharCode(v&255)).join('').match(/.{1,106}/g).join('\\n')")
        def start(s):
            old=p.evaluate("cpu.mem[187]");p.locator("#command").fill(s);p.locator("#send").click();return old
        def suspended(old,target):
            p.wait_for_function("old=>(cpu.mem[155]===19&&cpu.mem[5866]===6&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619])||cpu.mem[187]!==old",arg=old,timeout=60000)
            got=p.evaluate("Array.from(cpu.mem.slice(9990,9994))")
            assert p.evaluate("cpu.mem[155]===19&&cpu.mem[5847]===1&&cpu.mem[9664]===4"),("missing native suspension",got,screen())
            assert got==[12,0,0,0] and p.evaluate("cpu.mem[5848]")==target
            assert p.locator("#send").is_disabled() and p.locator("#command").is_disabled()
            assert "? "+chr(65+target)+": " in screen()
        def key(k):
            # Real keyboard down/up; hold until native HAL acknowledges it.
            p.locator("#screen").focus();old=p.evaluate("cpu.mem[24]")
            p.keyboard.down(k)
            p.wait_for_function("old=>cpu.mem[156]!==old",arg=old,timeout=15000)
            p.keyboard.up(k)
            p.wait_for_function("cpu.mem[23]===0&&!cpu.mem[146]&&!cpu.textPending",timeout=15000)
        def type_keys(s):
            for k in s:key(k)
        def waitdone(old,status,ret,count,line):
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[status,ret,count,line]
            assert p.evaluate("cpu.mem[9664]===0&&cpu.mem[5847]===0&&cpu.mem[3000]===1")
        old=start("BASIC INPUT.BAS");suspended(old,0)
        assert "Before" not in screen()
        type_keys("32768");key("Enter");suspended(old,0);assert p.evaluate("cpu.mem[4250]===0")
        type_keys("1234567");key("Enter");suspended(old,0);assert p.evaluate("cpu.mem[4250]===0")
        type_keys("21");key("Backspace");type_keys("0");key("Enter");suspended(old,1)
        assert p.evaluate("cpu.mem[4224]===20&&cpu.mem[4250]===1")
        type_keys("22");key("Enter");waitdone(old,1,42,3,0)
        assert "Before" in screen() and "BASIC OK 42" in screen()
        old=start("BASIC INPUT.BAS");suspended(old,0);key("Escape");waitdone(old,11,0,0,2)
        old=start("BASIC INERR.BAS");suspended(old,0);type_keys("1");key("Enter");waitdone(old,8,0,0,3)
        assert "Withheld" not in screen()
        def app(s):
            start(s)
            p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
            p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        def prompt():
            p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            return p.locator("#basicTestOutput").inner_text()
        def submit(s):
            p.locator("#basicInputValue").fill(s);p.locator("#basicInputSubmit").click()
        def done():
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            return p.locator("#basicTestOutput").inner_text()
        app("OPEN INPUT.BAS");snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==(ROOT/"Software/sdk/INPUT.BAS").read_text()
        p.locator("#testBasic").click();assert "? A: " in prompt()
        p.screenshot(path=str(html.parent/"editor-input-prompt.png"),full_page=True)
        submit("32768");assert "? A: 32768\n? A: " in prompt()
        submit("20");assert "? B: " in prompt()
        submit("22");out=done();assert "Before\n20\n22\nBASIC OK 42" in out
        assert p.evaluate("nativeDocumentSnapshot()")==snap
        p.screenshot(path=str(html.parent/"editor-input-test.png"),full_page=True)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        p.locator("#testBasic").click();assert "? A: " in prompt()
        submit("-32768");assert "? B: " in prompt();submit("32767")
        assert "Before\n-32768\n32767\nBASIC OK -1" in done()
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("cpu.graphics")
        p.locator("#testBasic").click();prompt();p.locator("#basicInputCancel").click()
        assert "BASIC ERROR 11 LINE 2" in done() and "Before" not in p.locator("#basicTestOutput").inner_text()
        assert p.evaluate("nativeDocumentSnapshot()")==snap
        p.locator("#testBasic").click();prompt();p.locator("#cancelBasicTest").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Abgebrochen')",timeout=60000)
        assert not p.locator("#basicInputRow").is_visible() and p.evaluate("nativeDocumentSnapshot()")==snap
        assert p.evaluate("Array.from(cpu.disk)")==original
        assert p.evaluate("cpu.unmodeledWrites===0&&cpu.unmodeledReads===0") and not errors and not web,(errors,web)
        browser.close()
    print("PASS SDK0.16 actual Chromium: native INPUT, strict retry/backspace, cancellation, transactional PRINT, TEXT/GUI editor prompts and immutable source/disk")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--baseline-disk",type=Path);x=a.parse_args();run(x.html,x.chromium,x.baseline_disk)
