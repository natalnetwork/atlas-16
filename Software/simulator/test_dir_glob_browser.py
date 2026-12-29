"""Actual offline Runtime 0.39: native DIR masks, MORE, immutable disk and prior workflows."""
import argparse,sys,tempfile,zipfile
from pathlib import Path
from fnmatch import fnmatchcase
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Software/tools"),str(ROOT/"Tools")]
from atlasfs import parse_image,update_copy
from package_atlas_dir_glob import NAME,PREFIX,SDK_SHA,sha
def run(kit,sdk,chromium):
    assert sha(sdk.read_bytes())==SDK_SHA
    with zipfile.ZipFile(sdk) as z:disk=z.read("Atlas-Native-App-SDK-0.32/APPS32.IMG")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        with zipfile.ZipFile(kit) as z:
            files={i.filename[len(PREFIX):]:z.read(i) for i in z.infolist()}
            assert z.testzip() is None
            for line in files["SHA256SUMS.txt"].decode().splitlines():
                digest,name=line.split("  ",1);assert sha(files[name])==digest
        html=d/NAME;html.write_bytes(files[NAME])
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
            p=b.new_page(viewport={'width':1920,'height':1080})
            errors=[];web=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
            p.route('http**',lambda r:r.abort())
            p.goto(html.as_uri());p.locator('#run').click()
            def ready():p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
            ready();assert bytes(p.evaluate('Array.from(cpu.disk)'))==disk
            def command(s,status):
                old=p.evaluate('cpu.mem[187]');p.locator('#command').fill(s);p.locator('#send').click()
                p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
                assert p.evaluate('cpu.mem[188]')==status,(s,p.evaluate('cpu.mem[188]'),screen())
            def screen():
                return p.evaluate('Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))')
            def names(data):return [e.name for e in parse_image(data).entries]
            def listed(mask,all_names):
                m=mask.upper()
                return [n for n in all_names if fnmatchcase(n,m) or (m.endswith(".*") and "." not in n and fnmatchcase(n,m[:-2]))]
            def verify_page(wanted,has_more):
                rows=screen()
                actual=[rows[i//4][(i%4)*26:(i%4)*26+26].strip() for i in range(len(wanted))]
                assert actual==wanted,(actual,wanted,rows)
                if len(wanted)%4:
                    assert not rows[(len(wanted)-1)//4][(len(wanted)%4)*26:].strip(),rows
                end=(len(wanted)+3)//4
                assert rows[end].strip()==("MORE" if has_more else "ATLAS>"),(end,rows)
                if has_more:assert rows[end+1].strip()=="ATLAS>"
            def mask_pages(mask,n):
                cache=p.evaluate('Array.from(cpu.mem.slice(6912,9216))')
                wanted=listed(mask,n);assert wanted
                command("DIR "+mask,16)
                for i in range(0,len(wanted),112):
                    if i:command("MORE",16)
                    verify_page(wanted[i:i+112],i+112<len(wanted))
                command("MORE",17)
                assert "END OF DIRECTORY" in "\n".join(screen())
                assert p.evaluate('Array.from(cpu.mem.slice(6912,9216))')==cache
            for mask in ("*.bas","w*.*","*.*","?*.ATX"):
                mask_pages(mask,names(disk))
            command("DIR ZZZZZZ.*",18);assert "NO MATCHES" in "\n".join(screen())
            command("DIR A/B",11);assert "INVALID MASK" in "\n".join(screen())
            command("DIR",16);verify_page(names(disk),False)
            for name,expected in [('LOOPDEMO.ATX',['12345']),('NUMDEMO.ATX',['-32768','32768']),('JACK.ATX',['12345'])]:
                command('RUN '+name,19);assert p.evaluate('cpu.mem[9218]')==42
                assert all(x in "\n".join(screen()) for x in expected)
            command('MODE GRAPHICS',41);command('MODE TEXT',40)
            assert bytes(p.evaluate('Array.from(cpu.disk)'))==disk
            current=names(disk);extra={f"W{i:03}.BAS":b"EXIT 0\n" for i in range(256-len(current))}
            assert not set(extra).intersection(current)
            full=update_copy(disk,extra);assert len(names(full))==256
            img=d/"MASKTEST.IMG";img.write_bytes(full)
            p.locator('#disk').set_input_files(str(img));p.wait_for_function("document.getElementById('diskname').textContent.startsWith('MASKTEST.IMG')",timeout=60000);p.locator('#run').click();ready()
            for mask in ("W*.BAS","*.*"):mask_pages(mask,names(full))
            assert bytes(p.evaluate('Array.from(cpu.disk)'))==full
            assert p.evaluate("cpu.unmodeledReads===0 && cpu.unmodeledWrites===0")
            assert not errors and not web,(errors,web)
            b.close()
        # Actual editor snapshot, native BASIC and GUI APP preview after
        # ROM relocation in the exact new Runtime, not the original HTML.
        from test_basic_book_sdk32_browser import run_browser
        run_browser(html,chromium,d)
    print("PASS Runtime 0.39 native DIR glob and MORE on 84/256 files, original images immutable, previous ATX2, MODE, editor BASIC/GUI APP paths")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("kit",type=Path);a.add_argument("sdk",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.kit,x.sdk,x.chromium)
