#!/usr/bin/env python3
"""Offline actual linked Hack+ App Runtime: real ROM, filesystem, inputs, frames."""
from pathlib import Path
import argparse,sys,hashlib,base64
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools"))
from atlas_app import AppMachine,GUI,TEXT
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
from test_atx3_text_render import expected
from test_atx3_gui_render import raster
from atlas_graphics_font import import_font

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("html",type=Path);p.add_argument("--chromium",required=True,type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--screenshots",type=Path);p.add_argument("--native-basic",action="store_true");a=p.parse_args()
    f=import_font(a.font,size=14,codepoints=range(32,127))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1)
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(a.html.resolve().as_uri())
        page.locator("#run").click()
        page.wait_for_function("cpu.textValid && cpu.mem[155]===1 && cpu.mem[13747]===0",timeout=60000)
        def send(s):
            page.locator("#command").fill(s);page.locator("#send").click()
        def command(s,status):
            old=page.evaluate("cpu.mem[187]");send(s)
            page.wait_for_function("([old,status])=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.mem[188]===status&&!cpu.textPending&&!cpu.mem[13619]",arg=[old,status],timeout=60000)
        def ready(mode,old_events=None):
            page.wait_for_function("mode=>cpu.mem[155]===14&&cpu.mem[2805]===mode&&!cpu.textPending&&(cpu.graphics===(mode===2))",arg=mode,timeout=60000)
            if old_events is not None:assert page.evaluate("cpu.mem[2806]")!=old_events
        def cells(app):
            ready(TEXT);assert page.evaluate("Array.from(cpu.textFront)")==expected(app.frame)
        def pixels(app):
            ready(GUI)
            want=raster(app.frame,f)
            actual=page.evaluate("Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))")
            assert actual==[(want[i]<<8)|want[i+1] for i in range(0,len(want),2)]
        def capture(name):
            if a.screenshots is None:return
            a.screenshots.mkdir(parents=True,exist_ok=True)
            page.wait_for_timeout(200)
            raw=page.evaluate("document.getElementById('screen').toDataURL('image/png').split(',')[1]")
            (a.screenshots/(name+".png")).write_bytes(base64.b64decode(raw))
        def keyboard(k):
            old=page.evaluate("cpu.mem[2806]");page.locator("#screen").focus();page.keyboard.press(k)
            page.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending",arg=old,timeout=60000)
        def click(x,y):
            box=page.locator("#screen").bounding_box()
            xx=box["x"]+x*box["width"]/854;yy=box["y"]+y*box["height"]/480
            page.mouse.move(xx,yy);page.wait_for_timeout(120)
            old=page.evaluate("cpu.mem[2806]");page.mouse.down();page.wait_for_timeout(120);page.mouse.up()
            page.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14",arg=old,timeout=60000)
        def exit_app():
            old=page.evaluate("cpu.mem[187]");page.locator("#screen").focus();page.keyboard.press("Escape")
            page.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            txt=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
            assert any("APP CLOSED" in r for r in txt)
        command("MOUNT",6)
        if a.native_basic:
            row=page.evaluate("cpu.mem[13605]")
            command("BASIC COUNT.BAS",73)
            assert page.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,42,5,0]
            text=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
            assert [r.rstrip() for r in text[row+1:row+8]]==["0","1","2","30","4","BASIC OK 42","ATLAS>"],text[row:row+8]
            capture("Native-BASIC-source")
            row=page.evaluate("cpu.mem[13605]")
            command("BASIC BAD.BAS",74)
            assert page.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[4,0,0,2]
            text=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
            assert [r.rstrip() for r in text[row+1:row+3]]==["BASIC ERROR 4 LINE 2","ATLAS>"]
        command("FONT ATLAS.FNT",70)
        app=AppMachine(compile_app(COUNTER),GUI);send("RUNGUI COUNTER.ATX");pixels(app);capture("Native-BASIC-GUI")
        click(40,45);app.action(1);pixels(app)
        click(120,45);app.action(2);pixels(app)
        keyboard("F1");app.switch(TEXT);cells(app);capture("Native-BASIC-TEXT")
        keyboard("+");app.key(43);cells(app)
        keyboard("F1");app.switch(GUI);pixels(app)
        exit_app()
        app=AppMachine(editor_image(),TEXT);send("RUN EDIT.ATX");cells(app)
        for k,n in (("A",65),("Enter",10),("B",66),("ArrowLeft",256),("Delete",260)):
            keyboard(k);app.key(n);cells(app)
        keyboard("F1");app.switch(GUI);pixels(app);capture("Native-AtlasEdit-GUI")
        click(50,40);app.action(1);pixels(app)
        exit_app()
        command("RUN LOOPDEMO.ATX",19);assert page.evaluate("cpu.mem[9218]===42")
        assert not errors and not external,(errors,external)
        assert page.evaluate("cpu.unmodeledWrites===0 && cpu.unmodeledReads===0&&!cpu.textReject&&!appInput.length")
        print("PASS offline native full ROM: file MOUNT/FONT, actual GUI RGB332 and TEXT exact frames, pointer actions, F1, arrow/delete, ESC restores shell, legacy RUN; no unmodeled I/O or network",flush=True)
        browser.close()
if __name__=="__main__":main()
