"""Actual offline browser, media source and generation; no guest lease."""
import argparse,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,disk,alt,chromium):
    pin=hashlib.sha256(disk.read_bytes()).hexdigest()
    pin2=hashlib.sha256(alt.read_bytes()).hexdigest()
    assert pin!=pin2
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri())
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]'
        ready='cpu.mem[155]===14&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        def boot():
            p.locator('#run').click()
            p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        def pin_current(value):
            assert p.evaluate('async pin=>{window.proof=await cpu.verifyMediaPin(pin);return cpu.isMediaReceiptCurrent(proof)}',value)
        def shell(s):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000)
        boot();pin_current(pin)
        g=p.evaluate('cpu.mediaGeneration')
        assert p.evaluate('cpu.mediaReads')>0
        assert p.evaluate('cpu.mem[3254]')==0
        p.evaluate('cpu.disk.fill(0)');pin_current(pin)
        p.locator('#command').fill('RUNGUI COUNTER.ATX');p.locator('#send').click()
        p.wait_for_function(ready,timeout=60000)
        assert p.evaluate('cpu.isMediaReceiptCurrent(proof)&&cpu.mem[3610]===1&&cpu.mem[3254]===0')
        p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle+'&&!cpu.graphics',timeout=60000)
        shell('MOUNT');assert p.evaluate('cpu.mediaGeneration')>g
        assert not p.evaluate('cpu.isMediaReceiptCurrent(proof)');pin_current(pin)
        p.evaluate('window.oldCpu=cpu;window.oldProof=proof')
        p.locator('#disk').set_input_files(str(alt.resolve()))
        p.wait_for_function('cpu!==oldCpu',timeout=60000)
        assert p.evaluate('!oldCpu.isMediaReceiptCurrent(oldProof)&&oldCpu.disk===null&&!oldCpu.armed')
        boot();pin_current(pin2);assert p.evaluate('cpu.mem[3254]')==0
        assert p.evaluate('async pin=>{try{await cpu.verifyMediaPin(pin);return false}catch{return true}}',pin)
        pin_current(pin2)
        # Real selection callback waiting for file bytes. A newer Demo reset
        # must win; late completion cannot replace it or the current pin.
        p.evaluate('''() => {let bytes=cpu.disk;window.lateDone=false;window.lateRead=null;
            document.getElementById("disk").onchange({target:{files:[{size:bytes.length,name:"STALE.IMG",
               arrayBuffer:()=>new Promise(r=>window.lateRead=()=>r(bytes.buffer))}]}}).then(()=>window.lateDone=true)}''')
        p.locator('#demo').click()
        p.evaluate('lateRead()');p.wait_for_function('lateDone',timeout=60000)
        assert 'STALE' not in p.locator('#diskname').inner_text()
        assert p.evaluate('cpu.mediaGeneration')>g
        boot();pin_current(pin)
        assert p.evaluate('cpu.mem[3254]')==0
        # Reset must retire even a referenced old CPU with verified media.
        p.evaluate('window.oldCpu=cpu;window.oldProof=proof')
        p.locator('#reset').click()
        assert p.evaluate('cpu!==oldCpu&&!oldCpu.isMediaReceiptCurrent(oldProof)&&oldCpu.disk===null')
        boot();pin_current(pin)
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium auto/manual mount, native launch, different image pin, late file selection rejected, old CPU retirement and Demo/reset; no guest lease')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("disk",type=Path);a.add_argument("alt",type=Path);a.add_argument("--chromium",type=Path,required=True)
    opt=a.parse_args();run(opt.html,opt.disk,opt.alt,opt.chromium)
