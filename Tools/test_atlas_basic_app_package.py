"""Test real extracted SDK 0.3: edit BASIC, export, compile, load, native execute."""
from argparse import ArgumentParser
from pathlib import Path
import tempfile,hashlib,zipfile,subprocess,sys
from playwright.sync_api import sync_playwright
def main():
    p=ArgumentParser();p.add_argument("zip",type=Path);p.add_argument("--chromium",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        with zipfile.ZipFile(a.zip) as z:
            assert z.testzip() is None
            assert all(n.startswith("Atlas-BASIC-App-SDK-0.3/") and ".." not in Path(n).parts for n in z.namelist())
            z.extractall(d)
        root=d/"Atlas-BASIC-App-SDK-0.3"
        for row in (root/"SHA256SUMS.txt").read_text().splitlines():
            sha,name=row.split("  ",1);assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
        for stem in ("COUNTER","BUFFER","ARITH"):
            out=root/(stem+"-REBUILD.ATX3")
            subprocess.run([sys.executable,str(root/"sdk/atlas_basic.py"),"--app",str(root/"examples"/(stem+".BAS")),str(out)],check=True)
            assert out.read_bytes()==(root/"programs"/(stem+".ATX3")).read_bytes()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
            page=b.new_page(viewport={"width":1500,"height":960});errors=[];network=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto((root/"AtlasEdit-Programming-Preview.html").as_uri())
            page.locator("#filename").fill("MEINPROG.BAS");page.locator("#screen").focus()
            for line in ["APP BOTH","DIM X","ON START","X=7","ENDON","DRAW TEXT","LABEL 0,0,X","ENDDRAW","DRAW GUI","LABEL 12,12,X","ENDDRAW"]:
                page.keyboard.type(line);page.keyboard.press("Enter")
            src=page.evaluate("atlasEditState().frame.view.text")
            assert "  X=7" in src and "\nENDON\n" in src and "\nENDDRAW\n" in src
            with page.expect_download() as dl:page.locator("#export").click()
            assert dl.value.suggested_filename=="MEINPROG.BAS";dl.value.save_as(root/"MEINPROG.BAS")
            assert (root/"MEINPROG.BAS").read_text()==src
            output=root/"MEINPROG.ATX3"
            cmd=[sys.executable,str(root/"sdk/atlas_basic.py"),"--app",str(root/"MEINPROG.BAS"),str(output)]
            subprocess.run(cmd,check=True)
            old=output.read_bytes();assert subprocess.run(cmd,capture_output=True).returncode==2 and output.read_bytes()==old
            page.goto((root/"AtlasApp-Runtime.html").as_uri())
            page.locator("#file").set_input_files(str(output));page.wait_for_function("atlasAppState().name==='MEINPROG.ATX3'")
            assert page.evaluate("atlasAppState().frame.labels[0].text")=="7"
            page.locator("#gui").click();assert page.evaluate("atlasAppState().frame.labels[0].text")=="7"
            assert not errors and not network,(errors,network)
            b.close()
    print("PASS extracted SDK, SHA256, example rebuilds and actual source edit/export/compile/native app load TEXT/GUI")
if __name__=="__main__":main()
