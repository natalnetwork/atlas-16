"""Actual offline native APP number input and signed conversion."""
import argparse,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools"),str(ROOT/"Software/sdk"),str(ROOT/"Software/tools")]
from atlas_basic_app import compile_app
from atlas_app import AppMachine,GUI,TEXT
from atlasfs import parse_image
from test_atx3_text_render import expected
from test_atx3_gui_render import raster
from atlas_graphics_font import import_font

def run(html,chromium,font):
    source=(ROOT/'Software/sdk/NUMFIELD.BAS').read_text();compiled=compile_app(source)
    fonts=import_font(font,size=14,codepoints=range(32,127))
    with sync_playwright() as pw,tempfile.TemporaryDirectory() as work:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080},accept_downloads=True)
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri());p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        before=p.evaluate("Array.from(cpu.disk)")
        vol={e.name:e.data for e in parse_image(bytes(before)).entries}
        assert vol["NUMFIELD.BAS"]==source.encode() and vol["NUMFIELD.ATX"]==compiled
        p.locator("#command").fill("OPEN NUMFIELD.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()");assert snap["text"]==source
        with p.expect_download(timeout=60000) as ev:p.locator("#exportApp").click()
        dest=Path(work)/"numfield.atx";ev.value.save_as(dest);assert dest.read_bytes()==compiled
        app=AppMachine(compiled,TEXT)
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&!appPreviewJob.busy",timeout=60000)
        def verify(text,result):
            assert app.frame.view.text==text and app.frame.view.caret==len(text) and app.frame.labels[-1].text==result
            p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy",timeout=60000)
            if app.frame.mode==TEXT:
                raw=p.evaluate("Array.from(appPreviewJob.controller.guest.textFront)");assert raw==expected(app.frame)
            else:
                raw=p.evaluate("Array.from({length:204960},(_,i)=>appPreviewJob.controller.guest.word(appPreviewJob.controller.guest.frontBase+i))")
                want=raster(app.frame,fonts);assert raw==[(want[i]<<8)|want[i+1] for i in range(0,len(want),2)]
        def keyboard(key,code,text,result):
            old=p.evaluate("appPreviewJob.controller.guest.mem[2806]")
            p.locator("#appPreviewCanvas").focus();p.keyboard.press(key)
            p.wait_for_function("old=>appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2806]!==old",arg=old,timeout=60000)
            if key=="F1":app.switch(code)
            else:app.key(code)
            verify(text,result)
        verify("21","")
        keyboard("Enter",10,"21","42")
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"numfield-text.png"))
        keyboard("F1",GUI,"21","42")
        keyboard("Backspace",8,"2","42")
        keyboard("5",53,"25","42")
        p.locator("#appPreviewCanvas").scroll_into_view_if_needed();box=p.locator("#appPreviewCanvas").bounding_box()
        x=box["x"]+50*box["width"]/854;y=box["y"]+125*box["height"]/480
        old=p.evaluate("appPreviewJob.controller.guest.mem[2806]")
        p.mouse.move(x,y);p.wait_for_timeout(150);p.mouse.down();p.wait_for_timeout(150);p.mouse.up()
        p.wait_for_function("old=>appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2806]!==old",arg=old,timeout=60000)
        app.action(1);verify("25","50")
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"numfield-gui.png"))
        keyboard("F1",TEXT,"25","50")
        keyboard("Backspace",8,"2","50");keyboard("Backspace",8,"","50")
        keyboard("-",45,"-","50");keyboard("1",49,"-1","50")
        keyboard("Enter",10,"-1","-2")
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("Array.from(cpu.disk)")==before
        # Invalid empty numeric input must still be a native error,
        # not arithmetic on an invented zero or normal closure.
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&!appPreviewJob.busy",timeout=60000)
        app=AppMachine(compiled,TEXT)
        keyboard("Backspace",8,"2","");keyboard("Backspace",8,"","")
        p.evaluate("window.faultGuest=appPreviewJob.controller.guest")
        p.locator("#appPreviewCanvas").focus();p.keyboard.press("Enter")
        p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("[faultGuest.mem[188],faultGuest.mem[2804]]")==[68,6]
        assert "APP_MEMORY" in p.locator("#appPreviewStatus").inner_text()
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("Array.from(cpu.disk)")==before
        assert not errors and not web
        b.close()
    print("PASS actual SDK28 NUMFIELD: source/ATX, native TEXT/GUI signed decimal conversion, Enter, button, Backspace, raw pixel oracle, native invalid VAL fault, immutable primary editor/disk")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--font",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium,x.font)
