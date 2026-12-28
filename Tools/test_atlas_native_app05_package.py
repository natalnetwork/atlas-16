"""Reopen extracted SDK 0.5; own BASIC source and app on same mounted image."""
from pathlib import Path
import argparse,zipfile,tempfile,subprocess,hashlib,sys
from playwright.sync_api import sync_playwright
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("zip",type=Path);p.add_argument("--chromium",required=True,type=Path);p.add_argument("--patch",action="store_true");a=p.parse_args()
    version="0.5.1" if a.patch else "0.5";runtime="0.11.1" if a.patch else "0.11"
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)
        with zipfile.ZipFile(a.zip) as z:
            assert z.testzip() is None
            for n in z.namelist():assert n.startswith(f"Atlas-Native-App-SDK-{version}/") and ".." not in Path(n).parts
            z.extractall(target)
        d=target/f"Atlas-Native-App-SDK-{version}"
        for line in (d/"SHA256SUMS.txt").read_text().splitlines():
            sha,n=line.split("  ",1);assert hashlib.sha256((d/n).read_bytes()).hexdigest()==sha
        source=d/"MEINPROG.BAS"
        source.write_text('APP BOTH\nDRAW TEXT\n  LABEL 0, 0, "Hallo Atlas16"\nENDDRAW\nDRAW GUI\n  LABEL 12, 12, "Hallo Atlas16"\nENDDRAW\n')
        native=d/"MEIN.BAS";native.write_text(("\n"*200 if a.patch else "")+"A=0\nWHILE A<3\nPRINT A*2\nA=A+1\nWEND\nEXIT 7\n")
        subprocess.run([sys.executable,"sdk/atlas_basic.py","--app","MEINPROG.BAS","MEINPROG.ATX3"],cwd=d,check=True)
        args=[sys.executable,"sdk/atlasfs.py","pack","MEIN.IMG","MEIN.BAS=MEIN.BAS","MEINPROG.ATX=MEINPROG.ATX3","ATLAS.FNT=ATLAS.FNT"]
        subprocess.run(args,cwd=d,check=True)
        before=(d/"MEIN.IMG").read_bytes()
        assert subprocess.run(args,cwd=d,capture_output=True).returncode!=0 and (d/"MEIN.IMG").read_bytes()==before
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1920,"height":1080})
            errors=[];external=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto((d/f"Atlas16-Native-App-Runtime-{runtime}.html").as_uri())
            page.locator("#run").click();page.wait_for_function("cpu.textValid&&cpu.mem[155]===1")
            def cmd(s,status):
                old=page.evaluate("cpu.mem[187]");page.locator("#command").fill(s);page.locator("#send").click()
                page.wait_for_function("([old,status])=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.mem[188]===status&&!cpu.textPending&&!cpu.mem[13619]",arg=[old,status],timeout=60000)
            cmd("MOUNT",6);cmd("BASIC COUNT.BAS",73);cmd("BASIC BAD.BAS",74)
            cmd("BEEP",49);cmd("CLR",58);cmd("PUTHEX 002A",56);cmd("LIST 0",57);cmd("PUTHEX 8000",54)
            assert page.evaluate("cpu.mem[14200]===42&&cpu.mem[14140]===1")
            page.locator("#disk").set_input_files(str(d/"MEIN.IMG"))
            page.wait_for_function("document.getElementById('diskname').textContent.includes('MEIN.IMG')&&cpu.cycles===0")
            page.locator("#run").click();page.wait_for_function("cpu.textValid&&cpu.mem[155]===1")
            cmd("MOUNT",6)
            if a.patch:
                cmd("FONT ATLAS.FNT",70);cmd("DIR",16)
                cache=page.evaluate("Array.from(cpu.mem.slice(6912,9216))")
                font=page.evaluate("[cpu.mem[3000],cpu.mem[3001],cpu.mem[3034],cpu.mem[3035]]")
            row=page.evaluate("cpu.mem[13605]");cmd("BASIC MEIN.BAS",73)
            assert page.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,7,3,0]
            text=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
            assert [r.rstrip() for r in text[row+1:row+6]]==["0","2","4","BASIC OK 7","ATLAS>"],text[row:row+6]
            if a.patch:
                assert page.evaluate("Array.from(cpu.mem.slice(6912,9216))")==cache
                assert page.evaluate("[cpu.mem[3000],cpu.mem[3001],cpu.mem[3034],cpu.mem[3035]]")==font
                cmd("DIR",16)
                names=page.evaluate("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255))).join(' ')")
                assert "MEIN.BAS" in names and "MEINPROG.ATX" in names and "ATLAS.FNT" in names,names
            else:cmd("FONT ATLAS.FNT",70)
            page.locator("#command").fill("RUNGUI MEINPROG.ATX");page.locator("#send").click()
            page.wait_for_function("cpu.mem[155]===14&&cpu.graphics",timeout=60000)
            page.locator("#screen").focus();page.keyboard.press("F1")
            page.wait_for_function("cpu.mem[155]===14&&!cpu.graphics&&!cpu.textPending",timeout=60000)
            assert page.evaluate("String.fromCharCode(...cpu.textFront.slice(0,13).map(w=>w&255))")== "Hallo Atlas16"
            page.keyboard.press("Escape");page.wait_for_function("cpu.mem[155]===1&&cpu.mem[188]===69&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
            assert not errors and not external and page.evaluate("cpu.unmodeledReads===0&&cpu.unmodeledWrites===0")
            browser.close()
    print(f"PASS extracted native SDK {version}, all digests, own uncompiled numeric BASIC source and compiled BOTH app in same custom image, native BASIC output/return, FONT/RUNGUI/F1/ESC, BEEP/monitor, no external traffic/overwrite")
if __name__=="__main__":main()
