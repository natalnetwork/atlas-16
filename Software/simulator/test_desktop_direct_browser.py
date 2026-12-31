"""Actual offline browser canvas, all desktop regions, MODE trace and pixels."""
import argparse,hashlib,struct,json
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chrome,oracle,screenshot,report=None):
    expected=json.loads(oracle.read_text());rows=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&cpu.mem[14104]===0&&keyPhase===0'
        desk=idle+'&&cpu.graphics&&cpu.mem[14084]===1&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        app='cpu.mem[155]===14&&cpu.graphics&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay&&keyPhase===0'
        modal='cpu.mem[14104]===2&&cpu.graphics&&cpu.mem[14108]===1&&keyPhase===0&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        def pixels():
            v=p.evaluate('Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))');return hashlib.sha256(struct.pack('<%dH'%len(v),*v)).hexdigest()
        def cmd(t):p.locator('#command').fill(t);p.locator('#send').click()
        screen=p.locator('#screen')
        def click(x,y):
            screen.scroll_into_view_if_needed();box=screen.bounding_box();x=box['x']+x*box['width']/854;y=box['y']+y*box['height']/480
            p.mouse.move(x,y);p.wait_for_timeout(100);p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        def key(k):screen.focus();p.keyboard.down(k);p.wait_for_timeout(100);p.keyboard.up(k)
        p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000);before=p.evaluate('Array.from(cpu.disk)');cmd('DESKTOP');p.wait_for_function(desk,timeout=60000)
        old=pixels();assert old==expected['desktop']
        if screenshot:screen.screenshot(path=str(screenshot))
        # Observe but never alter native MMIO or state. The original methods
        # are called with their original receiver and arguments.
        p.evaluate('''()=>{const wr=cpu.write.bind(cpu),step=cpu.step.bind(cpu);window.desktopTrace={modes:[],seenText:false};cpu.write=(a,v)=>{if((a&32767)===0x6084)desktopTrace.modes.push(v&65535);return wr(a,v);};cpu.step=()=>{step();if(!cpu.graphics)desktopTrace.seenText=true;};}''')
        def clear():p.evaluate('()=>{desktopTrace.modes=[];desktopTrace.seenText=false;}')
        def trace():return p.evaluate('desktopTrace')
        for name,x,y,id in [('Editor button',300,303,1),('Writer button',410,303,2),('Calc button',530,303,0),('Calc menu',210,12,0),('Editor icon',59,260,1)]:
            clear();click(x,y);p.wait_for_function(app,timeout=60000);assert p.evaluate('cpu.mem[9905]')==id;launch=trace();assert launch=={'modes':[1],'seenText':False},(name,launch)
            key('Escape');p.wait_for_function(desk,timeout=60000);assert pixels()==old;end=trace();assert end=={'modes':[1,1],'seenText':False},(name,end);rows.append({'name':name,'launch':launch,'return':end})
        for name,x,y,id in [('Terminal menu',280,12,4),('Terminal icon',59,168,4),('Files menu',150,12,5),('Files icon',59,85,5)]:
            clear();click(x,y);p.wait_for_function(modal,timeout=60000);assert p.evaluate('[cpu.mem[14105],cpu.mem[14106]]')==[id,3];assert pixels()==expected[f'{id}:3'];click(427,276);p.wait_for_function(desk,timeout=60000);assert pixels()==old;end=trace();assert end=={'modes':[1,1],'seenText':False},(name,end);rows.append({'name':name,'return':end})
        clear();key('Escape');p.wait_for_timeout(250);assert p.evaluate(desk) and pixels()==old and trace()=={'modes':[],'seenText':False};rows.append({'name':'Desktop Escape','return':trace()})
        clear();click(607,97);p.wait_for_timeout(250);assert p.evaluate(desk) and pixels()==old and trace()=={'modes':[],'seenText':False};rows.append({'name':'Removed X location','return':trace()})
        # F1 is the deliberate app frontend change, not entry to COMMAND.
        clear();click(300,303);p.wait_for_function(app,timeout=60000);key('F1');p.wait_for_function('cpu.mem[155]===14&&!cpu.graphics&&cpu.mem[2805]===1&&keyPhase===0',timeout=60000)
        key('F1');p.wait_for_function(app,timeout=60000);key('Escape');p.wait_for_function(desk,timeout=60000);assert pixels()==old;end=trace();assert end['modes']==[1,0,1,1],end;rows.append({'name':'Explicit F1 round trip in Editor','return':end})
        clear();click(383,12);p.wait_for_function(idle+'&&!cpu.graphics',timeout=60000);end=trace();assert end=={'modes':[0],'seenText':True};cmd('VERSION');p.wait_for_function(idle+'&&cpu.mem[188]===2',timeout=60000);rows.append({'name':'Text mode menu and actual CLI','return':end});assert p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web);assert p.evaluate('document.getElementById("error").textContent')==''
        b.close()
    if report:report.write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS actual offline Chromium all 12 visible/obsolete desktop actions, deliberate F1 app frontend, exact desktop pixels, only Text mode menu returns CLI')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('oracle',type=Path);p.add_argument('--chromium',type=Path,required=True);p.add_argument('--screenshot',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();run(a.html,a.chromium,a.oracle,a.screenshot,a.report)
