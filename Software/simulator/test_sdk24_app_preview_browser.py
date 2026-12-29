"""Actual offline browser-host APP compile and isolated native ATX3 preview."""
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
    source=(ROOT/"Software/sdk/COUNTER.BAS").read_text();compiled=compile_app(source)
    fonts=import_font(font,size=14,codepoints=range(32,127))
    with sync_playwright() as pw,tempfile.TemporaryDirectory() as work:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080},accept_downloads=True)
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        assert p.locator("#testAppText").count()==1,"missing direct APP preview"
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        print("boot ready",flush=True)
        before=p.evaluate("Array.from(cpu.disk)")
        p.locator("#command").fill("OPEN COUNTER.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()");assert snap["text"]==source
        print("editor APP ready",flush=True)
        assert p.locator("#testBasic").is_disabled()
        def dl(id,name):
            with p.expect_download(timeout=60000) as ev:p.locator(id).click()
            d=ev.value;dest=Path(work)/name;d.save_as(dest);return dest
        assert dl("#exportApp","user.atx").read_bytes()==compiled
        p.locator("#appImageName").fill("MYAPP.ATX");img=dl("#exportAppImage","user.img")
        d={e.name:e.data for e in parse_image(img.read_bytes()).entries}
        original={e.name:e.data for e in parse_image(bytes(before)).entries}
        assert d.pop("MYAPP.ATX")==compiled and d==original
        p.locator("#appImageName").fill("COUNTER.ATX")
        p.locator("#exportAppImage").click()
        assert "Datei bereits vorhanden" in p.locator("#appPreviewStatus").inner_text()
        print("export verified",flush=True)
        app=AppMachine(compiled,TEXT)
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&appPreviewJob.controller.guest.mem[2805]===1&&!appPreviewJob.busy",timeout=60000)
        print("preview TEXT ready",flush=True)
        def cells():
            p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2805]===1",timeout=60000)
            got=p.evaluate("Array.from(appPreviewJob.controller.guest.textFront)")
            assert got==expected(app.frame)
        def pixels():
            p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2805]===2",timeout=60000)
            got=p.evaluate("Array.from({length:204960},(_,i)=>appPreviewJob.controller.guest.word(appPreviewJob.controller.guest.frontBase+i))")
            want=raster(app.frame,fonts);assert got==[(want[i]<<8)|want[i+1] for i in range(0,len(want),2)]
        def keyboard(k):
            old=p.evaluate("appPreviewJob.controller.guest.mem[2806]")
            p.locator("#appPreviewCanvas").focus();p.keyboard.press(k)
            p.wait_for_function("old=>appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2806]!==old",arg=old,timeout=60000)
        cells();keyboard("+");app.key(43);cells();print("text interaction",flush=True)
        keyboard("F1");app.switch(GUI);pixels();print("GUI switch",flush=True)
        p.locator("#appPreviewCanvas").scroll_into_view_if_needed();box=p.locator("#appPreviewCanvas").bounding_box()
        x=box["x"]+40*box["width"]/854;y=box["y"]+45*box["height"]/480
        old=p.evaluate("appPreviewJob.controller.guest.mem[2806]")
        p.mouse.move(x,y);p.wait_for_timeout(150);p.mouse.down();p.wait_for_timeout(150);p.mouse.up()
        p.wait_for_timeout(150)
        p.wait_for_function("old=>appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2806]!==old",arg=old,timeout=60000)
        app.action(1);pixels();print("GUI action",flush=True)
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"app-preview-gui.png"))
        keyboard("F1");app.switch(TEXT);cells()
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"app-preview-text.png"))
        p.locator("#closeAppPreview").click()
        p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("Array.from(cpu.disk)")==before
        assert p.evaluate("cpu.mem[155]===14")
        # Preview can be opened from graphical main editor, and an
        # aborted boot must never overwrite that editor or a new job.
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.graphics&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        p.wait_for_function("!document.getElementById('testAppGui').disabled",timeout=60000)
        p.locator("#testAppGui").click();p.locator("#closeAppPreview").click()
        p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("cpu.graphics&&cpu.mem[155]===14") and p.evaluate("nativeDocumentSnapshot()")==snap
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("F1")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&!cpu.graphics&&cpu.mem[155]===14&&!cpu.textPending",arg=old,timeout=60000)

        def close_editor():
            p.locator("#screen").focus();p.keyboard.press("Escape")
            p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        def open_source(name):
            p.locator("#command").fill("OPEN "+name);p.locator("#send").click()
            p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        close_editor();open_source("ARITH.BAS")
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        assert p.locator("#testAppGui").is_disabled()
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy",timeout=60000)
        app=AppMachine(compile_app((ROOT/"Software/sdk/ARITH.BAS").read_text()),TEXT);cells()
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        close_editor();open_source("GUIHELLO.BAS")
        p.wait_for_function("!document.getElementById('testAppGui').disabled",timeout=60000)
        assert p.locator("#testAppText").is_disabled()
        p.locator("#testAppGui").click()
        p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy",timeout=60000)
        app=AppMachine(compile_app((ROOT/"Software/sdk/GUIHELLO.BAS").read_text()),GUI);pixels()
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        close_editor();open_source("APPBAD.BAS")
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        p.locator("#testAppText").click()
        assert "missing DRAW GUI" in p.locator("#appPreviewStatus").inner_text()
        assert p.evaluate("!appPreviewJob && cpu.mem[155]===14") and p.evaluate("Array.from(cpu.disk)")==before
        assert not errors and not web
        b.close()
    print("PASS browser direct APP editor compile/export equality, actual guest TEXT/GUI and key/mouse/F1, immutable primary editor/disk")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--font",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium,x.font)
