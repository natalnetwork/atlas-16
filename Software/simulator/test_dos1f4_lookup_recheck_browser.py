"""Offline real browser shell and one-use native post-lookup receipt."""
import argparse,hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
PIN='09b80d188d68aae952e12c52d565985037e020d8d68e463a7c6b313d25557c77'
def run(html,vectors,chromium):
    assert hashlib.sha256(html.read_bytes()).hexdigest()==PIN
    row=next(r for r in json.loads((vectors/'vectors.json').read_text()) if r['file']=='SDK32.img')
    labels=json.loads((html.parent/'labels.json').read_text())
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=b.new_page(viewport={'width':1500,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None);p.route('http**',lambda r:r.abort())
        p.goto(html.resolve().as_uri());idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]'
        p.locator('#run').click();p.wait_for_function(idle+'&&cpu.mem[189]===1&&cpu.mem[3000]===1',timeout=60000)
        def shell(s,status):
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&'+idle,arg=old,timeout=60000);assert p.evaluate('cpu.mem[188]')==status
        def arm():
            assert p.evaluate('async pin=>!!cpu.armNextNativeCheck(await cpu.verifyMediaPin(pin))',row['pin']);shell('MOUNT',6)
            p.wait_for_function('!!cpu.currentVerifiedNativeCheck()',timeout=60000)
            assert p.evaluate('window.oldProof=cpu.currentVerifiedNativeCheck();!!cpu.armNextNativeLookupRecheck(oldProof)')
        p.evaluate('''pc=>{window.observed=[];const step=cpu.step;cpu.step=function(...args){const result=step.apply(this,args);if(this.pc===pc){const r=this.currentVerifiedNativeLookupRecheck();if(r)observed.push({receipt:r,kind:r.kind,words:r.recordWords,old:this.currentVerifiedNativeCheck(),state:this.mem[3521],marker:this.mem[3254],nativeMount:this.mem[3341]});}return result;}}''',labels['DOS1D_LOOKUP_RETURN'][1]+1)
        arm();shell('TYPE LETTER.TXT',7)
        o=p.evaluate('observed');assert len(o)==1 and o[0]['kind']=='lookup-recheck' and o[0]['words']==16*len(row['expect']['records']) and o[0]['old'] is None and o[0]['state']==o[0]['marker']==4 and o[0]['nativeMount']==0
        assert p.evaluate('!cpu.currentVerifiedNativeLookupRecheck()&&!cpu.isVerifiedNativeCheckCurrent(oldProof)&&!cpu.isVerifiedNativeLookupRecheckCurrent(observed[0].receipt)')
        arm();shell('TYPE MISSING.TXT',9);assert p.evaluate('observed.length===1&&!cpu.currentVerifiedNativeLookupRecheck()')
        arm();p.evaluate('window.oldCpu=cpu');p.locator('#reset').click();assert p.evaluate('cpu!==oldCpu&&!oldCpu.isVerifiedNativeCheckCurrent(oldProof)&&!oldCpu.currentVerifiedNativeLookupRecheck()')
        assert not errors and not web,(errors,web);b.close()
    print('PASS actual offline Chromium native TYPE/recheck, not found and retired old CPU; no native grant or external traffic')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('vectors',type=Path);p.add_argument('--chromium',type=Path,required=True);a=p.parse_args();run(a.html,a.vectors,a.chromium)
