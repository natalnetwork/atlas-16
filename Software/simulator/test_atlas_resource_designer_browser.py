"""Actual offline designer UI + imported resource + generated native execution."""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'Tools'),str(ROOT/'Software/sdk')]
from atlas_basic_app import compile_app
from atlas_app import AppMachine,GUI,START,ACTION
from test_atx3_native_event import Native,assembled

def run(html,chromium,screenshot=None):
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        d=Path(td);b=pw.chromium.launch(executable_path=str(chromium),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1500,'height':1000},accept_downloads=True)
        errors=[];external=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.route('http**',lambda route:route.abort())
        p.goto(html.resolve().as_uri())
        assert p.locator('#canvas .node').count()==3
        p.locator('#generate').click()
        assert p.locator('#download').is_enabled()
        assert "APP GUI" in p.locator('#code').input_value()
        # Click existing object, use numeric property editing, then drag.
        p.locator('#canvas .node[data-id="3"]').click()
        p.locator('#prop-text').fill('Save "now"')
        p.locator('#prop-x').fill('70');p.locator('#apply').click()
        node=p.locator('#canvas .node[data-id="3"]');box=node.bounding_box()
        p.mouse.move(box['x']+8,box['y']+8);p.mouse.down();p.mouse.move(box['x']+38,box['y']+28,steps=4);p.mouse.up()
        x=int(p.locator('#prop-x').input_value());y=int(p.locator('#prop-y').input_value())
        assert x>70 and y>225,(x,y)
        # Select the actual text view and resize its corner without the property table.
        p.locator('#canvas [data-id="2"].node').click()
        assert p.locator('.resize-grip').count()==8
        def geom():
            return tuple(int(p.locator('#prop-'+k).input_value()) for k in ('x','y','w','h'))
        def grip(edge,dx,dy):
            loc=p.locator('.resize-grip[data-edge="'+edge+'"]');b=loc.bounding_box()
            cx,cy=b['x']+b['width']/2,b['y']+b['height']/2
            factor=p.locator('#canvas').bounding_box()['width']/854
            p.mouse.move(cx,cy);p.mouse.down();p.mouse.move(cx+dx*factor,cy+dy*factor,steps=6);p.mouse.up()
        orig=geom()
        grip('se',60,40)
        grown=geom()
        assert grown==(orig[0],orig[1],orig[2]+60,orig[3]+40),(orig,grown)
        grip('nw',20,10)
        reduced=geom()
        assert reduced==(orig[0]+20,orig[1]+10,orig[2]+40,orig[3]+30),(reduced,orig)
        p.locator('#undo').click()
        p.locator('#canvas [data-id="2"].node').click()
        assert geom()==grown
        # A clipped screen still uses logical coordinates rather than CSS pixels.
        p.set_viewport_size({'width':1000,'height':1000})
        p.locator('#canvas [data-id="2"].node').click()
        grip('e',24,0)
        final=geom()
        assert final[0]==grown[0] and final[1]==grown[1] and abs(final[2]-grown[2]-24)<=1 and final[3]==grown[3],(grown,final)
        p.set_viewport_size({'width':1500,'height':1000})
        p.locator('#generate').click()
        source=p.locator('#code').input_value();assert f'BUTTON {x},{y},110,34,3,"Save ""now"""' in source,source
        assert 'TEXTVIEW '+','.join(map(str,final))+',"Hier erscheint dein Text.",0' in source,source
        with p.expect_download() as dl:p.locator('#download').click()
        output=d/'FORM.BAS';dl.value.save_as(output);assert output.read_text()==source
        with p.expect_download() as dl:p.locator('#download-atx').click()
        image=d/'FORM.ATX';dl.value.save_as(image);assert image.read_bytes()==compile_app(source)
        app=AppMachine(image.read_bytes(),GUI);rom,l=assembled();n=Native(rom,l,image.read_bytes())
        n.event(START,GUI,0,1,app);assert app.frame.buttons[0].action==3 and app.frame.viewport==final
        app.action(3);n.event(ACTION,GUI,3,1,app);assert app._locals[0]==3
        if screenshot:p.screenshot(path=str(screenshot),full_page=True)
        with p.expect_download() as dl:p.locator('#save').click()
        ars=d/'FORM.ARS';dl.value.save_as(ars)
        saved=json.loads(ars.read_text());assert saved['nodes'][2]['text']=='Save "now"'
        p.locator('#target').fill('FORM.C');p.locator('#target').press('Tab')
        p.locator('#generate').click();assert not p.locator('#download').is_enabled()
        assert "ATX3 GUI backend not yet implemented" in p.locator('#code').input_value()
        p.locator('#file').set_input_files(str(ars));p.wait_for_function("document.querySelector('#target').value==='FORM.BAS'")
        p.locator('#generate').click();assert p.locator('#code').input_value()==source
        p.locator('#root-select').click();p.locator('[data-kind="checkbox"]').click()
        p.locator('#generate').click();assert not p.locator('#download').is_enabled() and "design-only" in p.locator('#code').input_value()
        p.locator('#undo').click();p.locator('#generate').click();assert p.locator('#code').input_value()==source
        # Select two actual controls using the canvas and tree. Align and
        # verify exported coordinates, and undo the whole batch in one step.
        p.locator('#canvas .node[data-id="1"]').click()
        p.locator('#tree [data-id="3"]').click(modifiers=['Control'])
        assert p.locator('.node.selected').count()==2
        assert p.locator('.resize-grip').count()==0
        p.locator('[data-arrange="right"]').click()
        p.locator('#generate').click()
        layout=p.locator('#code').input_value()
        right=max(32+270,x+110)
        assert f'LABEL {right-270},26,' in layout
        assert f'BUTTON {right-110},{y},110,34,3,' in layout
        p.locator('#undo').click();p.locator('#generate').click()
        assert p.locator('#code').input_value()==source
        # Tree order is a real sibling order and selection never changes it.
        p.locator('#tree [data-id="1"]').click()
        p.locator('[data-order="front"]').click()
        assert p.locator('#canvas .node').evaluate_all("(xs)=>xs.map(e=>Number(e.dataset.id))")==[2,3,1]
        p.locator('#undo').click();p.locator('#generate').click()
        assert p.locator('#code').input_value()==source
        p.on('dialog',lambda dialog:dialog.accept())
        for root,widget in [('window','button'),('dialog','textfield'),('messagebox','label'),('menu','menu-title')]:
            p.locator('#kind').select_option(root);p.locator('#new').click()
            assert p.locator('#rootbox').get_attribute('class')==root
            p.locator(f'[data-kind="{widget}"]').click()
            p.locator('#generate').click();assert not p.locator('#download').is_enabled()
            assert root in p.locator('#code').input_value()
            if root=='menu':
                assert p.locator('[data-kind="button"]').is_disabled()
                assert p.locator('[data-kind="menu-item"]').is_enabled()
                p.locator('[data-kind="menu-item"]').click()
                assert p.locator('#prop-parent').locator('option').count()==1
                assert p.locator('#prop-parent').input_value()=='1'
                assert p.locator('[data-kind="label"]').is_disabled()
            if widget=='textfield':
                current=geom();grip('se',16,8)
                after=geom();assert after[2]>current[2] and after[3]>current[3]
        # Invalid file must not replace the live design.
        invalid=d/'BAD.ARS';invalid.write_text('{"version":9}')
        before=p.locator('#canvas .node').count();p.locator('#file').set_input_files(str(invalid))
        p.wait_for_function("document.querySelector('#status').dataset.kind==='bad'")
        assert p.locator('#canvas .node').count()==before
        assert not errors and not external,(errors,external)
        b.close()
    print('PASS offline designer UI: drag/edit/resize, source+ATX download, actual native START/ACTION, save/reopen, language gating, 4 planned root types, invalid import, no network/errors')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('html',type=Path);a.add_argument('--chromium',type=Path,required=True);a.add_argument('--screenshot',type=Path);args=a.parse_args();run(args.html,args.chromium,args.screenshot)
