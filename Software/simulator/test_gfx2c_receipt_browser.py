"""Actual offline browser native Writer capture, mode and font revocation."""
import argparse,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
PIN='fd418dd87a0d45db14ddb3e15c4e1a2ef0ac201e4de65d04025a6a0f520f7ce0'
def run(html,chrome):
    assert hashlib.sha256(html.read_bytes()).hexdigest()==PIN
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None);p.route('http**',lambda r:r.abort())
        p.goto(html.resolve().as_uri());p.locator('#run').click()
        p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
        disk=p.evaluate('Array.from(cpu.disk)')
        p.evaluate('''window.count={blits:0,presents:0,reads:0,published:0};const w=cpu.write.bind(cpu),r=cpu.read.bind(cpu);cpu.write=(a,v)=>{a&=32767;if(a===0x6209)count.blits++;if(a===0x6006)count.presents++;if(cpu.instructionPage===4&&a>=0x7000)throw Error('capture wrote DDR');if((a===3776||a===3792)&&v===1&&cpu.mem[155]===13){if(cpu.instructionPage!==0||cpu.mem[3811]!==0)throw Error('unrestored selector');count.published++;}return w(a,v)};cpu.read=(a,...z)=>{if((a&32767)>=0x7000&&cpu.instructionPage===4){if(!cpu.protect||cpu.mem[13721]===cpu.mem[13722])throw Error('unsafe capture');count.reads++;}return r(a,...z)}''')
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay&&cpu.mem[3811]===0'
        p.locator('#command').fill('RUNGUI WRITER.ATX');p.locator('#send').click();p.wait_for_function(ready,timeout=60000)
        def revoked():assert p.evaluate('cpu.mem[3776]===0&&cpu.mem[3792]===0&&cpu.mem[3808]===0')
        def key(k):
            old=p.evaluate('cpu.mem[2806]');p.locator('#screen').focus();p.keyboard.press(k);p.wait_for_function('old=>cpu.mem[2806]!==old&&'+ready,arg=old,timeout=60000)
        def stats():return p.evaluate('({...count})')
        def valid():assert p.evaluate('''(()=>{const s=cpu.mem[13722]?3792:3776;return cpu.mem[s]===1&&cpu.mem[s+1]===cpu.mem[3610]&&cpu.mem[s+3]===cpu.mem[3001]&&cpu.mem[3808]===0&&cpu.instructionPage===0;})()''')
        revoked();before=stats();key('ArrowLeft');assert stats()==before;key('A');valid();assert stats()['reads']==34 and stats()['published']==1;key('B');valid();assert stats()['reads']==68 and stats()['published']==2
        oldfont=p.evaluate('cpu.mem[3001]');box=p.locator('#screen').bounding_box();x=box['x']+370*box['width']/854;y=box['y']+40*box['height']/480
        p.mouse.move(x,y);p.wait_for_timeout(120);p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        p.wait_for_function('old=>cpu.mem[3001]!==old&&'+ready+'&&cpu.mem[14460]===0',arg=oldfont,timeout=60000)
        assert p.evaluate('[3776,3792].every(s=>cpu.mem[s]===0||cpu.mem[s+3]===cpu.mem[3001])'),'old font receipt may not survive'
        key('F1');assert not p.evaluate('cpu.graphics');revoked();key('F1');assert p.evaluate('cpu.graphics');revoked();key('C');valid()
        p.keyboard.press('Escape');p.wait_for_function('cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000);revoked();assert p.evaluate('Array.from(cpu.disk)')==disk
        assert not errors and not web,(errors,web);b.close()
    print('PASS actual offline Chromium Writer capture, no-op, mouse font change, TEXT/GUI and close; no network or JS errors')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--chromium',type=Path,required=True);a=p.parse_args();run(a.html,a.chromium)
