"""Actual offline native APP line editor: bounded substring and caret editing."""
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
    source=(ROOT/'Software/sdk/LINEEDIT.BAS').read_text();compiled=compile_app(source)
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
        assert vol["LINEEDIT.BAS"]==source.encode() and vol["LINEEDIT.ATX"]==compiled
        p.locator("#command").fill("OPEN LINEEDIT.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()");assert snap["text"]==source
        with p.expect_download(timeout=60000) as ev:p.locator("#exportApp").click()
        dest=Path(work)/"lineedit.atx";ev.value.save_as(dest);assert dest.read_bytes()==compiled
        app=AppMachine(compiled,TEXT)
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&!appPreviewJob.busy",timeout=60000)
        def verify(text,caret):
            assert app.frame.view.text==text and app.frame.view.caret==caret
            p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy",timeout=60000)
            if app.frame.mode==TEXT:
                raw=p.evaluate("Array.from(appPreviewJob.controller.guest.textFront)")
                assert raw==expected(app.frame)
            else:
                raw=p.evaluate("Array.from({length:204960},(_,i)=>appPreviewJob.controller.guest.word(appPreviewJob.controller.guest.frontBase+i))")
                want=raster(app.frame,fonts);assert raw==[(want[i]<<8)|want[i+1] for i in range(0,len(want),2)]
        def keyboard(key,code,text,caret):
            old=p.evaluate("appPreviewJob.controller.guest.mem[2806]")
            p.locator("#appPreviewCanvas").focus();p.keyboard.press(key)
            p.wait_for_function("old=>appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2806]!==old",arg=old,timeout=60000)
            if key=="F1":app.switch(code)
            else:app.key(code)
            verify(text,caret)
        verify("Atlas16",7)
        keyboard("ArrowLeft",256,"Atlas16",6)
        keyboard("ArrowLeft",256,"Atlas16",5)
        keyboard("X",88,"AtlasX16",6)
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"lineedit-text.png"))
        keyboard("Backspace",8,"Atlas16",5)
        keyboard("F1",GUI,"Atlas16",5)
        keyboard("ArrowRight",257,"Atlas16",6)
        keyboard("!",33,"Atlas1!6",7)
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"lineedit-gui.png"))
        keyboard("F1",TEXT,"Atlas1!6",7)
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("Array.from(cpu.disk)")==before
        # Compose a fresh source through actual guest keyboard and
        # editor; no host injection into the document buffer.
        p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        p.locator("#command").fill("NEW CUT.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        typed='APP TEXT\nDIM A$(8)\nDIM B$(8)\nON START\nA$="Atlas16"\nB$=RIGHT$(A$,2)\nA$=MID$(A$,2,3)\nENDON\nDRAW TEXT\nLABEL 0,0,A$\nLABEL 0,1,B$\nENDDRAW'
        for c in typed:
            old=p.evaluate("cpu.mem[2806]")
            p.locator("#screen").focus();p.keyboard.press("Enter" if c=="\n" else "Space" if c==" " else c)
            p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        fresh=p.evaluate("nativeDocumentSnapshot()")
        assert [x.strip() for x in fresh["text"].splitlines()]==typed.splitlines()
        fresh_app=AppMachine(compile_app(fresh["text"]),TEXT)
        assert [v.text for v in fresh_app.frame.labels]==["tla","16"]
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&!appPreviewJob.busy",timeout=60000)
        assert p.evaluate("Array.from(appPreviewJob.controller.guest.textFront)")==expected(fresh_app.frame)
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot()")==fresh and p.evaluate("Array.from(cpu.disk)")==before
        assert not errors and not web
        b.close()
    print("PASS actual native SDK27 LINEEDIT file, ATX export, caret arrows, middle insertion/Backspace, F1, fresh typed RIGHT/MID APP, TEXT/RGB332 oracle, immutable primary editor/disk")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--font",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium,x.font)
