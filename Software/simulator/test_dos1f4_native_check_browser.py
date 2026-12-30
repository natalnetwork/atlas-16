"""Actual offline Chromium: real shell, preflight receipt, no native grant."""
import argparse,hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
PIN='6663457e7a810129672bd02ee4fcb8e17f503f367725b2bbbd35d2ff781c15cd'
PIN8='700220fd28e684ae17f24e04e94e5756dcf9c56df53bd84214a42604b89aa197'
def run(html,vector_dir,chromium,profile=4):
    assert hashlib.sha256(html.read_bytes()).hexdigest()==(PIN8 if profile==8 else PIN)
    row=next(r for r in json.loads((vector_dir/'vectors.json').read_text()) if r['file']=='SDK32.img')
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
            assert p.evaluate('cpu.currentVerifiedNativeCheck()===null&&cpu.mem[3254]===0')
            assert p.evaluate('cpu.instructionBanks.length')==profile
        def shell(s,status):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000)
            assert p.evaluate('cpu.mem[188]')==status
        def arm():
            assert p.evaluate('async pin=>!!cpu.armNextNativeCheck(await cpu.verifyMediaPin(pin))',row['pin'])
            assert p.evaluate('cpu.currentVerifiedNativeCheck()===null')
        def check():
            shell('MOUNT',6)
            p.wait_for_function('!!cpu.currentVerifiedNativeCheck()',timeout=60000)
            r=p.evaluate('window.checkReceipt=cpu.currentVerifiedNativeCheck();checkReceipt')
            assert r['sha256']==row['pin'] and r['entryCount']==len(row['expect']['records'])
            assert p.evaluate('cpu.mem[3254]===4&&cpu.mem[3521]===4&&cpu.mem[3341]===0&&cpu.mem[3342]===0&&cpu.instructionPage===0&&cpu.mem[9998]===0')
            assert p.evaluate('Array.from(cpu.page(218).slice(0,checkReceipt.recordWords))')==records[row['file']][r['generation']-1]
            assert p.evaluate('cpu.isVerifiedNativeCheckCurrent(checkReceipt)&&!!cpu.currentVerifiedMount()&&!cpu.currentVerifiedNativeStage()')
        boot();arm();check()
        shell('TYPE MISSING.TXT',9)
        assert p.evaluate('cpu.currentVerifiedNativeCheck()===null&&!cpu.isVerifiedNativeCheckCurrent(checkReceipt)&&cpu.mem[3254]===0&&!!cpu.currentVerifiedMount()')
        arm();check()
        shell('MOUNT',6)
        assert p.evaluate('cpu.currentVerifiedNativeCheck()===null&&!cpu.isVerifiedNativeCheckCurrent(checkReceipt)&&cpu.mem[3254]===0')
        arm();check();p.evaluate('window.oldCpu=cpu;window.oldCheck=checkReceipt')
        p.locator('#reset').click()
        assert p.evaluate('cpu!==oldCpu&&!oldCpu.isVerifiedNativeCheckCurrent(oldCheck)&&oldCpu.disk===null')
        boot()
        assert not errors and not web,(errors,web)
        b.close()
    print('PASS actual offline Chromium native check receipt, ordinary lookup and remount revocation, old object retirement; no native grant or external traffic')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('html',type=Path);a.add_argument('vectors',type=Path);a.add_argument('--chromium',type=Path,required=True);a.add_argument('--profile',type=int,choices=(4,8),default=4);p=a.parse_args();run(p.html,p.vectors,p.chromium,p.profile)
