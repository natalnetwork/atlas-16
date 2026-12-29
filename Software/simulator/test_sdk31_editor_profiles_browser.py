#!/usr/bin/env python3
"""Actual Chromium editor filename profiles, colors, indent and editable setup."""
import argparse,hashlib,json,sys,tempfile,zipfile,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools"),str(ROOT/"Software/tools")]
from atlasfs import build_image,parse_image
SDK_SHA="a4c177d90e31fccc949c9f5b18c3269b89e467c8020cd581b7c036c16daf27c2"

def run(root,chromium,disk):
    html=root/"Atlas16-Desktop-Runtime-0.37.html"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=browser.new_page(viewport={"width":1920,"height":1080})
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        def send(s):
            p.locator("#command").fill(s);p.locator("#send").click()
        def cmd(s,status):
            old=p.evaluate("cpu.mem[187]");send(s)
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
            assert p.evaluate("cpu.mem[188]")==status
        def boot():
            p.locator("#run").click();p.wait_for_function("cpu.textValid&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
            cmd("MOUNT",6);cmd("FONT ATLAS.FNT",70)
        def app(name,profile):
            send("NEW "+name)
            p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
            assert p.evaluate("cpu.mem[9915]")==profile
        def key(k):
            old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press(k)
            p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        def type_line(s):
            for c in s:key("Space" if c==" " else c)
            key("Enter")
        def text():return p.evaluate("nativeDocumentSnapshot().text")
        def fg(col):return p.evaluate("c=>(cpu.textFront[2*106+c]>>8)&15",col)
        def close():
            old=p.evaluate("cpu.mem[187]");p.locator("#screen").focus();p.keyboard.press("Escape")
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",arg=old,timeout=60000)
        boot()
        for name,profile,line,indent,plain_column in [
            ("TEST.BAS",1,"IF A=1 THEN",2,3),("TEST.PY",2,"if n:",4,3),
            ("TEST.C",3,"int main(){",4,3),("TEST.JACK",4,"class Main {",4,5),
            ("TEST.ASM",5,"D=M // note",0,4)
        ]:
            app(name,profile);type_line(line)
            assert text()==line+"\n"+" "*indent,(name,text())
            assert fg(0)!=fg(plain_column),(name,fg(0),fg(plain_column))
            if profile in (3,4):
                type_line("}")
                assert text()==line+"\n}\n",(name,text())
            key("F1");assert p.evaluate("cpu.graphics") and text().startswith(line+"\n")
            key("F1");assert not p.evaluate("cpu.graphics")
            close();print("PASS native profile",name,flush=True)
        app("CUSTOM.C",3);type_line("customword x")
        assert fg(0)==fg(11),"unconfigured identifier should be plain"
        close()
        setup=json.loads((root/"atlas_edit_languages.json").read_text())
        profile=next(x for x in setup["languages"] if x["id"]=="c")
        profile["words"]["keyword"].append("customword");profile["indent"]["size"]=2
        custom=root/"custom.json";custom.write_text(json.dumps(setup))
        compiled=root/"custom-setup"
        subprocess.run([sys.executable,str(root/"editor-tools/atlas_editor_setup_pack.py"),str(custom),str(compiled),"--resident"],check=True)
        files={e.name:e.data for e in parse_image(disk).entries}
        files.update({f.name:f.read_bytes() for f in compiled.iterdir()})
        img=root/"custom.img";img.write_bytes(build_image(files))
        p.locator("#disk").set_input_files(str(img))
        p.wait_for_function("document.getElementById('diskname').textContent.startsWith('custom.img')&&!running",timeout=60000)
        boot()
        app("CUSTOM.C",3);type_line("customword x")
        assert fg(0)!=fg(11),"new JSON keyword must be highlighted by resident guest"
        type_line("int main(){")
        assert text()=="customword x\nint main(){\n  "
        close()
        assert p.evaluate("Array.from(cpu.disk)")==list(img.read_bytes())
        assert not errors and not web,(errors,web)
        assert p.evaluate("cpu.unmodeledWrites===0 && cpu.unmodeledReads===0")
        print("PASS customized JSON keyword and indentation size compiled into native resident resources, exact original and custom image immutable (SDK31)",flush=True)
        browser.close()

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("sdk",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args()
    assert hashlib.sha256(x.sdk.read_bytes()).hexdigest()==SDK_SHA
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(x.sdk) as z:
        root=Path(d);prefix="Atlas-Native-App-SDK-0.31/"
        disk=z.read(prefix+"APPS31.IMG")
        for name in z.namelist():
            assert name.startswith(prefix)
            rel=name[len(prefix):];assert rel and not rel.startswith("/") and ".." not in rel.split("/")
            if rel.startswith("editor-tools/") or rel in ("Atlas16-Desktop-Runtime-0.37.html","atlas_edit_languages.json"):
                path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
        run(root,x.chromium,disk)
if __name__=="__main__":main()
