#!/usr/bin/env python3
"""Test actual extracted SDK image with ROM already shipped in offline runtime."""
import argparse,tempfile,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
def main():
    cli=argparse.ArgumentParser();cli.add_argument("package",type=Path);cli.add_argument("--chromium",type=Path,required=True);cli.add_argument("--screenshot",type=Path);args=cli.parse_args()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with zipfile.ZipFile(args.package) as z:
            for item in ("Atlas-SDK-0.2/Atlas-16-OS-Runtime-0.8-Exchange.html","Atlas-SDK-0.2/SDK02.IMG"):
                dest=root/Path(item).name;dest.write_bytes(z.read(item))
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=str(args.chromium.resolve()),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1)
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto((root/"Atlas-16-OS-Runtime-0.8-Exchange.html").as_uri())
            page.locator("#disk").set_input_files(str(root/"SDK02.IMG"))
            page.wait_for_function("document.getElementById('diskname').textContent.startsWith('SDK02.IMG')")
            page.locator("#run").click()
            page.wait_for_function("cpu.textValid && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
            def command(text,count,status,strings):
                old=page.evaluate("cpu.textPublishes")
                page.locator("#command").fill(text);page.locator("#send").click()
                page.wait_for_function("([n,old])=>+document.getElementById('commands').textContent===n && document.getElementById('shell').textContent==='Bereit' && cpu.textPublishes>old && !cpu.textPending && !cpu.mem[13619]",arg=[count,old],timeout=45000)
                assert page.locator("#result").inner_text()==str(status)
                rows=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
                for item in strings:assert any(item in row for row in rows),(text,item,rows)
            command("MOUNT",1,6,["MOUNT OK"])
            command("RUN LOOPDEMO.ATX",2,19,["12345","RUN OK 0x002A"])
            assert page.evaluate("cpu.mem[9218]")==42
            command("RUN NUMDEMO.ATX",3,19,["-32768","32768","RUN OK 0x002A"])
            assert page.evaluate("cpu.mem[9218]")==42
            command("RUN JACK.ATX",4,19,["12345","RUN OK 0x002A"])
            command("RUN HELLO.ATX",5,19,["HELLO ATLAS16","RUN OK 0x002A"])
            assert page.evaluate("cpu.mem[9218]")==42
            page.locator("#fullscreen").click()
            page.wait_for_function("document.getElementById('pixelScale').textContent.includes('2×')",timeout=10000)
            if args.screenshot:page.locator("#screen").screenshot(path=str(args.screenshot.resolve()))
            assert not errors and not external,(errors,external)
            assert page.evaluate("cpu.unmodeledWrites===0 && !cpu.textReject")
            browser.close()
    print("PASS actual extracted SDK image, browser MOUNT and four native RUN programs, exact text/result, full-screen/no network")
if __name__=="__main__":main()
