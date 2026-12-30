"""Actual extracted offline Writer browser, keyboard/mouse/font/revoke."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chrome):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
        disk=p.evaluate('Array.from(cpu.disk)')
        p.evaluate('''window.count={blits:0,presents:0};const w=cpu.write.bind(cpu);cpu.write=(a,v)=>{if((a&32767)===0x6209)count.blits++;if((a&32767)===0x6006)count.presents++;return w(a,v)}''')
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay&&cpu.mem[3598]===0'
        p.locator('#command').fill('RUNGUI WRITER.ATX');p.locator('#send').click();p.wait_for_function(ready,timeout=60000)
        def state():return p.evaluate('''({base:cpu.frontBase,...count,pixels:Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))})''')
        def armed():assert p.evaluate('cpu.graphics&&cpu.mem[9905]===2&&cpu.mem[3603]===2&&cpu.mem[3590]===1&&cpu.instructionPage===0')
        def key(k):
            old=p.evaluate('cpu.mem[2806]');p.locator('#screen').focus();p.keyboard.press(k)
            p.wait_for_function('old=>cpu.mem[2806]!==old&&'+ready,arg=old,timeout=60000)
        armed();before=state();key('ArrowLeft');assert state()==before
        key('Backspace');assert state()==before
        key('A');after=state();assert after['presents']>before['presents'] and after['pixels']!=before['pixels'];armed()
        key('ArrowRight');assert state()==after
        # Real pointer click through native Writer font menu.
        oldfont=p.evaluate('cpu.mem[3001]');box=p.locator('#screen').bounding_box()
        x=box['x']+370*box['width']/854;y=box['y']+40*box['height']/480
        p.mouse.move(x,y);p.wait_for_timeout(120);p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        p.wait_for_function('old=>cpu.mem[3001]!==old&&'+ready+'&&cpu.mem[14460]===0',arg=oldfont,timeout=60000)
        armed();newfont=state();assert newfont['presents']>after['presents'] and newfont['pixels']!=after['pixels']
        key('ArrowRight');assert state()==newfont
        key('F1');assert not p.evaluate('cpu.graphics') and p.evaluate('cpu.mem[3590]')==0
        key('F1');armed();assert p.evaluate('cpu.page(208+cpu.mem[2806])[64]')==65
        p.keyboard.press('Escape');p.wait_for_function('cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
        assert p.evaluate('cpu.mem[3590]')==0 and p.evaluate('Array.from(cpu.disk)')==disk
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium Writer no-op, changed frame, native mouse font menu and mode/close without network')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--chromium',type=Path,required=True);a=p.parse_args();run(a.html,a.chromium)
