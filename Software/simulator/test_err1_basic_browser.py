"""Actual offline Chromium: native shell and native second-guest Editor error."""
import argparse,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,chromium):
    assert hashlib.sha256(html.read_bytes()).hexdigest()=='5e74a9083dea57c5dc1bc80ef73c078dd2ee29003b9be7b745e1399ef95f9179'
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1500,'height':1000})
        errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.route('http**',lambda r:r.abort())
        p.goto(html.resolve().as_uri())
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]'
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay'
        p.locator('#run').click()
        p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        before=p.evaluate('Array.from(cpu.disk)')
        def command(s):
            p.locator('#command').fill(s);p.locator('#send').click()
        def shell(s,status,line,text):
            n=p.evaluate('cpu.mem[187]');command(s)
            p.wait_for_function('n=>cpu.mem[187]===n+1&&'+idle,arg=n,timeout=60000)
            assert p.evaluate('cpu.mem[188]')==status
            if line is not None:assert p.evaluate('cpu.mem[9993]')==line
            rows=p.evaluate("Array.from({length:34},(_,n)=>String.fromCharCode(...cpu.textFront.slice(n*106,(n+1)*106).map(w=>w&255)))")
            assert any(text in row for row in rows),rows
        shell('BASIC DIVZERO.BAS',74,3,'BAS-008 DIVIDE BY ZERO LINE 3')
        assert p.evaluate('Array.from(cpu.mem.slice(9990,9994))')==[8,0,0,3]
        shell('BASIC DIVDEMO.BAS',73,0,'BASIC OK 42')
        command('NEW TESTERR.BAS');p.wait_for_function(ready,timeout=60000)
        p.locator('#screen').focus();p.keyboard.type('PRINT X',delay=25)
        p.wait_for_function("()=>{try{return nativeDocumentSnapshot().text==='PRINT X'}catch(e){return false}}",timeout=60000)
        snap=p.evaluate('nativeDocumentSnapshot()')
        p.locator('#testBasic').click()
        p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
        assert 'BAS-004 UNDEFINED VAR LINE 1' in p.locator('#basicTestOutput').inner_text(),p.locator('#basicTestOutput').inner_text()
        assert p.evaluate('nativeDocumentSnapshot()')==snap
        assert p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium native shell success/error and second-guest Editor error; original source and disk unchanged, no web traffic')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('html',type=Path);a.add_argument('--chromium',type=Path,required=True);p=a.parse_args();run(p.html,p.chromium)
