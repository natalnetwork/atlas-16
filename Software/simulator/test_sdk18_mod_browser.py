"""Actual offline native MOD behavior and configured highlighting."""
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
        def shell(s,want):
            old=p.evaluate("cpu.mem[187]");p.locator("#command").fill(s);p.locator("#send").click()
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==want
        shell("BASIC MOD.BAS",[1,42,5,0]);shell("BASIC MODERR.BAS",[8,0,0,2])
        p.locator("#command").fill("OPEN MOD.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==(ROOT/"Software/sdk/MOD.BAS").read_text()
        cells=p.evaluate("Array.from(cpu.textFront)")
        for row,line in enumerate(snap["text"].splitlines()):
            if "MOD" not in line:continue
            i=line.index("MOD");base=(row+2)*106
            colors=[(cells[base+i+k]>>8)&15 for k in range(3)]
            assert bytes(cells[base+i+k]&255 for k in range(3))==b"MOD" and len(set(colors))==1 and colors[0]!=(cells[base+i-1]>>8)&15
        def direct():
            p.locator("#testBasic").click()
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            assert "1\n-1\n1\n4\n6\nBASIC OK 42" in p.locator("#basicTestOutput").inner_text()
            assert p.evaluate("nativeDocumentSnapshot()")==snap
        direct();p.screenshot(path=str(html.parent/"editor-mod-test.png"),full_page=True)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        direct();assert p.evaluate("cpu.graphics")
        assert p.evaluate("Array.from(cpu.disk)")==original and not errors and not web
        b.close()
    print("PASS native MOD shell/direct TEXT and GUI, configured syntax, divide-zero atomic and no disk mutation")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
