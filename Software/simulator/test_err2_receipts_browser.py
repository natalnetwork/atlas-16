"""Real offline browser: receipt identity, native BASIC and UI reset retirement."""
import argparse,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,disk,chromium):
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
        def boot():
            p.locator('#run').click()
            p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        def command(s):
            p.locator('#command').fill(s);p.locator('#send').click()
        def shell(s,code,line=None):
            n=p.evaluate('cpu.mem[187]');command(s)
            p.wait_for_function('n=>cpu.mem[187]===((n+1)&65535)&&'+idle+'&&!!cpu.currentDiagnosticReceipt()',arg=n,timeout=60000)
            got=p.evaluate('cpu.currentDiagnosticReceipt()')
            assert (got['code'],got['line'],got['terminal'])==(code,line,'response'),got
            assert p.evaluate('Object.isFrozen(cpu.currentDiagnosticReceipt())&&!cpu.isDiagnosticReceiptCurrent({...cpu.currentDiagnosticReceipt()})')
        boot();before=p.evaluate('Array.from(cpu.disk)')
        shell('BASIC DIVZERO.BAS','BAS-008',3)
        rows=p.evaluate("Array.from({length:34},(_,n)=>String.fromCharCode(...cpu.textFront.slice(n*106,(n+1)*106).map(w=>w&255)))")
        assert any('BAS-008 DIVIDE BY ZERO LINE 3' in r for r in rows),rows
        p.evaluate('window.oldReceipt=cpu.currentDiagnosticReceipt()')
        shell('BASIC DIVDEMO.BAS','SH-073')
        assert p.evaluate('!cpu.isDiagnosticReceiptCurrent(oldReceipt)')
        command('RUNGUI COUNTER.ATX');p.wait_for_function(ready,timeout=60000)
        assert p.evaluate('cpu.currentDiagnosticReceipt()===null')
        p.locator('#screen').focus();p.keyboard.press('Escape')
        p.wait_for_function(idle+"&&cpu.currentDiagnosticReceipt()?.code==='SH-069'",timeout=60000)
        assert p.evaluate('Array.from(cpu.disk)')==before
        p.evaluate('window.oldCpu=cpu;window.oldReceipt=cpu.currentDiagnosticReceipt()')
        p.locator('#reset').click()
        assert p.evaluate('cpu!==oldCpu&&!oldCpu.isDiagnosticReceiptCurrent(oldReceipt)&&cpu.currentDiagnosticReceipt()===null')
        boot();shell('BASIC DIVZERO.BAS','BAS-008',3)
        p.evaluate('window.oldCpu=cpu;window.oldReceipt=cpu.currentDiagnosticReceipt()')
        p.locator('#disk').set_input_files(str(disk.resolve()))
        p.wait_for_function('cpu!==oldCpu',timeout=60000)
        assert p.evaluate('!oldCpu.isDiagnosticReceiptCurrent(oldReceipt)&&cpu.currentDiagnosticReceipt()===null')
        boot();shell('BASIC DIVDEMO.BAS','SH-073')
        assert p.evaluate('Array.from(cpu.disk)')==before
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium native errors, GUI launch/close, UI reset and image replacement retire old objects; no web traffic')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('html',type=Path);p.add_argument('disk',type=Path);p.add_argument('--chromium',type=Path,required=True);a=p.parse_args();run(a.html,a.disk,a.chromium)
