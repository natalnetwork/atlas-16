#!/usr/bin/env python3
"""Verify standalone preview by booting the real ROM, not HTML hotspots."""
from pathlib import Path
from argparse import ArgumentParser
import base64,io
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops

def main():
    a=ArgumentParser(description=__doc__)
    a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True)
    a.add_argument("--reference",type=Path,required=True);a.add_argument("--sdk",action="store_true")
    args=a.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(args.chromium.resolve()),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1)
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(args.html.resolve().as_uri())
        page.locator("#run").click()
        page.wait_for_function("cpu.textValid && cpu.mem[155]===1 && cpu.mem[13747]===0",timeout=30000)
        def command(text,status,strings=()):
            old=page.evaluate("cpu.mem[187]");pub=page.evaluate("cpu.textPublishes")
            page.locator("#command").fill(text);page.locator("#send").click()
            page.wait_for_function("([n,s])=>cpu.mem[187]===n+1 && cpu.mem[155]===1 && cpu.mem[188]===s",arg=[old,status],timeout=60000)
            if strings:
                page.wait_for_function("old=>cpu.textPublishes>old&&!cpu.textPending&&!cpu.mem[13619]",arg=pub,timeout=30000)
                rows=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
                assert all(any(text in r for r in rows) for text in strings),(text,rows)
        command("DESKTOP",47)
        assert page.evaluate("cpu.graphics && cpu.mem[14084]===1 && cpu.cursorLive[4]===0")
        page.wait_for_timeout(300)
        png=page.evaluate("document.getElementById('screen').toDataURL('image/png').split(',')[1]")
        raster=Image.open(io.BytesIO(base64.b64decode(png))).convert("RGB")
        reference=Image.open(args.reference).convert("RGB")
        assert raster.size==reference.size==(1280,720)
        assert ImageChops.difference(raster,reference).getbbox() is None
        page.locator("#fullscreen").click()
        page.wait_for_function("document.getElementById('pixelScale').textContent.includes('1×')")
        assert page.locator("#screen").bounding_box()["width"]==1280
        page.locator("#fullscreen").click()
        page.wait_for_function("!document.fullscreenElement && !document.querySelector('.fullscreen-fallback')")
        box=page.locator("#screen").bounding_box()
        def point(x,y):return box["x"]+x*box["width"]/854,box["y"]+y*box["height"]/480
        def move(x,y):
            page.mouse.move(*point(x,y));page.wait_for_timeout(80)
        def click(x,y):
            move(x,y);page.mouse.down();page.wait_for_timeout(80);page.mouse.up()
        move(60,100)
        page.wait_for_function("cpu.cursorLive[4]===1 && cpu.cursorLive[0]>=59 && cpu.cursorLive[0]<=60")
        click(60,100)
        page.wait_for_function("cpu.mem[14083]===1 && cpu.mem[14082]===8")
        assert "Disk" in page.locator("#pointerEvent").inner_text()
        # Drag from close onto another icon cancels rather than closes.
        move(600,95);page.mouse.down();page.wait_for_timeout(80);move(60,100);page.mouse.up()
        page.wait_for_timeout(150);assert page.evaluate("cpu.graphics && cpu.mem[14083]===1")
        click(600,95)
        page.wait_for_function("!cpu.graphics&&cpu.mem[14051]===0&&cpu.mem[155]===1&&cpu.cursorLive[4]===0")
        assert page.evaluate("cpu.mem[14083]===2&&cpu.mem[14082]===1&&cpu.mem[188]===40")
        # Enter desktop again and exercise keyboard close.
        command("DESKTOP",47)
        page.locator("#screen").focus();page.keyboard.down("Escape");page.wait_for_timeout(100);page.keyboard.up("Escape")
        page.wait_for_function("!cpu.graphics&&cpu.mem[14051]===0&&cpu.mem[155]===1")
        if args.sdk:
            command("MOUNT",6,["MOUNT OK"])
            command("RUN LOOPDEMO.ATX",19,["12345","RUN OK 0x002A"])
            assert page.evaluate("cpu.mem[9218]===42")
            command("RUN NUMDEMO.ATX",19,["-32768","32768","RUN OK 0x002A"])
            command("RUN JACK.ATX",19,["12345","RUN OK 0x002A"])
        assert not errors and not external,(errors,external)
        assert page.evaluate("cpu.unmodeledWrites===0 && cpu.unmodeledReads===0 && !cpu.textReject")
        browser.close()
    print("PASS actual combined ROM, pixel-exact 720p raster, full-screen, cursor and Disk selection, drag cancellation, real X/ESC close, optional SDK RUN; offline")
if __name__=="__main__":main()
