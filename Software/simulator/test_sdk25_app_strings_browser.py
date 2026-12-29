"""Actual offline Atlas BASIC string APP: source -> native guest frames."""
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
    source=(ROOT/'Software/sdk/TEXTIN.BAS').read_text();compiled=compile_app(source)
    fonts=import_font(font,size=14,codepoints=range(32,127))
    with sync_playwright() as pw,tempfile.TemporaryDirectory() as work:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080},accept_downloads=True)
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        before=p.evaluate("Array.from(cpu.disk)")
        vol={e.name:e.data for e in parse_image(bytes(before)).entries}
        assert vol["TEXTIN.BAS"]==source.encode() and vol["TEXTIN.ATX"]==compiled
        p.locator("#command").fill("OPEN TEXTIN.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        snap=p.evaluate("nativeDocumentSnapshot()");assert snap["text"]==source and p.locator("#testBasic").is_disabled()
        with p.expect_download(timeout=60000) as ev:p.locator("#exportApp").click()
        dest=Path(work)/"field.atx";ev.value.save_as(dest);assert dest.read_bytes()==compiled
        p.locator("#appImageName").fill("FIELD.ATX")
        with p.expect_download(timeout=60000) as ev:p.locator("#exportAppImage").click()
        dest=Path(work)/"field.img";ev.value.save_as(dest)
        files={e.name:e.data for e in parse_image(dest.read_bytes()).entries}
        assert files.pop("FIELD.ATX")==compiled and files==vol
        print("APP string editor and export verified",flush=True)
        app=AppMachine(compiled,TEXT)
        p.locator("#testAppText").click()
        p.wait_for_function("appPreviewJob?.controller?.guest.mem[155]===14&&appPreviewJob.controller.guest.mem[2805]===1&&!appPreviewJob.busy",timeout=60000)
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
        cells();keyboard("!");app.key(33);cells()
        keyboard("Backspace");app.key(8);cells()
        keyboard("1");app.key(49);cells();assert app.frame.labels[1].text=="Atlas1"
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"app-strings-text.png"))
        keyboard("F1");app.switch(GUI);pixels()
        keyboard("2");app.key(50);pixels();assert app.frame.view.text=="Atlas12" and app.frame.view.caret==7
        p.locator("#appPreviewCanvas").screenshot(path=str(html.parent/"app-strings-gui.png"))
        p.locator("#appPreviewCanvas").scroll_into_view_if_needed();box=p.locator("#appPreviewCanvas").bounding_box()
        x=box["x"]+40*box["width"]/854;y=box["y"]+155*box["height"]/480
        old=p.evaluate("appPreviewJob.controller.guest.mem[2806]")
        p.mouse.move(x,y);p.wait_for_timeout(150);p.mouse.down();p.wait_for_timeout(150);p.mouse.up()
        p.wait_for_function("old=>appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2806]!==old",arg=old,timeout=60000)
        app.action(1);pixels();assert app.frame.view.text==""
        keyboard("F1");app.switch(TEXT);cells();assert app.frame.labels[-1].text=="0"
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot()")==snap and p.evaluate("Array.from(cpu.disk)")==before
        assert p.evaluate("cpu.mem[155]===14") and not errors and not web
        # Enter a fresh app entirely in the actual native editor; no host
        # source injection. Autoindent may add whitespace; parse the exact snapshot.
        p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        p.locator("#command").fill("NEW FIELD.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        def editor_key(k):
            old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press(k)
            p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        typed="APP TEXT\nDIM S$(4)\nON START\nS$=CHR$(65)\nENDON\nDRAW TEXT\nLABEL 0,0,S$\nENDDRAW"
        for c in typed:editor_key("Enter" if c=="\n" else "Space" if c==" " else c)
        newsnap=p.evaluate("nativeDocumentSnapshot()")
        assert [x.strip() for x in newsnap["text"].splitlines()]==typed.splitlines(),newsnap
        app=AppMachine(compile_app(newsnap["text"]),TEXT)
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        p.locator("#testAppText").click();cells();assert app.frame.labels[0].text=="A"
        p.locator("#closeAppPreview").click();p.wait_for_function("!appPreviewJob",timeout=60000)
        assert p.evaluate("nativeDocumentSnapshot()")==newsnap and p.evaluate("Array.from(cpu.disk)")==before
        # Invalid DIM from actual editor: diagnostic line and no guest boot.
        p.locator("#screen").focus();p.keyboard.press("Escape")
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        p.locator("#command").fill("NEW BADFIELD.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        for c in "APP TEXT\nDIM S$(0)\nDRAW TEXT\nENDDRAW":editor_key("Enter" if c=="\n" else "Space" if c==" " else c)
        badsnap=p.evaluate("nativeDocumentSnapshot()")
        p.wait_for_function("!document.getElementById('testAppText').disabled",timeout=60000)
        p.locator("#testAppText").click()
        assert "line 2: string capacity 1..1024 required" in p.locator("#appPreviewStatus").inner_text()
        assert p.evaluate("!appPreviewJob && cpu.mem[155]===14") and p.evaluate("nativeDocumentSnapshot()")==badsnap
        assert p.evaluate("Array.from(cpu.disk)")==before
        assert not errors and not web
        b.close()
    print("PASS actual SDK25 native APP string TEXT/GUI: export, key/Backspace, F1, button, raw frames, fresh typed APP, line diagnostic, original editor and disk unchanged")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--font",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium,x.font)
