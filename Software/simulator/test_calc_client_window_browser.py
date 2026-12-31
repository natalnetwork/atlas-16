"""Actual offline Chromium, native desktop Calc client and X with F2/F1."""
import argparse,hashlib,json,struct
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chrome,expected,screenshot=None,report=None):
    rows=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&cpu.mem[14104]===0&&keyPhase===0'
        desk=idle+'&&cpu.graphics&&cpu.mem[14084]===1&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        app='cpu.mem[155]===14&&cpu.graphics&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay&&cpu.mem[3832]===0&&cpu.mem[3706]===0&&keyPhase===0'
        modal='cpu.mem[3832]===1&&cpu.mem[3706]===2&&cpu.instructionPage===5&&cpu.mem[3836]===1&&keyPhase===0&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        def wait(expr):
            try:p.wait_for_function(expr,timeout=25000)
            except Exception:
                print('guest on timeout',p.evaluate('({pc:cpu.pc,page:cpu.instructionPage,keyPhase,keyboard:cpu.keyboard,mem:Object.fromEntries([23,24,25,156,155,2805,2806,9926,3526,3562,3598,3601,3832,9905,9909,3254,3521,3527,3528,3529,3545,3341,3342,3277,27,33,43,13744,13747,3706,3707,3836,3837,3724,3610,14462,14109].map(a=>[a,cpu.mem[a]]))})'),flush=True);raise
        def pixels():
            v=p.evaluate('Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))')
            return hashlib.sha256(struct.pack('<%dH'%len(v),*v)).hexdigest()
        def cmd(t):p.locator('#command').fill(t);p.locator('#send').click()
        screen=p.locator('#screen')
        def xy(x,y):
            screen.scroll_into_view_if_needed();box=screen.bounding_box()
            return box['x']+x*box['width']/854,box['y']+y*box['height']/480
        def click(x,y,rx=None,ry=None):
            p.mouse.move(*xy(x,y));p.wait_for_timeout(120);p.mouse.down();p.wait_for_timeout(140)
            if rx is not None:p.mouse.move(*xy(rx,ry));p.wait_for_timeout(140)
            p.mouse.up()
        def key(k):screen.focus();p.keyboard.down(k);p.wait_for_timeout(120);p.keyboard.up(k)
        def record(name,pixel):
            got=pixels();assert got==pixel,(name,got,pixel);rows.append({'name':name,'sha256':got})
        wait(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1');before=p.evaluate('Array.from(cpu.disk)')
        cmd('DESKTOP');wait(desk);record('desktop',expected['desktop'])
        p.evaluate('''()=>{const wr=cpu.write.bind(cpu),step=cpu.step.bind(cpu);window.calcTrace={modes:[],seenText:false};cpu.write=(a,v)=>{if((a&32767)===0x6084)calcTrace.modes.push(v&65535);return wr(a,v);};cpu.step=()=>{step();if(!cpu.graphics)calcTrace.seenText=true;};}''')
        click(530,303);wait(app);record('Calc',expected['window'])
        if screenshot:
            p.mouse.move(*xy(750,420));p.wait_for_timeout(200)
            screen.screenshot(path=str(screenshot))
        click(32,44);p.wait_for_timeout(250);assert p.evaluate(app);record('old coordinates ignored',expected['window'])
        def action(x,y):
            prev=p.evaluate('cpu.mem[2806]');click(x,y);p.wait_for_function('prev=>cpu.mem[2806]!==prev&&'+app,arg=prev,timeout=60000)
        action(236,148);record('plus',expected['plus'])
        action(324,148);record('minus',expected['window'])
        click(625,92,600,92);p.wait_for_timeout(250);assert p.evaluate(app);record('drag off X',expected['window'])
        key('F2');wait(modal);assert pixels()!=expected['window'];rows.append({'name':'real F2 modal','sha256':pixels()})
        key('Enter');wait(app);record('F2 restore',expected['window'])
        action(236,148);record('plus after F2',expected['plus'])
        action(324,148);record('minus after F2',expected['window'])
        assert not p.evaluate('calcTrace.seenText')
        key('F1');wait('cpu.mem[155]===14&&!cpu.graphics&&cpu.mem[2805]===1&&keyPhase===0')
        key('F1');wait(app);record('F1 restore',expected['window'])
        p.evaluate('()=>{calcTrace.modes=[];calcTrace.seenText=false;}')
        click(625,92);wait(desk);record('native app X returns desktop',expected['desktop'])
        assert p.evaluate('calcTrace')=={'modes':[1],'seenText':False}
        assert p.evaluate('cpu.mem[3610]')==0 and p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web);assert p.evaluate('document.getElementById("error").textContent')==''
        b.close()
    if report:report.write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS actual offline Chromium Calc window and native +/-/X, F2 and F1 restore',len(rows),'exact frames')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('oracle',type=Path);p.add_argument('--chromium',type=Path,required=True);p.add_argument('--screenshot',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    run(a.html,a.chromium,json.loads(a.oracle.read_text()),a.screenshot,a.report)
