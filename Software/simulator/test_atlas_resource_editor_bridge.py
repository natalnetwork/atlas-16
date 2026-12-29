"""PC preview button beside native AtlasEdit, automatic target extension, actual copy/open."""
import argparse,subprocess,sys,tempfile,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk')]
from atlasfs import parse_image
from atlas_basic_app import compile_app
def run(archive,sdk,chromium):
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        d=Path(td)
        with zipfile.ZipFile(archive) as z:
            assert not z.testzip()
            html=d/'Atlas16-Desktop-Runtime-Designer.html';html.write_bytes(z.read(html.name))
            original=z.read('APPS32.IMG')
        with zipfile.ZipFile(sdk) as z:assert original==z.read('Atlas-Native-App-SDK-0.32/APPS32.IMG')
        b=pw.chromium.launch(executable_path=str(chromium),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1500,'height':1000},accept_downloads=True)
        errors=[];web=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None);p.route('http**',lambda route:route.abort())
        p.goto(html.as_uri());p.locator('#run').click()
        ready="cpu.mem[189]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]"
        p.wait_for_function(ready,timeout=60000)
        def command(s):p.locator('#command').fill(s);p.locator('#send').click()
        assert p.locator('#resourceDesigner').is_disabled()
        command('NEW FORM.BAS')
        p.wait_for_function("!document.getElementById('resourceDesigner').disabled",timeout=60000)
        before=p.evaluate("nativeDocumentSnapshot()")
        p.locator('#resourceDesigner').click();f=p.frame_locator('#resourceFrame')
        f.locator('#target').wait_for()
        assert f.locator('#target').input_value()=="NEWFORM.BAS"
        # Mouse resize in the embedded editor companion must reach native code.
        f.locator('#canvas .node[data-id="2"]').click()
        handle=f.locator('.resize-grip[data-edge="se"]');box=handle.bounding_box()
        scale=f.locator('#canvas').bounding_box()['width']/854
        cx,cy=box['x']+box['width']/2,box['y']+box['height']/2
        p.mouse.move(cx,cy);p.mouse.down();p.mouse.move(cx+48*scale,cy+32*scale,steps=6);p.mouse.up()
        w=int(f.locator('#prop-w').input_value());h=int(f.locator('#prop-h').input_value())
        assert abs(w-378)<=1 and abs(h-172)<=1,(w,h)
        f.locator('#tree [data-id="1"]').click(modifiers=['Shift'])
        assert f.locator('.node.selected').count()==2
        f.locator('[data-arrange="right"]').click()
        f.locator('#generate').click()
        assert f.locator('#editor-copy').is_enabled()
        source=f.locator('#code').input_value()
        assert f'TEXTVIEW 32,65,{w},{h},' in source
        assert f'LABEL {32+w-270},26,' in source
        with p.expect_download(timeout=60000) as dl:f.locator('#editor-copy').click()
        copy=d/'atlas-designer-kopie.img';dl.value.save_as(copy)
        entries={x.name:x.data for x in parse_image(copy.read_bytes()).entries}
        prev={x.name:x.data for x in parse_image(original).entries}
        assert entries==prev|{'NEWFORM.BAS':source.encode(),'NEWFORM.ATX':compile_app(source)}
        f.locator('#status').wait_for()
        assert p.evaluate("nativeDocumentSnapshot()")==before
        assert bytes(p.evaluate("Array.from(cpu.disk)"))==original
        p.locator('#resourceClose').click()
        p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(ready,timeout=60000)
        # Native C editor session selects target from extension, blocks GUI code.
        command('NEW OTHER.C');p.wait_for_function("!document.getElementById('resourceDesigner').disabled",timeout=60000)
        p.locator('#resourceDesigner').click();f=p.frame_locator('#resourceFrame')
        f.locator('#target').wait_for();assert f.locator('#target').input_value()=="NEWFORM.C"
        f.locator('#generate').click();assert f.locator('#editor-copy').is_disabled() and "Atlas C" in f.locator('#code').input_value()
        p.locator('#resourceClose').click()
        # Explicitly mount the new disk, open generated source in real guest editor.
        p.locator('#disk').set_input_files(str(copy))
        p.wait_for_function("document.getElementById('diskname').textContent.startsWith('atlas-designer-kopie.img')",timeout=60000)
        p.locator('#run').click();p.wait_for_function(ready,timeout=60000)
        command('OPEN NEWFORM.BAS')
        p.wait_for_function("!document.getElementById('testAppGui').disabled",timeout=60000)
        actual=p.evaluate('nativeDocumentSnapshot().text')
        assert actual==source or actual==source.rstrip('\n'),(repr(actual),repr(source))
        p.locator('#testAppGui').click()
        p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2805]===2",timeout=60000)
        assert not errors and not web,(errors,web)
        b.close()
    print("PASS AtlasEdit bridge: inferred BAS/C profile, no old source/disk mutation, new image exact BAS/ATX, real OPEN and native GUI preview, no network/JS errors")
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('archive',type=Path);a.add_argument('sdk',type=Path);a.add_argument('--chromium',type=Path,required=True);x=a.parse_args();run(x.archive,x.sdk,x.chromium)
