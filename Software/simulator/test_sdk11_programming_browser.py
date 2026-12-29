#!/usr/bin/env python3
"""Real offline Chromium user path: type, save copy, remount, run BASIC;
crosscompile the included C/Python/Jack sources and execute in same guest."""
import argparse,sys,tempfile,zipfile,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools"),str(ROOT/"Software/tools")]
from build_sdk_boot_payload import read_sdk
from atlasfs import parse_image,build_image

SDK_SHA="7b8aad32c1f279b16b81ee1f4c47e8bcaa988f53681b19113b60c6b22a14c435"
SOURCE='PRINT "HELLO ATLAS16"\nFOR A=1 TO 3\n  PRINT A*2\nNEXT A\nEXIT A\n'
def verify_sdk(sdk,root):
    _,_,disk,info=read_sdk(sdk,SDK_SHA)
    assert info["profile"]=="Atlas-Native-App-SDK-0.11"
    with zipfile.ZipFile(sdk) as z:
        prefix=info["profile"]+"/"
        for name in z.namelist():
            rel=name[len(prefix):]
            if rel.startswith(("sdk/","examples/")) or rel=="Atlas16-Native-Editor-Runtime-0.17.html":
                path=root/rel;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(z.read(name))
    return disk

def run(root,chromium,disk):
    files={e.name:e.data for e in parse_image(disk).entries}
    html=root/"Atlas16-Native-Editor-Runtime-0.17.html"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":1920,"height":1080},accept_downloads=True)
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(html.resolve().as_uri())
        def ready_boot():
            page.locator("#run").click()
            page.wait_for_function("cpu.textValid && cpu.mem[155]===1",timeout=60000)
        def send(s):
            page.locator("#command").fill(s);page.locator("#send").click()
        def cmd(s,status):
            old=page.evaluate("cpu.mem[187]");send(s)
            page.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            got=page.evaluate("cpu.mem[188]");assert got==status,(s,got)
        def doc():
            return page.evaluate("nativeDocumentSnapshot().text")
        def app_ready():
            page.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        def key(k):
            old=page.evaluate("cpu.mem[2806]");page.locator("#screen").focus();page.keyboard.press(k)
            page.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        def typed(s):
            for c in s:key("Space" if c==" " else c)
            key("Enter")
        def close_app():
            old=page.evaluate("cpu.mem[187]");page.locator("#screen").focus();page.keyboard.press("Escape")
            page.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
        def dl(id,name):
            with page.expect_download(timeout=60000) as ev:page.locator(id).click()
            d=ev.value;d.save_as(root/name);return d.suggested_filename
        def remount(path):
            page.locator("#disk").set_input_files(str(path))
            page.wait_for_function("name=>document.getElementById('diskname').textContent.startsWith(name)&&!running",arg=path.name,timeout=60000)
            ready_boot();cmd("MOUNT",6)
        def screen():
            return page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)).trimEnd())")
        ready_boot();cmd("MOUNT",6);cmd("FONT ATLAS.FNT",70)
        send("NEW USER.BAS");app_ready()
        assert page.evaluate("cpu.mem[9915]") == 1
        typed('PRINT "HELLO ATLAS16"')
        typed("FOR A=1 TO 3")
        assert doc()=='PRINT "HELLO ATLAS16"\nFOR A=1 TO 3\n  '
        typed("PRINT A*2");typed("NEXT A");typed("EXIT A")
        assert doc()==SOURCE
        key("F1");assert page.evaluate("cpu.graphics") and doc()==SOURCE
        key("ArrowLeft");key("ArrowRight");assert doc()==SOURCE
        assert dl("#exportEditor","native.bas")=="atlas-edit.bas"
        page.locator("#editorImageName").fill("USER.BAS")
        assert dl("#copyEditorImage","native.img")=="atlas-edited.img"
        assert (root/"native.bas").read_bytes()==SOURCE.encode()
        files["USER.BAS"]=SOURCE.encode()
        native_image=(root/"native.img").read_bytes()
        assert native_image==build_image(files)
        assert page.evaluate("Array.from(cpu.disk)")==list(disk)
        close_app();remount(root/"native.img")
        cmd("BASIC USER.BAS",73)
        assert page.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,3,4,0]
        rows=screen();i=rows.index("HELLO ATLAS16")
        assert rows[i:i+5]==["HELLO ATLAS16","2","4","6","BASIC OK 3"]
        assert page.evaluate("Array.from(cpu.disk)")==list(native_image)
        print("PASS real browser native BASIC type/indent/F1/keys/copy/chooser/remount/RUN",flush=True)
        for lang,ext,name in [("c","c","OWNC.ATX"),("python","py","OWNPY.ATX"),("jack","jack","OWNJACK.ATX")]:
            out=root/name
            subprocess.run([sys.executable,str(root/"sdk"/f"atlas_{lang}.py"),str(root/"examples"/f"LOOPDEMO.{ext}"),str(out)],check=True)
            files[name]=out.read_bytes()
        cross=root/"cross.img";cross.write_bytes(build_image(files))
        remount(cross)
        for name in ("OWNC.ATX","OWNPY.ATX","OWNJACK.ATX"):
            cmd("RUN "+name,19)
            assert page.evaluate("cpu.mem[9218]")==42,(name,screen())
            assert "12345" in screen(),(name,screen())
        assert page.evaluate("Array.from(cpu.disk)")==list(cross.read_bytes())
        assert page.evaluate("cpu.unmodeledWrites===0 && cpu.unmodeledReads===0")
        assert not errors and not external,(errors,external)
        print("PASS exact SDK C/Python/Jack crosscompiler guest programs, result 42 each, no writes/network/errors",flush=True)
        browser.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sdk",type=Path);p.add_argument("--chromium",type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);disk=verify_sdk(a.sdk,root);run(root,a.chromium,disk)
if __name__=="__main__":main()
