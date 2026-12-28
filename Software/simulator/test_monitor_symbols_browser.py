#!/usr/bin/env python3
"""Offline named-label runtime, exercising only native guest commands."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--chromium",type=Path,required=True);cli.add_argument("--screenshot",type=Path);args=cli.parse_args()
    html=ROOT/"Software/simulator/Atlas-16-OS-Runtime-0.7-Symbols.html"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(args.chromium.resolve()),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1,accept_downloads=True)
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(html.as_uri());page.locator("#run").click()
        page.wait_for_function("cpu.textValid && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
        def cmd(text,n,status,msg,program,labels):
            old=page.evaluate("cpu.textPublishes")
            page.locator("#command").fill(text);page.locator("#send").click()
            page.wait_for_function("([n,old])=>+document.getElementById('commands').textContent===n && document.getElementById('shell').textContent==='Bereit' && cpu.textPublishes>old && !cpu.textPending && !cpu.mem[13619]",arg=[n,old],timeout=30000)
            assert page.locator("#result").inner_text()==str(status)
            assert page.locator("#monwords").inner_text()==str(program)
            assert page.locator("#monsymbols").inner_text()==str(labels)
            rows=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
            assert any(msg in x for x in rows),(text,rows)
        assert page.locator("#exportHack").is_disabled()
        cmd("PUT @EXIT",1,62,"FORWARD LABEL",1,1)
        assert page.locator("#exportHack").is_disabled()
        cmd("LIST 0",2,65,"UNRESOLVED LABEL",1,1)
        cmd("PUT 0;JMP",3,56,"0xEA87",2,1)
        cmd("LABEL EXIT",4,63,"LABEL DEFINED",2,1)
        cmd("LIST 0",5,57,"@2",2,1)
        assert page.evaluate("Array.from(cpu.mem.slice(14200,14202))")==[2,0xea87]
        assert page.evaluate("cpu.mem[14624]")==0
        assert page.locator("#exportHack").is_enabled()
        with page.expect_download() as info:
            page.locator("#exportHack").click()
        download=info.value
        assert download.suggested_filename=="atlas16-monitor.hack"
        assert download.path().read_bytes()==b"0000000000000010\n1110101010000111\n"
        assert page.evaluate("Array.from(cpu.mem.slice(14200,14202))")==[2,0xea87]
        cmd("ASM @SCREEN",6,52,"0x4000",2,1)
        cmd("LABEL EXIT",7,66,"DUPLICATE LABEL",2,1)
        page.locator("#fullscreen").click()
        page.wait_for_function("document.getElementById('pixelScale').textContent.includes('2×')",timeout=10000)
        assert page.evaluate("!!document.fullscreenElement")
        if args.screenshot:page.locator("#screen").screenshot(path=str(args.screenshot.resolve()))
        cmd("CLR",8,58,"MONITOR CLEARED",0,0)
        assert page.locator("#exportHack").is_disabled()
        cmd("LIST 0",9,61,"MONITOR RANGE",0,0)
        cmd("MOUNT",10,6,"MOUNT OK",0,0)
        cmd("RUN API.ATX",11,19,"RUN OK 0x002A",0,0)
        assert page.evaluate("cpu.mem[9218]")==42
        assert not errors and not external,(errors,external)
        assert page.evaluate("cpu.unmodeledWrites===0 && !cpu.textReject")
        browser.close()
        print("PASS actual browser named-label monitor: 11 commands, deferred fixup, reserved symbols, duplicate rejection, exact .hack download, 2× fullscreen and ATX regression")
if __name__=="__main__":main()
