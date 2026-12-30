"""Actual offline Chromium verified-host mount and lookup, no guest lease."""
import argparse,hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,vector_dir,chromium):
    assert hashlib.sha256(html.read_bytes()).hexdigest()=='1e3e8b4d60589f2b6de753ef3c60b242542f1383af17254d63920ffdcfe6f8a5'
    rows=json.loads((vector_dir/'vectors.json').read_text())
    original=next(r for r in rows if r['file']=='SDK32.img')
    alt=next(r for r in rows if r['file']=='alternate.img')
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
            assert p.evaluate('cpu.currentVerifiedMount()===null&&cpu.mem[3254]===0')
        def shell(s,status):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000)
            assert p.evaluate('cpu.mem[188]')==status
        def arm(row):
            assert p.evaluate('async pin=>{window.content=await cpu.verifyMediaPin(pin);return cpu.armNextVerifiedMount(content)}',row['pin'])
            assert p.evaluate('cpu.currentVerifiedMount()===null')
        def mount(row):
            shell('MOUNT',6)
            assert p.evaluate('window.mountProof=cpu.currentVerifiedMount();!!mountProof&&!cpu.isMediaReceiptCurrent(content)&&cpu.mem[3254]===0')
            confirm(row)
        def confirm(row):
            assert p.evaluate('cpu.isVerifiedMountCurrent(mountProof)&&cpu.mem[3254]===0&&cpu.mem[3521]===0')
            assert p.evaluate('cpu.verifiedMountMetadata(mountProof)')==row['expect']
        boot();arm(original);mount(original)
        shell('FONT ATLAS.FNT',70);confirm(original)
        shell('DIR *.BAS',16);confirm(original)
        p.locator('#command').fill('RUNGUI COUNTER.ATX');p.locator('#send').click()
        p.wait_for_function(ready,timeout=60000);confirm(original)
        p.locator('#screen').focus();p.keyboard.press('Escape');p.wait_for_function(idle+'&&!cpu.graphics',timeout=60000);confirm(original)
        shell('RUNGUI MISSING.ATX',9);confirm(original)
        p.evaluate('window.oldMount=mountProof');shell('MOUNT',6)
        assert p.evaluate('cpu.currentVerifiedMount()===null&&!cpu.isVerifiedMountCurrent(oldMount)')
        arm(original);mount(original);assert p.evaluate('mountProof.generation>oldMount.generation')
        p.evaluate('window.oldCpu=cpu;window.oldMount=mountProof')
        p.locator('#disk').set_input_files(str((vector_dir/alt['file']).resolve()))
        p.wait_for_function('cpu!==oldCpu',timeout=60000)
        assert p.evaluate('oldCpu.currentVerifiedMount()===null&&!oldCpu.isVerifiedMountCurrent(oldMount)&&oldCpu.disk===null')
        boot()
        assert p.evaluate('async pin=>{try{await cpu.verifyMediaPin(pin);return false}catch{return true}}',original['pin'])
        arm(alt);mount(alt);shell('TYPE MEDIA.TXT',7);confirm(alt)
        # Actual delayed file selection callback must not supersede demo reset.
        p.evaluate('''() => {let bytes=cpu.disk;window.lateDone=false;window.lateRead=null;
            document.getElementById("disk").onchange({target:{files:[{size:bytes.length,name:"STALE.IMG",
               arrayBuffer:()=>new Promise(r=>window.lateRead=()=>r(bytes.buffer))}]}}).then(()=>window.lateDone=true)}''')
        p.evaluate('window.oldCpu=cpu;window.oldMount=mountProof');p.locator('#demo').click()
        p.evaluate('lateRead()');p.wait_for_function('lateDone',timeout=60000)
        assert 'STALE' not in p.locator('#diskname').inner_text()
        assert p.evaluate('oldCpu.currentVerifiedMount()===null&&!oldCpu.isVerifiedMountCurrent(oldMount)')
        boot();arm(original);mount(original)
        p.evaluate('window.oldCpu=cpu;window.oldMount=mountProof');p.locator('#reset').click()
        assert p.evaluate('cpu!==oldCpu&&!oldCpu.isVerifiedMountCurrent(oldMount)&&oldCpu.disk===null')
        boot()
        assert hashlib.sha256(bytes(p.evaluate('Array.from(cpu.disk)'))).hexdigest()==original['pin']
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium verified mount/lookup/missing app, ordinary remount revoke, alternate image, stale chooser and reset; native lease/stage disarmed')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('html',type=Path);a.add_argument('vectors',type=Path);a.add_argument('--chromium',type=Path,required=True);p=a.parse_args();run(p.html,p.vectors,p.chromium)
