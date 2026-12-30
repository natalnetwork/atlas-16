"""Real offline browser GUI, keyboard/mouse and exact acknowledged front."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chrome):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000})
        errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
        before=p.evaluate('Array.from(cpu.disk)')
        p.evaluate('''window.gfxCount={blits:0,presents:0};const w=cpu.write.bind(cpu);cpu.write=(a,v)=>{if((a&32767)===0x6209)gfxCount.blits++;if((a&32767)===0x6006)gfxCount.presents++;return w(a,v)}''')
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay&&cpu.mem[3598]===0'
        p.locator('#command').fill('RUNGUI COUNTER.ATX');p.locator('#send').click();p.wait_for_function(ready,timeout=60000)
        assert p.evaluate('cpu.graphics&&cpu.mem[3590]===1')
        def state():return p.evaluate('''({front:cpu.frontBase,...gfxCount,pixels:Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))})''')
        def key(k):
            old=p.evaluate('cpu.mem[2806]');p.locator('#screen').focus();p.keyboard.press(k)
            p.wait_for_function('old=>cpu.mem[2806]!==old&&'+ready,arg=old,timeout=60000)
        old=state();key('X');assert state()==old
        key('Y');assert state()==old
        # Real pointer click on + changes the descriptor, schedules a
        # redraw, and changes actual front. Cursor is a separate plane.
        oldbank=p.evaluate('cpu.mem[2806]');box=p.locator('#screen').bounding_box()
        x=box['x']+45*box['width']/854;y=box['y']+45*box['height']/480
        p.mouse.move(x,y);p.wait_for_timeout(120);p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        p.wait_for_function('old=>cpu.mem[2806]!==old&&'+ready,arg=oldbank,timeout=60000)
        after=state();assert after['front']!=old['front'] and after['presents']>old['presents'] and after['pixels']!=old['pixels']
        key('X');assert state()==after
        key('F1');assert not p.evaluate('cpu.graphics') and p.evaluate('cpu.mem[3590]')==0
        key('F1');assert p.evaluate('cpu.graphics')
        p.keyboard.press('Escape');p.wait_for_function('cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
        assert p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS real offline Chromium: Counter keyboard no-op preserved complete front, mouse increment redraw, mode toggle, unchanged disk')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--chromium',type=Path,required=True);a=p.parse_args();run(a.html,a.chromium)
