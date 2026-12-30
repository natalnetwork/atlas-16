"""Actual offline browser long BASIC, INPUT and real subsequent app launch."""
import argparse,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
PIN='b4156317feb387081eecf3e9623d4c875a4eeea27f88a8c923e9441eec8f1661'
COMBINED_PIN='5c088eb89798ae12720c299df7a2bca27b321077ffaa134c1f83788def033748'
MEDIA='04d2f329404f77ab8ed86ec072ce8bcc1af92aeb529e283e91d2ca3c5df85653'
def run(html,disk,chrome,combined=False):
    assert hashlib.sha256(html.read_bytes()).hexdigest()==(COMBINED_PIN if combined else PIN) and hashlib.sha256(disk.read_bytes()).hexdigest()==MEDIA
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1500,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None);p.route('http**',lambda r:r.abort())
        p.goto(html.resolve().as_uri());p.locator('#disk').set_input_files(str(disk.resolve()));p.wait_for_function('n=>cpu.disk.length===n',arg=disk.stat().st_size);p.locator('#run').click()
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]';ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay';suspended='cpu.mem[155]===19&&cpu.mem[5866]===6&&!cpu.textPending&&!cpu.mem[13619]'
        p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        def shell(s,status):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click();p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000);assert p.evaluate('cpu.mem[188]')==status
        def begin(s,w):
            p.locator('#command').fill(s);p.locator('#send').click();p.wait_for_function(w,timeout=60000)
        def cleared():assert p.evaluate('cpu.mem.slice(3200,3840).every((v,i)=>[140,346,411].includes(i)||v===0)&&cpu.mem.slice(9926,9934).every(v=>v===0)')
        shell('BASIC LONGIDX.BAS',73);cleared();shell('TYPE LETTER.TXT',7)
        begin('RUNGUI COUNTER.ATX',ready);first=p.evaluate('cpu.mem[3610]');assert first>0
        p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle,timeout=60000)
        begin('BASIC LONGIN.BAS',suspended);assert p.evaluate('n=>cpu.mem[9926]===1&&cpu.mem[9929]===n',arg=first)
        p.locator('#screen').focus();p.keyboard.press('7');p.keyboard.press('Enter');p.wait_for_function(idle,timeout=60000);assert p.evaluate('cpu.mem[188]===73&&cpu.mem[9991]===7');cleared()
        begin('BASIC LONGIF.BAS',suspended);assert p.evaluate('cpu.mem[9926]===1&&cpu.mem[3545]===1');p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle,timeout=60000);assert p.evaluate('cpu.mem[188]===74');cleared()
        begin('RUNGUI COUNTER.ATX',ready);assert p.evaluate('n=>cpu.mem[3610]===n+1',arg=first)
        p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle,timeout=60000)
        if combined:
            begin('RUNGUI WRITER.ATX',ready);p.locator('#screen').focus();p.keyboard.press('A');p.wait_for_function(ready+'&&cpu.mem[cpu.mem[13722]?3792:3776]===1',timeout=60000);p.keyboard.press('Escape');p.wait_for_function(idle,timeout=60000);assert p.evaluate('cpu.mem[3776]===0&&cpu.mem[3792]===0')
        begin('BASIC LONGIN.BAS',suspended);assert p.evaluate('cpu.mem[9926]===1');p.evaluate('window.oldCpu=cpu');p.locator('#reset').click();assert p.evaluate('cpu!==oldCpu&&cpu.mem[9926]===0');p.locator('#run').click();p.wait_for_function(idle+'&&cpu.mem[189]===1',timeout=60000);assert p.evaluate('cpu.mem.slice(9926,9934).every(v=>v===0)')
        assert not errors and not web,(errors,web);b.close()
    print('PASS offline Chromium long BASIC, INPUT resume/cancel, subsequent native RUNGUI and reset; no external traffic/errors')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('disk',type=Path);p.add_argument('--chromium',type=Path,required=True);p.add_argument('--combined',action='store_true');a=p.parse_args();run(a.html,a.disk,a.chromium,a.combined)
