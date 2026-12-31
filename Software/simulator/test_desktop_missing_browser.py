"""Actual offline Chromium, native desktop icon errors and graphical recovery."""
import argparse,hashlib,struct
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chrome,missing,screenshot):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri())
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&cpu.mem[14104]===0&&keyPhase===0'
        desktop=idle+'&&cpu.graphics&&cpu.mem[14084]===1&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        modal='cpu.mem[14104]===2&&cpu.graphics&&cpu.mem[14108]===1&&keyPhase===0&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        def pixels():return p.evaluate('Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))')
        def cmd(t):p.locator('#command').fill(t);p.locator('#send').click()
        screen=p.locator('#screen')
        def click(x,y):
            screen.scroll_into_view_if_needed();box=screen.bounding_box();x=box['x']+x*box['width']/854;y=box['y']+y*box['height']/480
            p.mouse.move(x,y);p.wait_for_timeout(160);p.mouse.down();p.wait_for_timeout(160);p.mouse.up()
        def start():
            p.locator('#run').click();p.wait_for_function(idle,timeout=60000);cmd('DESKTOP');p.wait_for_function(desktop,timeout=60000)
        start();before=p.evaluate('Array.from(cpu.disk)');old=pixels()
        click(59,168);p.wait_for_function(modal,timeout=60000);assert p.evaluate('[cpu.mem[14105],cpu.mem[14106]]')==[4,3];dialog=pixels();assert dialog!=old
        if screenshot:screen.screenshot(path=str(screenshot))
        screen.focus();p.keyboard.press('Enter');p.wait_for_function(desktop,timeout=60000);assert pixels()==old
        click(280,12);p.wait_for_function(modal,timeout=60000);assert pixels()==dialog;click(427,276);p.wait_for_function(desktop,timeout=60000);assert pixels()==old
        # Successful installed app remains available and returns to desktop.
        click(530,303);p.wait_for_function('cpu.mem[155]===14&&cpu.graphics&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay',timeout=60000);screen.focus();p.keyboard.press('Escape');p.wait_for_function(desktop,timeout=60000);assert pixels()==old and p.evaluate('Array.from(cpu.disk)')==before
        # File selector is the real browser input. Missing-app image is valid
        # and has precisely the three executable entries removed.
        p.locator('#disk').set_input_files(str(missing.resolve()));p.wait_for_function('cpu.disk.length==='+str(missing.stat().st_size),timeout=30000)
        start();old=pixels();click(300,303);p.wait_for_function(modal,timeout=60000);assert p.evaluate('[cpu.mem[14105],cpu.mem[14106]]')==[1,1]
        screen.focus();p.keyboard.press('Escape');p.wait_for_function(desktop,timeout=60000);assert pixels()==old
        assert not errors and not web,(errors,web);assert p.evaluate('document.getElementById("error").textContent')==''
        b.close()
    print('PASS actual offline Chromium Terminal icon/menu, Enter/mouse, Calc launch/return and missing Editor on valid disk; exact desktop raster restored, no web/JS errors')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('missing',type=Path);p.add_argument('--chromium',type=Path,required=True);p.add_argument('--screenshot',type=Path);a=p.parse_args();run(a.html,a.chromium,a.missing,a.screenshot)
