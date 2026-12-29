"""Actual native BASIC custom prompt; future opt-in test."""
import argparse,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image,build_image
SOURCE='INPUT "First value";A\nINPUT "He said ""yes""";B\nPRINT A\nPRINT B\nEXIT A+B\n'
def run(html,chromium,baseline_disk=None):
    with sync_playwright() as pw,tempfile.TemporaryDirectory() as temp:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        if baseline_disk:
            files={e.name:e.data for e in parse_image(baseline_disk.read_bytes()).entries}
            files["PROMPT.BAS"]=SOURCE.encode("ascii")
            path=Path(temp)/"BASELINE.IMG";path.write_bytes(build_image(files))
            p.locator("#disk").set_input_files(str(path));p.wait_for_function("document.getElementById('diskname').textContent.startsWith('BASELINE.IMG')")
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        original=p.evaluate("Array.from(cpu.disk)")
        old=p.evaluate("cpu.mem[187]");p.locator("#command").fill("BASIC PROMPT.BAS");p.locator("#send").click()
        def screen():return p.evaluate("Array.from(cpu.textFront,v=>String.fromCharCode(v&255)).join('').match(/.{1,106}/g).join('\\n')")
        def prompt(target,label):
            p.wait_for_function("([old,t])=>(cpu.mem[155]===19&&cpu.mem[5866]===6&&cpu.mem[5848]===t&&!cpu.mem[13619])||cpu.mem[187]!==old",arg=[old,target],timeout=60000)
            got=p.evaluate("Array.from(cpu.mem.slice(9990,9994))")
            assert p.evaluate("cpu.mem[155]===19&&cpu.mem[5847]===1"),("missing native literal prompt",got)
            assert label in screen(),screen()
        prompt(0,"First value ? A: ")
        p.locator("#screen").focus();p.keyboard.type("32768");p.keyboard.press("Enter")
        p.wait_for_function('Array.from(cpu.textFront,v=>String.fromCharCode(v&255)).join("").split("First value ? A: ").length>=3',timeout=60000)
        prompt(0,"First value ? A: ")
        p.keyboard.type("20");p.keyboard.press("Enter");prompt(1,'He said "yes" ? B: ')
        p.keyboard.type("22");p.keyboard.press("Enter")
        p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.mem[13619]",arg=old,timeout=60000)
        assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,42,2,0]
        p.locator("#command").fill("OPEN PROMPT.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==SOURCE
        def direct():
            p.locator("#testBasic").click()
            p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            assert "First value ? A: " in p.locator("#basicTestOutput").inner_text()
            p.locator("#basicInputValue").fill("20");p.locator("#basicInputValue").press("Enter")
            p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            assert 'He said "yes" ? B: ' in p.locator("#basicTestOutput").inner_text()
            p.locator("#basicInputValue").fill("22");p.locator("#basicInputValue").press("Enter")
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            assert "20\n22\nBASIC OK 42" in p.locator("#basicTestOutput").inner_text()
            assert p.evaluate("nativeDocumentSnapshot()")==snap
        direct()
        p.screenshot(path=str(html.parent/"editor-prompt-test.png"),full_page=True)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        direct();assert p.evaluate("cpu.graphics")
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        old=p.evaluate("cpu.mem[187]");p.locator("#command").fill("BASIC PRMERR.BAS");p.locator("#send").click()
        p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.mem[13619]",arg=old,timeout=60000)
        assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[2,0,0,2] and "Withheld" not in screen()
        assert p.evaluate("Array.from(cpu.disk)")==original
        assert p.evaluate("cpu.unmodeledWrites===0&&cpu.unmodeledReads===0") and not errors and not web,(errors,web)
        b.close()
    print("PASS native literal INPUT prompt, decoded quote, retry, result42")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--baseline-disk",type=Path);x=a.parse_args();run(x.html,x.chromium,x.baseline_disk)
