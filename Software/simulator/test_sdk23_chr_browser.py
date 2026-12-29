"""Actual native printable CHR$ and common numeric expression partition."""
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
        done(command("BASIC CHR.BAS"),[1,65,3,0])
        done(command("BASIC CHRERR.BAS"),[10,0,0,2])
        command("OPEN CHR.BAS")
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()")
        assert snap["text"]==(ROOT/"Software/sdk/CHR.BAS").read_text()
        cells=p.evaluate("Array.from(cpu.textFront)")
        for row,line in enumerate(snap["text"].splitlines()):
            if "CHR$" not in line:continue
            i=line.index("CHR$");base=(row+2)*106
            colors=[(cells[base+i+k]>>8)&15 for k in range(3)]
            assert bytes(cells[base+i+k]&255 for k in range(3))==b"CHR" and len(set(colors))==1 and colors[0]!=(cells[base+i+3]>>8)&15
        def direct():
            p.locator("#testBasic").click()
            p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
            assert '"A"\n3\nB\nBASIC OK 65' in p.locator("#basicTestOutput").inner_text()
            assert p.evaluate("nativeDocumentSnapshot()")==snap
        direct();p.screenshot(path=str(html.parent/"editor-chr-test.png"),full_page=True)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        direct();assert p.evaluate("cpu.graphics")
        p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        command("OPEN CHRERR.BAS")
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        p.locator("#testBasic").click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert "BASIC ERROR 10 LINE 2" in p.locator("#basicTestOutput").inner_text() and "Withheld" not in p.locator("#basicTestOutput").inner_text()
        assert p.evaluate("Array.from(cpu.disk)")==original and not errors and not web
        b.close()
    print("PASS native CHR$ shell/direct TEXT and GUI, quote pairs, syntax, control rejection and immutable originals")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
