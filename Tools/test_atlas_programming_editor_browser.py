"""Native editor programming preview: file type, config, colors, indent, focus."""
from argparse import ArgumentParser
from pathlib import Path
import tempfile,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=ArgumentParser();p.add_argument("html",type=Path);p.add_argument("--chromium",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);source=d/"Test.PY";source.write_text("if x:\n    print(x)\n",encoding="ascii")
        bad=d/"big.BAS";bad.write_text("x"*1025)
        config=json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text())
        config["languages"][0]["extensions"].append(".foo")
        config["languages"][0]["words"]["keyword"].append("CUSTOM")
        setup=d/"setup.json";setup.write_text(json.dumps(config))
        invalid=d/"invalid.json";invalid.write_text('{"version":99}')
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
            page=b.new_page(viewport={"width":1500,"height":960})
            errors=[];network=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto(a.html.resolve().as_uri())
            def state():return page.evaluate("atlasEditState()")
            def doc():return state()["frame"]["view"]["text"]
            assert state()["language"]=="basic"
            page.keyboard.type("APP BOTH");page.keyboard.press("Enter");page.keyboard.type("DRAW TEXT");page.keyboard.press("Enter")
            assert doc()=="APP BOTH\nDRAW TEXT\n  "
            page.keyboard.type("IF X THEN");page.keyboard.press("Enter");page.keyboard.type('LABEL 0,0,"END IF"');page.keyboard.press("Enter")
            assert doc().endswith('    LABEL 0,0,"END IF"\n    ')
            page.keyboard.type("ENDIF");page.keyboard.press("Enter")
            assert doc().endswith('  ENDIF\n  ')
            page.keyboard.type("ENDDRAW");page.keyboard.press("Enter")
            assert doc().endswith('\nENDDRAW\n')
            s=state();assert s["highlight"][0]=="keyword" and s["highlight"][doc().index('"END IF"')]=="string"
            page.locator("#gui").click();assert state()["frame"]["view"]["text"]==s["frame"]["view"]["text"]
            page.locator("#source").set_input_files(str(source));page.wait_for_function("atlasEditState().filename==='Test.PY'")
            assert state()["language"]=="python" and doc()=="if x:\n    print(x)\n"
            page.keyboard.type("if y:");page.keyboard.press("Enter");assert doc().endswith("if y:\n    ")
            page.keyboard.type("else:");page.keyboard.press("Enter");assert doc().endswith("\nelse:\n    ")
            page.locator("#source").set_input_files(str(bad));page.wait_for_function("document.querySelector('#error').textContent.includes('1024')")
            assert state()["filename"]=="Test.PY"
            page.locator("#setup_file").set_input_files(str(setup));page.wait_for_function("document.querySelector('#setup_status').textContent.includes('setup.json')")
            page.locator("#filename").fill("Test.foo");assert state()["language"]=="basic"
            page.locator("#new").click();page.keyboard.type("CUSTOM");assert state()["highlight"]==["keyword"]*6
            page.locator("#setup_file").set_input_files(str(invalid));page.wait_for_function("document.querySelector('#error').textContent.includes('Setup')")
            assert state()["language"]=="basic"
            with page.expect_download() as dl:page.locator("#export").click()
            assert dl.value.suggested_filename=="Test.foo" and dl.value.path().read_bytes()==b"CUSTOM"
            page.evaluate("document.body.tabIndex=-1;document.body.focus();window.scrollTo(0,0)")
            before=state()["frame"]["view"]["caret"];page.keyboard.press("ArrowLeft")
            assert state()["frame"]["view"]["caret"]==before-1 and page.evaluate("window.scrollY")==0
            assert not errors and not network,(errors,network)
            b.close()
    print("PASS native editor programming preview: file type, config import, highlighting, automatic BASIC/Python indentation, mode, export and focus")
if __name__=="__main__":main()
