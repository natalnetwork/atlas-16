"""Actual offline Chromium: real native Window ROM hit/state/render/present."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'Tools'),str(ROOT/'Software/tools')]
from atlas_graphics_font import import_font
from test_atlas_aes_window_chrome import pixels,W,H
def main(html,font,chrome,report,screenshot):
    f=import_font(font,size=14,codepoints=range(32,127));rows=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage']);p=b.new_page(viewport={'width':1400,'height':1000})
        errors=[];web=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.wait_for_function('window.windowFixture&&windowFixture.state().graphics',timeout=30000)
        screen=p.locator('#screen')
        def check(name,rect=None,flags=None):
            state=p.evaluate('windowFixture.state()');row=state['row']
            if rect is not None:assert row[6:10]==list(rect),(name,row)
            if flags is not None:assert row[3]==flags
            got=p.evaluate('windowFixture.words()')
            want=pixels(row,f) if row else bytes([45])*(W*H)
            actual=bytes(x for q in got for x in (q>>8,q&255));assert actual==want,(name,hashlib.sha256(actual).hexdigest(),hashlib.sha256(want).hexdigest())
            assert state['graphics'] and state['unmodeledReads']==0 and state['unmodeledWrites']==0,(name,state)
            rows.append(dict(name=name,state=state,pixel_sha256=hashlib.sha256(actual).hexdigest()))
            return state
        def click(x,y):
            box=screen.bounding_box();p.mouse.click(box['x']+x*box['width']/W,box['y']+y*box['height']/H)
        normal=(160,90,520,340);maxrect=(0,26,854,428)
        first=check('normal',normal,3)
        if screenshot:screen.screenshot(path=str(screenshot))
        click(641,100);m=check('maximized',maxrect,3);assert m['revision']==first['revision']+1
        click(817,38);r=check('restored',normal,3);assert r['revision']==m['revision']+1
        p.locator('#maximizable').uncheck();d=check('max disabled',normal,1);click(641,100);ignored=check('disabled hit ignored',normal,1);assert ignored['revision']==d['revision']
        p.locator('#closable').uncheck();d=check('both disabled',normal,0);click(669,100);s=check('disabled close ignored',normal,0);assert s['handle']==d['handle']
        p.locator('#closable').check();check('close enabled',normal,1);click(669,100);s=check('closed');assert not s['handle']
        p.locator('#new').click();last=check('new window',normal,3);assert last['handle']>first['handle']
        assert not errors and not web,(errors,web);b.close()
    if report:report.write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS 10 actual offline browser Window actions; exact pixels, guest handles/properties and native presentation')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--chromium',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--screenshot',type=Path);a=p.parse_args();main(a.html,a.font,a.chromium,a.report,a.screenshot)
