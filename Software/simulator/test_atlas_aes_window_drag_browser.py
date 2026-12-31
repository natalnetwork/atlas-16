"""Actual offline Chromium: pointer drag, outline, properties and native commit."""
import argparse,hashlib,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'Tools'),str(ROOT/'Software/tools')]
from atlas_graphics_font import import_font
from test_atlas_aes_window_chrome import pixels,W,H
from test_atlas_aes_window_drag_chrome import outline_pixels
def main(html,font,chrome,report=None,screenshot=None,ghost=None):
    f=import_font(font,size=14,codepoints=range(32,127));rows=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage']);p=b.new_page(viewport={'width':1400,'height':1160})
        errors=[];web=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.wait_for_function('window.windowFixture&&windowFixture.state().graphics',timeout=30000)
        screen=p.locator('#screen')
        def check(name,rect=None,preview=None,flags=None,mins=None,rev=None):
            state=p.evaluate('windowFixture.state()');row=state['row'];cap=state['capture']
            if rect is not None:assert row[6:10]==list(rect),(name,row,rect)
            if flags is not None:assert row[3]==flags,(name,row)
            if mins is not None:assert row[14:16]==list(mins),(name,row)
            if rev is not None:assert state['revision']==rev,(name,state)
            if preview is None:assert cap==[0]*16,(name,cap)
            else:assert cap[0]==1 and cap[11:15]==list(preview),(name,cap,preview)
            got=p.evaluate('windowFixture.words()')
            want=outline_pixels(row,f,cap) if cap[0] else pixels(row,f) if row else bytes([45])*(W*H)
            actual=bytes(x for q in got for x in (q>>8,q&255));assert actual==want,(name,hashlib.sha256(actual).hexdigest(),hashlib.sha256(want).hexdigest())
            assert state['graphics'] and state['modeWrites'] and all(v==1 for v in state['modeWrites']) and state['unmodeledReads']==0 and state['unmodeledWrites']==0,(name,state)
            if 'dataStore' in state:
                d=state['dataStore'];words=d['words'];assert d['ready']==1 and d['active'] in (0,1) and d['selector']==0
                assert len(words)==67 and words[66]==sum(words[:66])&65535 and words[65]==state['handle']
                if row:assert any(words[i:i+16]==row for i in range(0,64,16)),(name,d,row)
            rows.append(dict(name=name,state=state,pixel_sha256=hashlib.sha256(actual).hexdigest()))
            return state
        def at(x,y):
            box=screen.bounding_box();return box['x']+(x+.2)*box['width']/W,box['y']+(y+.2)*box['height']/H
        def press(x,y):p.mouse.move(*at(x,y));p.mouse.down()
        def move(x,y):p.mouse.move(*at(x,y))
        def up():p.mouse.up()
        def click(x,y):p.mouse.click(*at(x,y))
        def setnums(ids,values,button):
            for i,v in zip(ids,values):p.locator('#'+i).fill(str(v))
            p.locator('#'+button).click()
        rect=(160,90,520,340);s=check('normal',rect,flags=15,mins=(180,120))
        if screenshot:screen.screenshot(path=str(screenshot))
        press(240,103);check('move capture',rect,rect,rev=2)
        move(300,125);r2=(220,112,520,340);check('move preview',rect,r2,rev=2)
        if ghost:screen.screenshot(path=str(ghost))
        up();check('move committed',r2,rev=3)
        press(739,451);check('bottom right capture',r2,r2,rev=3)
        move(500,300);r3=(220,112,281,189);check('bottom right preview',r2,r3,rev=3)
        up();check('bottom right committed',r3,rev=4)
        press(220,200);move(500,200);r4=(321,112,180,189);clamped=check('left minimum preview',r3,r4,rev=4)
        move(510,201);same=check('clamped unchanged preview',r3,r4,rev=4);assert same['modeWrites']==clamped['modeWrites'],('unnecessary frame swap',clamped,same)
        up();check('left minimum committed',r4,rev=5)
        press(330,112);move(330,300);r5=(321,181,180,120);check('top minimum preview',r4,r5,rev=5)
        up();check('top minimum committed',r5,rev=6)
        setnums(('minw','minh'),(200,100),'setmin');check('invalid minimum rejected',r5,mins=(180,120),rev=6)
        setnums(('minw','minh'),(160,100),'setmin');check('programmable minimum',r5,mins=(160,100),rev=7)
        r6=(321,181,240,150);setnums(('x','y','w','h'),r6,'setrect');check('programmatic geometry',r6,rev=8)
        p.locator('#resizable').uncheck();check('resize disabled',r6,flags=7,rev=9)
        setnums(('x','y','w','h'),(321,181,250,150),'setrect');check('programmatic resize denied',r6,rev=9)
        press(560,245);move(620,245);up();check('disabled edge ignored',r6,rev=9)
        press(350,192);move(380,210);r7=(351,199,240,150);check('movable without resizable preview',r6,r7,rev=9);up();check('move still permitted',r7,rev=10)
        p.locator('#movable').uncheck();check('move disabled',r7,flags=3,rev=11)
        press(380,210);move(400,220);up();check('disabled title drag ignored',r7,rev=11)
        setnums(('x','y','w','h'),(355,202,240,150),'setrect');check('programmatic move denied',r7,rev=11)
        p.locator('#movable').check();p.locator('#resizable').check();check('properties restored',r7,flags=15,rev=13)
        press(380,210);move(420,230);check('cancel preview',r7,(391,219,240,150),rev=13)
        p.keyboard.press('Escape');check('Esc cancel',r7,rev=13);up();check('release after cancel ignored',r7,rev=13)
        # Close down, max up: the native read-only PROBE action differs.
        press(580,210);move(555,210);up();check('mismatched click ignored',r7,rev=13)
        click(555,210);check('maximized',(0,26,854,428),rev=14)
        press(120,35);move(200,90);up();check('maximized drag ignored',(0,26,854,428),rev=14)
        click(815,35);check('restored',r7,rev=15)
        # Even with both controls shown, exterior top-right corner is a
        # resize grip. Its cursor comes from the read-only native hit query.
        move(590,199);assert screen.evaluate('(e)=>getComputedStyle(e).cursor')=='nesw-resize'
        press(590,199);check('top-right corner capture beside close',r7,r7,rev=15)
        move(620,179);topright=(351,179,270,170);check('top-right corner preview',r7,topright,rev=15)
        up();check('top-right corner committed',topright,rev=16)
        click(610,190);end=check('closed');assert not end['handle']
        p.locator('#new').click();last=check('new window',rect,flags=15,mins=(180,120),rev=2);assert last['handle']>s['handle']
        # Actual browser test of remaining four edges/corners. Programmatic
        # reset before each leaves revision monotonic and proves exact rect.
        revisions=2
        for name,start,end,expected,cursor in (
            ('right',(679,210),(750,210),(160,90,591,340),'ew-resize'),
            ('bottom',(350,429),(350,360),(160,90,520,271),'ns-resize'),
            ('top-left',(160,90),(190,120),(190,120,490,310),'nwse-resize'),
            ('bottom-left',(160,429),(100,450),(100,90,580,361),'nesw-resize')):
            move(*start);assert screen.evaluate('(e)=>getComputedStyle(e).cursor')==cursor
            press(*start);check(name+' capture',rect,rect,rev=revisions)
            move(*end);check(name+' preview',rect,expected,rev=revisions);up();revisions+=1
            check(name+' committed',expected,rev=revisions)
            setnums(('x','y','w','h'),rect,'setrect');revisions+=1;check(name+' reset',rect,rev=revisions)
        assert not errors and not web,(errors,web);b.close()
    if report:report.write_text(json.dumps(rows,indent=2)+'\n')
    print(f'PASS {len(rows)} exact offline browser Window drag/resize/property/native presentation states')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--chromium',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--screenshot',type=Path);p.add_argument('--ghost',type=Path);a=p.parse_args();main(a.html,a.font,a.chromium,a.report,a.screenshot,a.ghost)
