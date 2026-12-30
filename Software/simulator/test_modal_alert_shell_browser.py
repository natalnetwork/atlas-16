"""Actual offline Chromium F2 queue, native help, mouse/Enter and restoration."""
import argparse,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chrome,screenshot):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]'
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay&&cpu.mem[3832]===0&&cpu.mem[3706]===0&&keyPhase===0'
        visible='cpu.mem[3832]===1&&cpu.mem[3706]===2&&cpu.instructionPage===5&&cpu.mem[3836]===1&&keyPhase===0&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        before=p.evaluate('Array.from(cpu.disk)')
        p.locator('#command').fill('RUNGUI COUNTER.ATX');p.locator('#send').click();p.wait_for_function(ready,timeout=60000)
        def pixels():return p.evaluate('Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))')
        def snapshot():return p.evaluate('[cpu.mem[3610],cpu.mem[2806],cpu.instructionPage,Array.from(cpu.page(208+cpu.mem[2806])),Array.from(cpu.page(210+cpu.mem[2806]))]')
        initial=snapshot();old=pixels()
        def open_help():p.locator('#screen').focus();p.keyboard.press('F2');p.wait_for_function(visible,timeout=60000)
        open_help();modal=pixels();assert modal!=old;assert p.evaluate('cpu.mem[3707]')==1
        if screenshot:p.locator('#screen').screenshot(path=str(screenshot))
        p.keyboard.press('Enter');p.wait_for_function(ready,timeout=60000);assert pixels()==old and snapshot()==initial
        open_help();assert pixels()==modal and p.evaluate('cpu.mem[3707]')==2
        # Mouse is in 854×480 logical space while the canvas is 1280×720.
        screen=p.locator('#screen');screen.scroll_into_view_if_needed();box=screen.bounding_box();x=box['x']+427*box['width']/854;y=box['y']+345*box['height']/480
        p.mouse.move(x,y);p.wait_for_timeout(160);p.mouse.down();p.wait_for_timeout(160);p.mouse.up()
        p.wait_for_function(ready,timeout=60000);assert pixels()==old and snapshot()==initial
        # Native application controls still work after restoring the old
        # scene, without reusing the modal's pending pointer click.
        def app_click(xx):
            prev=p.evaluate('cpu.mem[2806]');x=box['x']+xx*box['width']/854;y=box['y']+40*box['height']/480
            p.mouse.move(x,y);p.wait_for_timeout(160);p.mouse.down();p.wait_for_timeout(160);p.mouse.up()
            p.wait_for_function('prev=>cpu.mem[2806]!==prev&&'+ready,arg=prev,timeout=60000)
        app_click(20);assert pixels()!=old;app_click(110);assert pixels()==old
        # Normal application Escape after modal closes, no consumed key leaks.
        p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle+'&&!cpu.graphics',timeout=60000)
        assert p.evaluate('cpu.mem[3610]')==0 and p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web)
        assert p.evaluate('document.getElementById("error").textContent')==''
        b.close()
    print('PASS actual offline Chromium F2 help, Enter and pointer OK, two exact restored app frames, no network/JS errors')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('html',type=Path);a.add_argument('--chromium',type=Path,required=True);a.add_argument('--screenshot',type=Path);x=a.parse_args();run(x.html,x.chromium,x.screenshot)
