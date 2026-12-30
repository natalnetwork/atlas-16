"""Test the exact extracted C kit with its unchanged SDK32 native runtime."""
import argparse,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'Tools'),str(ROOT/'Software/sdk'),str(ROOT/'Software/tools')]
from package_atlas_c03 import kit_profile,RUNTIME_NAME,DEFAULT_RUNTIME_NAME,embed_c05_runtime,embed_runtime,SDK_SHA,DISK_SHA,sha
from atlasfs import parse_image
from atlas_c import compile_source
def run(kit,source_sdk,chromium,*,m11b=False,m11c=False,default_c05=False,m11d=False,m11e=False,m11f=False,m11g=False,m11h=False,core_only=False):
    if m11h:m11g=True
    if m11g:m11f=True
    if m11f:m11e=True
    if m11e:m11d=True
    if m11d:m11c=True
    PREFIX,disk_name,EXPECTED=kit_profile(m11b,m11c,m11d,m11e,m11f,m11g,m11h)
    runtime_name=DEFAULT_RUNTIME_NAME if default_c05 or m11d else RUNTIME_NAME
    if default_c05:PREFIX="Atlas-C-0.5-R2/"
    assert sha(source_sdk.read_bytes())==SDK_SHA
    with zipfile.ZipFile(source_sdk) as z:
        orig=z.read("Atlas-Native-App-SDK-0.32/"+RUNTIME_NAME)
        before=z.read("Atlas-Native-App-SDK-0.32/APPS32.IMG")
    assert sha(before)==DISK_SHA
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        with zipfile.ZipFile(kit) as z:
            entries={i.filename[len(PREFIX):]:z.read(i) for i in z.infolist()}
            assert all(i.filename.startswith(PREFIX) for i in z.infolist())
            assert len(entries)==len(z.infolist()) and z.testzip() is None
            for line in entries["SHA256SUMS.txt"].decode().splitlines():
                digest,n=line.split("  ",1);assert sha(entries[n])==digest
        disk=entries[disk_name]
        assert entries[runtime_name]==(embed_c05_runtime(orig,before,disk) if default_c05 else embed_runtime(orig,before,disk,disk_name) if m11d else orig)
        original={e.name:e.data for e in parse_image(before).entries}
        actual={e.name:e.data for e in parse_image(disk).entries}
        for name in EXPECTED:
            assert actual.pop(name+".C")==entries["examples/"+name+".c"]
            assert actual.pop(name+".ATX")==compile_source(entries["examples/"+name+".c"].decode(),shared_calls=m11g and name=="CSHARE",fast_shared_calls=m11h and name=="CFAST")
        assert actual==original
        for name,val in entries.items():
            if name.startswith(("sdk/","examples/")):
                path=d/name;path.parent.mkdir(exist_ok=True);path.write_bytes(val)
        html=d/runtime_name;html.write_bytes(entries[runtime_name]);img=d/disk_name;img.write_bytes(disk)
        # Reproduce the exact copy/compile workflow documented in the kit,
        # using the extracted tools, not the repo originals.
        edited=d/"OWN.c";edited.write_text('#include "atlasos.h"\nint main(void){atlasos_print_text("Own C program!\\n");return 7;}\n')
        if m11b:edited.write_text('#include "atlasos.h"\nint main(void){atlasos_print_text("Own C program!\\n");return ((3*5)<<3)>> 2;}\n')
        if m11c:edited.write_text('#include "atlasos.h"\nint main(void){atlasos_print_text("Own C program!\\n");return (100/7)*2+(100%7); }\n')
        if m11d:edited.write_text('#include "atlasos.h"\nint main(void){int a[3]={10,20,30}; int i=1; a[i]+=a[0]; atlasos_print_text("Own C program!\\n");return a[i];}\n')
        if m11e:edited.write_text('#include "atlasos.h"\nint plus(int x,int y){return x+y;} int main(void){atlasos_print_text("Own C program!\\n");return plus(plus(10,10),10);}\n')
        if m11f:edited.write_text('#include "atlasos.h"\nint f(int x){if(x>10){return 20;}else{return 10;}} int main(void){atlasos_print_text("Own C program!\\n");return f(17)+f(0);}\n')
        own=d/"OWN.ATX";copy=d/"OWN.IMG"
        command=[sys.executable,str(d/"sdk/atlas_c.py"),str(edited),str(own)]
        if m11h:command.append("--fast-shared-calls")
        elif m11g:command.append("--shared-calls")
        subprocess.run(command,check=True,capture_output=True)
        want=compile_source(edited.read_text(),shared_calls=m11g and not m11h,fast_shared_calls=m11h);assert own.read_bytes()==want
        assert subprocess.run(command,capture_output=True).returncode==2 and own.read_bytes()==want
        image_command=[sys.executable,str(d/"sdk/atlasfs.py"),"copy",str(img),str(copy),"OWN.ATX="+str(own)]
        fault_entries={}
        if m11c:
            fault=d/"ZERO.c";fault.write_text('#include "atlasos.h"\nint main(void){int z=0;atlasos_print_text("HIDDEN-ZERO");return 42/z;}\n')
            if m11d:fault.write_text('#include "atlasos.h"\nint main(void){int a[2]={1,2}; int i=2; atlasos_print_text("HIDDEN-ZERO");return a[i];}\n')
            if m11e:fault.write_text('#include "atlasos.h"\nint f(int x){return 42/x;} int main(void){atlasos_print_text("HIDDEN-ZERO");return f(0);}\n')
            if m11f:fault.write_text('#include "atlasos.h"\nint f(int x){if(x){return 42;}return 42/x;} int main(void){atlasos_print_text("HIDDEN-ZERO");return f(0);}\n')
            fault_bin=d/"ZERO.ATX"
            subprocess.run([sys.executable,str(d/"sdk/atlas_c.py"),str(fault),str(fault_bin)]+(["--fast-shared-calls"] if m11h else ["--shared-calls"] if m11g else []),check=True,capture_output=True)
            fault_entries={"ZERO.ATX":fault_bin.read_bytes()}
            image_command.append("ZERO.ATX="+str(fault_bin))
        subprocess.run(image_command,check=True,capture_output=True)
        own_disk=copy.read_bytes()
        assert img.read_bytes()==disk
        assert subprocess.run(image_command,capture_output=True).returncode!=0 and copy.read_bytes()==own_disk
        assert {e.name:e.data for e in parse_image(own_disk).entries}=={e.name:e.data for e in parse_image(disk).entries}|{"OWN.ATX":want}|fault_entries
        if core_only:
            if not m11h:raise ValueError("core-only currently covers C10")
            expected=d/"core-expected.json"
            expected.write_text(json.dumps({"examples":[[name,v,list(o)] for name,(v,o) in EXPECTED.items()],
                "source":entries["examples/CFAST.c"].decode()}))
            subprocess.run(["node",str(ROOT/"Software/simulator/test_atlas_c10_sdk32_core.cjs"),
                            str(html),str(img),str(copy),str(expected)],check=True,timeout=240)
            return
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
            p=browser.new_page(viewport={'width':1920,'height':1080})
            errors=[];external=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
            p.route('http**',lambda r:r.abort())
            p.goto(html.as_uri())
            if not (default_c05 or m11d):p.locator('#disk').set_input_files(str(img))
            p.wait_for_function("name=>document.getElementById('diskname').textContent.startsWith(name)",arg=disk_name,timeout=60000)
            p.locator('#run').click()
            p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
            assert p.evaluate('Array.from(cpu.disk)')==list(disk)
            def screen():
                return p.evaluate('Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd())')
            for name,(value,expected) in EXPECTED.items():
                old=p.evaluate('cpu.mem[187]')
                p.locator('#command').fill("RUN "+name+".ATX");p.locator('#send').click()
                p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
                assert p.evaluate('cpu.mem[188]')==19 and p.evaluate('cpu.mem[9218]')==value,(name,screen())
                output=p.evaluate('Array.from(cpu.mem.slice(9408,9408+cpu.mem[9219]))')
                assert bytes(output)==expected,(name,bytes(output),screen())
                for line in expected.decode().splitlines():assert line in screen(),(name,line,screen())
                print(name,value,expected)
            if m11d:
                open_name="CFAST" if m11h else "CSHARE" if m11g else "CRETURN" if m11f else "CFUNC" if m11e else "CARRAY"
                p.locator('#command').fill("OPEN "+open_name+".C");p.locator('#send').click()
                p.wait_for_function('cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay',timeout=60000)
                snap=p.evaluate('nativeDocumentSnapshot()')
                source=entries["examples/"+open_name+".c"].decode()
                assert snap['text']==source,(snap,source)
                assert snap['filename'].lower().endswith('.c'),snap
                p.locator('#screen').focus();p.keyboard.press('Escape')
                p.wait_for_function('cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
                print("PASS OPEN", open_name+".C", "exact native editor source")
            assert p.evaluate('Array.from(cpu.disk)')==list(disk)
            p.locator('#disk').set_input_files(str(copy))
            p.wait_for_function("document.getElementById('diskname').textContent.startsWith('OWN.IMG')",timeout=60000)
            p.locator('#run').click()
            p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
            old=p.evaluate('cpu.mem[187]');p.locator('#command').fill("RUN OWN.ATX");p.locator('#send').click()
            p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
            assert p.evaluate('cpu.mem[188]')==19 and p.evaluate('cpu.mem[9218]')==(30 if (m11b or m11c) else 7) and "Own C program!" in screen()
            if m11c:
                old=p.evaluate('cpu.mem[187]');p.locator('#command').fill("RUN ZERO.ATX");p.locator('#send').click()
                p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
                assert p.evaluate('cpu.mem[188]')==21 and 'ATX STACK' in screen()
                assert p.evaluate('Array.from(cpu.mem.slice(9217,9221))')==[3,0,0,0] and not any('HIDDEN-ZERO' in line for line in screen())
                old=p.evaluate('cpu.mem[187]');p.locator('#command').fill("RUN CDIV.ATX");p.locator('#send').click()
                p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
                assert p.evaluate('cpu.mem[188]')==19 and p.evaluate('cpu.mem[9218]')==2
                print("PASS ZERO.ATX transactional fault and CDIV recovery")
            assert p.evaluate('Array.from(cpu.disk)')==list(own_disk) and img.read_bytes()==disk
            if default_c05 or m11d:
                p.locator('#demo').click()
                p.wait_for_function("name=>document.getElementById('diskname').textContent.startsWith(name)",arg=disk_name,timeout=60000)
                p.locator('#run').click()
                p.wait_for_function('cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]',timeout=60000)
                assert p.evaluate('Array.from(cpu.disk)')==list(disk)
                old=p.evaluate('cpu.mem[187]');p.locator('#command').fill("RUN CDIV.ATX");p.locator('#send').click()
                p.wait_for_function('old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
                assert p.evaluate('cpu.mem[188]')==19 and p.evaluate('cpu.mem[9218]')==2
                print("PASS automatic",disk_name,"boot and demo reset after explicit alternate disk")
            assert p.evaluate('cpu.unmodeledReads===0 && cpu.unmodeledWrites===0')
            assert not errors and not external,(errors,external)
            browser.close()
    print("PASS SDK32 runtime with exact "+disk_name+" default image:" if default_c05 or m11d else "PASS exact original SDK32 runtime:",len(EXPECTED),"native C ATX2 programs plus individually compiled OWN using packaged CLI and fresh image copy; exact result words/console; no changes to disk, no external network or JS errors")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("kit",type=Path);a.add_argument("sdk",type=Path);a.add_argument("--chromium",type=Path);a.add_argument("--core-only",action="store_true");a.add_argument("--m11b",action="store_true");a.add_argument("--m11c",action="store_true");a.add_argument("--default-c05",action="store_true");a.add_argument("--m11d",action="store_true");a.add_argument("--m11e",action="store_true");a.add_argument("--m11f",action="store_true");a.add_argument("--m11g",action="store_true");a.add_argument("--m11h",action="store_true");x=a.parse_args();
    if not x.core_only and x.chromium is None:a.error("--chromium required unless --core-only")
    run(x.kit,x.sdk,x.chromium,m11b=x.m11b,m11c=x.m11c,default_c05=x.default_c05,m11d=x.m11d,m11e=x.m11e,m11f=x.m11f,m11g=x.m11g,m11h=x.m11h,core_only=x.core_only)
