"""Actual offline browser boots directly from native ATLAS.CONF and host adapter."""
import argparse,json,hashlib,struct,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,vectors,chrome,oracle,screenshot,report):
    expected=json.loads(oracle.read_text())['desktop'];rows=[]
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        d=Path(td);(d/'ATLAS.CONF').write_text('BOOT_MODE=DESKTOP\n');(d/'manual.conf').write_text('DEFAULT_PARTITION=APPS32.IMG\nAUTO_MOUNT=0\nBOOT_MODE=DESKTOP\n');(d/'legacy.conf').write_text('DEFAULT_PARTITION=APPS32.IMG\nAUTO_MOUNT=1\n');(d/'bad.conf').write_text('BOOT_MODE=GUI\n')
        b=pw.chromium.launch(executable_path=str(chrome.resolve()),args=['--no-sandbox','--disable-dev-shm-usage']);p=b.new_page(viewport={'width':1600,'height':1000});errors=[];web=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.goto(html.resolve().as_uri())
        idle='cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&cpu.mem[14104]===0&&cpu.mem[14461]===0&&keyPhase===0&&cpu.textValid'
        desk=idle+'&&cpu.graphics&&cpu.mem[14084]===1&&!cpu.blitBusy&&!cpu.vgaDelay&&!cpu.modeDelay'
        screen=p.locator('#screen')
        def pixels():
            v=p.evaluate('Array.from({length:204960},(_,i)=>cpu.word(cpu.frontBase+i))');return hashlib.sha256(struct.pack('<%dH'%len(v),*v)).hexdigest()
        def click(x,y):
            screen.scroll_into_view_if_needed();box=screen.bounding_box();x=box['x']+x*box['width']/854;y=box['y']+y*box['height']/480
            p.mouse.move(x,y);p.wait_for_timeout(120);p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        def cli():
            click(383,12);p.wait_for_function(idle+'&&!cpu.graphics',timeout=60000)
        def watch_boot():
            p.evaluate('''()=>{const wr=cpu.write.bind(cpu),step=cpu.step.bind(cpu);window.bootTrace={modes:[],start:false};cpu.write=(a,v)=>{if((a&32767)===0x6084)bootTrace.modes.push(v&65535);return wr(a,v);};cpu.step=()=>{bootTrace.start=true;step();};}''')
        def start(name,want,mounted,status=None):
            watch_boot();p.locator('#run').click();p.wait_for_function((desk if want else idle+'&&!cpu.graphics')+'&&cpu.mem[189]==='+str(mounted),timeout=60000)
            if status is not None:p.wait_for_function('cpu.mem[188]==='+str(status),timeout=30000)
            assert p.evaluate('cpu.graphics')==want
            if want:assert pixels()==expected
            row={'name':name,'graphics':want,'mounted':p.evaluate('cpu.mem[189]'),'font':p.evaluate('cpu.mem[3000]'),'status':p.evaluate('cpu.mem[188]'),'modes':p.evaluate('bootTrace.modes')};rows.append(row)
            # Cold reset may write TEXT initialization; after first graphics
            # publication a boot must not request TEXT again.
            if want:assert row['modes'][-1:]==[1] and row['modes'].count(1)==1,row
            else:assert 1 not in row['modes'],row
        p.locator('#disk').set_input_files(str((vectors/'desktop.img').resolve()));p.wait_for_function('cpu.disk.length==='+str((vectors/'desktop.img').stat().st_size),timeout=30000)
        start('native disk desktop',True,1,47)
        if screenshot:screen.screenshot(path=str(screenshot))
        cli();p.locator('#demo').click();p.locator('#atlasConfFile').set_input_files(str(d/'ATLAS.CONF'));p.wait_for_function('atlasBootConfig.boot==="DESKTOP"',timeout=30000)
        start('external preference, native boot branch',True,1,47)
        cli();p.locator('#disk').set_input_files(str((vectors/'text.img').resolve()));p.wait_for_function('atlasDiskName==="text.img"',timeout=30000)
        start('native text overrides external desktop',False,1,70)
        p.locator('#disk').set_input_files(str((vectors/'invalid.img').resolve()));p.wait_for_function('atlasDiskName==="invalid.img"',timeout=30000)
        start('invalid native config fallback TEXT',False,1,78)
        p.locator('#demo').click();p.locator('#atlasConfFile').set_input_files(str(d/'manual.conf'));p.wait_for_function('atlasBootConfig.boot==="DESKTOP"&&!atlasBootConfig.auto',timeout=30000)
        start('external desktop without automount',True,0,47)
        cli();p.locator('#demo').click();p.locator('#atlasConfFile').set_input_files(str(d/'legacy.conf'));p.wait_for_function('atlasBootConfig.boot==="TEXT"&&atlasBootConfig.auto',timeout=30000)
        start('legacy config defaults to TEXT',False,1,70)
        p.locator('#atlasConfFile').set_input_files(str(d/'bad.conf'));p.wait_for_function('document.getElementById("error").textContent.includes("BOOT_MODE")',timeout=30000)
        assert p.evaluate('atlasBootConfig.boot')=='TEXT';assert not errors and not web,(errors,web)
        b.close()
    if report:report.write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS actual offline Chromium native/adapter boot modes, precedence, no direct display writes by adapter, invalid fallback/legacy compatibility')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('vectors',type=Path);p.add_argument('oracle',type=Path);p.add_argument('--chromium',type=Path,required=True);p.add_argument('--screenshot',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();run(a.html,a.vectors,a.chromium,a.oracle,a.screenshot,a.report)
