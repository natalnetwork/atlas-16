"""Actual offline native app lifecycle and owner, no media lease."""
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
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]'
        p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        before=p.evaluate('Array.from(cpu.disk)')
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        def owner(a,h):assert p.evaluate('Array.from(cpu.mem.slice(3610,3616))')==[a,h,0,0,0,0] and p.evaluate('cpu.mem[3254]')==0
        def launch(s,n):p.locator('#command').fill(s);p.locator('#send').click();p.wait_for_function(ready,timeout=60000);owner(n,n)
        def key(k,n):
            old=p.evaluate('cpu.mem[2806]');p.locator('#screen').focus();p.keyboard.press(k)
            p.wait_for_function('old=>cpu.mem[2806]!==old&&'+ready,arg=old,timeout=60000);owner(n,n)
        def close(n):
            p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle+'&&!cpu.graphics',timeout=60000);owner(0,n)
        owner(0,0);launch('RUNGUI COUNTER.ATX',1);key('X',1);key('F1',1);key('F1',1);close(1)
        launch('RUNGUI WRITER.ATX',2);oldfont=p.evaluate('cpu.mem[3001]');box=p.locator('#screen').bounding_box()
        x=box['x']+370*box['width']/854;y=box['y']+40*box['height']/480
        p.mouse.move(x,y);p.wait_for_timeout(120);p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        p.wait_for_function('old=>cpu.mem[3001]!==old&&'+ready+'&&cpu.mem[14460]===0',arg=oldfont,timeout=60000);owner(2,2)
        key('ArrowLeft',2);close(2)
        old=p.evaluate('cpu.mem[187]');p.locator('#command').fill('RUNGUI MISSING.ATX');p.locator('#send').click()
        p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000)
        assert p.evaluate('cpu.mem[188]')==9;owner(0,2)
        assert p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium native launch/F1/font/close/missing-file owner lifecycle, immutable disk, no lease')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--chromium',type=Path,required=True);a=p.parse_args();run(a.html,a.chromium)
