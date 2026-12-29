"""Actual native INPUT string and immutable snapshots, not host BASIC."""
import argparse,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image,build_image
SOURCE='INPUT "Name";A$\nB$=A$\nPRINT A$\nINPUT A$\nPRINT B$\nPRINT A$\nPRINT LEN(A$)\nPRINT ASC(B$)\nC$=MID$(B$,7,4)\nPRINT C$\nIF A$="World" THEN\nPRINT "OK"\nENDIF\nEXIT LEN(A$)\n'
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
            files["STRIN.BAS"]=SOURCE.encode("ascii")
            path=Path(temp)/"BASELINE.IMG";path.write_bytes(build_image(files))
            p.locator("#disk").set_input_files(str(path));p.wait_for_function("document.getElementById('diskname').textContent.startsWith('BASELINE.IMG')")
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        original=p.evaluate("Array.from(cpu.disk)")
        old=p.evaluate("cpu.mem[187]");p.locator("#command").fill("BASIC STRIN.BAS");p.locator("#send").click()
        def screen():return p.evaluate("Array.from(cpu.textFront,v=>String.fromCharCode(v&255)).join('').match(/.{1,106}/g).join('\\n')")
        def prompt(label,line):
            p.wait_for_function("([old,t])=>(cpu.mem[155]===19&&cpu.mem[5866]===6&&cpu.mem[4619]===t&&!cpu.mem[13619])||cpu.mem[187]!==old",arg=[old,line],timeout=60000)
            got=p.evaluate("Array.from(cpu.mem.slice(9990,9994))")
            assert p.evaluate("cpu.mem[155]===19&&cpu.mem[5847]===1"),("missing native string prompt",got)
            assert label in screen(),screen()
            assert "Text am Bildschirm eingeben" in p.locator("#shell").inner_text()
        prompt("Name ? A$: ",1)
        p.locator("#screen").focus();p.keyboard.type("x"*33);p.keyboard.press("Enter")
        p.wait_for_function('Array.from(cpu.textFront,v=>String.fromCharCode(v&255)).join("").split("Name ? A$: ").length>=3',timeout=60000)
        prompt("Name ? A$: ",1)
        p.keyboard.type('Atlas "16"');p.keyboard.press("Enter");prompt("? A$: ",4)
        p.keyboard.type("World");p.keyboard.press("Enter")
        p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.mem[13619]",arg=old,timeout=60000)
        assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,5,7,0]
        for v in ['Atlas "16"','World','5','65','"16"','OK','BASIC OK 5']:assert v in screen()
        p.locator("#command").fill("OPEN STRIN.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==SOURCE
        def direct():
            p.locator("#testBasic").click();p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            assert "Name ? A$: " in p.locator("#basicTestOutput").inner_text() and "wartet auf Text" in p.locator("#basicTestStatus").inner_text()
            p.locator("#basicInputValue").fill('Atlas "16"');p.locator("#basicInputValue").press("Enter")
            p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            p.locator("#basicInputValue").fill("World");p.locator("#basicInputValue").press("Enter")
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            assert 'Atlas "16"\nAtlas "16"\nWorld\n5\n65\n"16"\nOK\nBASIC OK 5' in p.locator("#basicTestOutput").inner_text()
            assert p.evaluate("nativeDocumentSnapshot()")==snap
        direct()
        p.screenshot(path=str(html.parent/"editor-string-input-test.png"),full_page=True)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        direct();assert p.evaluate("cpu.graphics")
        p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        old=p.evaluate("cpu.mem[187]");p.locator("#command").fill("BASIC SIEMPTY.BAS");p.locator("#send").click()
        prompt("? A$: ",1);p.locator("#screen").focus();p.keyboard.press("Enter")
        p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.mem[13619]",arg=old,timeout=60000)
        assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,7,2,0]
        p.locator("#command").fill("OPEN SICAP.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()")
        p.locator("#testBasic").click()
        for i,k in enumerate("ABCD"):
            p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
            assert f"? {k}$: " in p.locator("#basicTestOutput").inner_text()
            p.locator("#basicInputValue").fill('"'*32);p.locator("#basicInputValue").press("Enter")
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "BASIC ERROR 6 LINE 5" in p.locator("#basicTestOutput").inner_text()
        assert "Withheld" not in p.locator("#basicTestOutput").inner_text() and p.evaluate("nativeDocumentSnapshot()")==snap
        p.locator("#testBasic").click();p.wait_for_function("!document.getElementById('basicInputValue').disabled",timeout=60000)
        p.locator("#basicInputValue").press("Escape")
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "BASIC ERROR 11 LINE 2" in p.locator("#basicTestOutput").inner_text()

        assert p.evaluate("Array.from(cpu.disk)")==original and not errors and not web
        b.close()
    print("PASS actual native string INPUT, quoted text/alias/slices/compare/PRINT snapshot, TEXT GUI and disk immutable")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--baseline-disk",type=Path);x=a.parse_args();run(x.html,x.chromium,x.baseline_disk)
