#!/usr/bin/env python3
"""Actual offline HTML browser controls and guest ROM monitor, no host shell."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chromium",type=Path,required=True)
    cli.add_argument("--screenshot",type=Path)
    args=cli.parse_args()
    html=ROOT/"Software/simulator/Atlas-16-OS-Runtime-0.6-Monitor.html"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(args.chromium.resolve()),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1)
        errors=[];external=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.on("request",lambda request:external.append(request.url) if request.url.startswith(("http:","https:")) else None)
        page.goto(html.as_uri())
        page.locator("#run").click()
        page.wait_for_function("cpu.textValid && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
        def command(text,n,outcome,visible,count):
            old=page.evaluate("cpu.textPublishes")
            page.locator("#command").fill(text)
            page.locator("#send").click()
            page.wait_for_function(
                "([n,old])=>+document.getElementById('commands').textContent===n && document.getElementById('shell').textContent==='Bereit' && cpu.textPublishes>old && !cpu.textPending && !cpu.mem[13619]",
                arg=[n,old],timeout=30000)
            assert page.locator("#result").inner_text()==str(outcome)
            assert page.evaluate("cpu.mem[14140]")==count
            front=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
            assert any(visible in row for row in front),(text,front)
        command("ASM D=M+1;JGT",1,52,"0xFDD1",0)
        command("DISASM FDD1",2,53,"D=M+1;JGT",0)
        command("PUT @42",3,56,"0x002A",1)
        command("PUT D=A",4,56,"0xEC10",2)
        command("LIST 1",5,57,"D=A",2)
        command("LEN",6,59,"WORDS 2",2)
        assert page.evaluate("Array.from(cpu.mem.slice(14200,14202))")==[42,0xec10]
        page.locator("#fullscreen").click()
        page.wait_for_function("document.getElementById('pixelScale').textContent.includes('2×')",timeout=10000)
        assert page.evaluate("!!document.fullscreenElement")
        if args.screenshot:page.locator("#screen").screenshot(path=str(args.screenshot.resolve()))
        command("CLR",7,58,"MONITOR CLEARED",0)
        command("LIST 0",8,61,"MONITOR RANGE",0)
        command("MOUNT",9,6,"MOUNT OK",0)
        command("RUN API.ATX",10,19,"RUN OK 0x002A",0)
        assert page.evaluate("cpu.mem[9218]")==42
        assert page.evaluate("!!document.fullscreenElement")
        assert not errors and not external,(errors,external)
        assert page.evaluate("cpu.unmodeledWrites===0 && !cpu.textReject")
        browser.close()
        print("PASS actual browser monitor: 10 guest commands, word buffer, read-only FS/ATX2 regression, fullscreen, no external requests")
if __name__=="__main__":main()
