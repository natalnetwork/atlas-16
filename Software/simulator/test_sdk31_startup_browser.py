"""Consolidated morning check: exact shipped earlier executables and mode switching."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chromium):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=browser.new_page(viewport={'width':1920,'height':1080})
        external=[];errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
        before=p.evaluate('Array.from(cpu.disk)')
        def cmd(s,status):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
            assert p.evaluate('cpu.mem[188]')==status,(s,p.evaluate('cpu.mem[188]'))
        def screen():
            return p.evaluate('Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd())')
        for name,expected in [('LOOPDEMO.ATX',['12345']),('NUMDEMO.ATX',['-32768','32768']),('JACK.ATX',['12345'])]:
            cmd('RUN '+name,19)
            assert p.evaluate('cpu.mem[9218]')==42,(name,screen())
            for want in expected:assert any(want in s for s in screen()),(name,screen())
        cmd('MODE GRAPHICS',41);assert p.evaluate('cpu.graphics')
        cmd('MODE TEXT',40);assert not p.evaluate('cpu.graphics')
        assert p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not external,(errors,external)
        browser.close()
    print('PASS actual SDK31 automatic mount, previous LOOPDEMO/NUMDEMO/JACK ATX execution, MODE GRAPHICS/TEXT, immutable disk')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('html',type=Path);a.add_argument('--chromium',type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
