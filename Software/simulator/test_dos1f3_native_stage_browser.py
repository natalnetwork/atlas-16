"""Real offline Chromium verification of stage-only metadata."""
import argparse,hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,vector_dir,chromium):
    assert hashlib.sha256(html.read_bytes()).hexdigest()=='22d53b683910cc2fd528c9fa7f7d02a3cbdda6eafcde35cb92f4a1e78e6bf475'
    rows=json.loads((vector_dir/'vectors.json').read_text())
    row=next(r for r in rows if r['file']=='SDK32.img')
    records=json.loads((vector_dir/'native-records.json').read_text())
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1500,'height':1000})
        errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.route('http**',lambda r:r.abort())
        p.goto(html.resolve().as_uri())
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]'
        def boot():
            p.locator('#run').click()
            p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
            assert p.evaluate('cpu.currentVerifiedNativeStage()===null&&cpu.mem[3254]===0')
        def shell(s,status):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000)
            assert p.evaluate('cpu.mem[188]')==status
        def arm():
            assert p.evaluate('async pin=>cpu.armNextVerifiedMount(await cpu.verifyMediaPin(pin))',row['pin'])
            assert p.evaluate('cpu.currentVerifiedNativeStage()===null')
        def stage():
            shell('MOUNT',6)
            r=p.evaluate('window.stage=cpu.currentVerifiedNativeStage();stage')
            assert r['sha256']==row['pin'] and r['entryCount']==len(row['expect']['records'])
            assert p.evaluate('cpu.mem[3254]===2&&cpu.mem[3521]===3&&cpu.mem[3341]===0&&cpu.mem[3342]===0')
            assert p.evaluate('Array.from(cpu.page(218).slice(0,stage.recordWords))')==records[row['file']][r['generation']-1]
            assert p.evaluate('cpu.isVerifiedNativeStageCurrent(stage)&&!!cpu.currentVerifiedMount()')
        boot();arm();stage()
        shell('TYPE MISSING.TXT',9)
        assert p.evaluate('cpu.currentVerifiedNativeStage()===null&&!cpu.isVerifiedNativeStageCurrent(stage)&&cpu.mem[3254]===0&&!!cpu.currentVerifiedMount()')
        arm();stage()
        shell('MOUNT',6)
        assert p.evaluate('cpu.currentVerifiedNativeStage()===null&&!cpu.isVerifiedNativeStageCurrent(stage)&&cpu.mem[3254]===0')
        arm();stage()
        p.evaluate('window.oldCpu=cpu;window.oldStage=stage')
        p.locator('#reset').click()
        assert p.evaluate('cpu!==oldCpu&&!oldCpu.isVerifiedNativeStageCurrent(oldStage)&&oldCpu.disk===null')
        boot()
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium native stage/readback, lookup and ordinary remount revoke, reset, no native publication/network/page errors')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('html',type=Path);a.add_argument('vectors',type=Path);a.add_argument('--chromium',type=Path,required=True);p=a.parse_args();run(p.html,p.vectors,p.chromium)
