"""Use actual machine-code ATX3 runner to load compiled BASIC apps offline."""
from argparse import ArgumentParser
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic_app import compile_app
def main():
    p=ArgumentParser();p.add_argument("html",type=Path);p.add_argument("--chromium",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);custom=d/"custom.ATX3"
        custom.write_bytes(compile_app('APP GUI\nDRAW GUI\nLABEL 0,0,"Custom compiled source"\nBUTTON 10,20,90,25,7,"Click"\nENDDRAW'))
        empty=d/"empty.ATX3";empty.write_bytes(compile_app("APP TEXT\nDRAW TEXT\nENDDRAW"))
        bad=d/"bad.ATX3";bad.write_bytes(b"bad")
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
            page=b.new_page(viewport={"width":1500,"height":960})
            errors=[];network=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto(a.html.resolve().as_uri())
            def frame():return page.evaluate("atlasAppState().frame")
            assert frame()["labels"][-1]["text"]=="0"
            page.evaluate("document.body.tabIndex=-1;document.body.focus();window.scrollTo(0,0)")
            page.keyboard.type("+");assert frame()["labels"][-1]["text"]=="1"
            page.locator("#gui").click();assert frame()["mode"]==2 and frame()["labels"][-1]["text"]=="1"
            def click_button(index):
                c=frame()["buttons"][index];r=page.locator("#screen").bounding_box()
                page.mouse.click(r["x"]+(c["x"]+c["w"]/2)*r["width"]/854,r["y"]+(c["y"]+c["h"]/2)*r["height"]/480)
            click_button(0);assert frame()["labels"][-1]["text"]=="2"
            click_button(1);assert frame()["labels"][-1]["text"]=="1"
            page.locator("#text").click();assert frame()["labels"][-1]["text"]=="1"
            page.locator("#example").select_option("BUFFER");page.locator("#load_example").click()
            assert frame()["view"]["text"]=="ABCD"
            page.keyboard.type("Z");assert frame()["view"]["text"]=="AZCD"
            page.locator("#gui").click();assert frame()["view"]["text"]=="AZCD"
            page.locator("#file").set_input_files(str(custom));page.wait_for_function("atlasAppState().name==='custom.ATX3'")
            assert frame()["labels"][0]["text"]=="Custom compiled source" and page.locator("#text").is_disabled()
            click_button(0);assert frame()["labels"][0]["text"]=="Custom compiled source"
            page.locator("#file").set_input_files(str(bad));page.wait_for_function("document.querySelector('#error').textContent.includes('APP_FORMAT')")
            assert frame()["labels"][0]["text"]=="Custom compiled source"
            page.locator("#file").set_input_files(str(empty));page.wait_for_function("atlasAppState().name==='empty.ATX3'")
            assert frame()["labels"]==[] and frame()["view"] is None and page.locator("#gui").is_disabled()
            assert not errors and not network,(errors,network)
            b.close()
    print("PASS offline BASIC app runner: native counter, buffer, custom compiled file, empty frame, validation, profiles, widget and focus")
if __name__=="__main__":main()
