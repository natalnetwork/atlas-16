#!/usr/bin/env python3
"""Exercise real ATX3 guest bytecode and both browser reference presentations."""
from argparse import ArgumentParser
from pathlib import Path
from playwright.sync_api import sync_playwright
def main():
    p=ArgumentParser(description=__doc__);p.add_argument("html",type=Path);p.add_argument("--chromium",type=Path,required=True);p.add_argument("--screenshots",type=Path);a=p.parse_args()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
        page=b.new_page(viewport={"width":1600,"height":1000},device_scale_factor=1)
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(a.html.resolve().as_uri())
        def view():return page.evaluate("atlasEditState().frame.view")
        assert view()=={"text":"","caret":0}
        page.locator("#screen").focus()
        page.keyboard.type("Hallo Atlas16");page.keyboard.press("Enter");page.keyboard.type("Ein Dokument, zwei Modi.")
        original=view();assert original["text"]=="Hallo Atlas16\nEin Dokument, zwei Modi."
        page.locator("#gui").click();assert view()==original and page.evaluate("atlasEditState().frame.mode")==2
        if a.screenshots:
            a.screenshots.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(a.screenshots/"atlas-edit-gui.png"))
        # Hit-test actual generic frame widget, not a hardcoded editor action.
        box=page.locator("#screen").bounding_box()
        button=page.evaluate("atlasEditState().frame.buttons[0]")
        page.mouse.click(box["x"]+(button["x"]+button["w"]/2)*box["width"]/854,box["y"]+(button["y"]+button["h"]/2)*box["height"]/480)
        assert view()["caret"]==0
        page.keyboard.type(">");
        page.locator("#text").click();assert view()["text"]==">"+original["text"] and view()["caret"]==1
        page.keyboard.press("Backspace");assert view()["text"]==original["text"]
        page.keyboard.press("End");assert view()["caret"]==len(original["text"])
        if a.screenshots:page.screenshot(path=str(a.screenshots/"atlas-edit-text.png"))
        # Reproduce focus on the document (outside canvas) and ensure
        # arrow-key navigation does not scroll the page or lose the app.
        page.evaluate("document.body.tabIndex=-1;document.body.focus();window.scrollTo(0,0)")
        before_scroll=page.evaluate("window.scrollY")
        page.keyboard.press("ArrowUp")
        assert view()["caret"]==len("Hallo Atlas16")
        assert page.evaluate("window.scrollY")==before_scroll and page.evaluate("document.activeElement.id")=="screen"
        page.keyboard.press("ArrowDown");assert view()==original
        page.keyboard.press("ArrowLeft");assert view()["caret"]==len(original["text"])-1
        page.keyboard.press("ArrowRight");assert view()==original
        page.locator("#gui").click()
        page.evaluate("document.body.focus()")
        page.keyboard.press("ArrowUp");assert view()["caret"]==len("Hallo Atlas16")
        page.keyboard.press("ArrowDown");assert view()==original
        # Explicit one-mode apps show unavailable frontend without reloading the document.
        page.locator("#profile").select_option("gui");assert view()==original
        page.locator("#new").click();assert page.locator("#text").is_disabled() and page.evaluate("atlasEditState().frame.mode")==2
        page.keyboard.type("GUI only");assert view()["text"]=="GUI only"
        page.locator("#profile").select_option("text");page.locator("#new").click()
        assert page.locator("#gui").is_disabled() and page.evaluate("atlasEditState().frame.mode")==1
        page.keyboard.type("TEXT only");assert view()["text"]=="TEXT only"
        # Host export is clearly labeled, not AtlasFS.
        with page.expect_download() as dl:page.locator("#export").click()
        assert dl.value.path().read_bytes()==b"TEXT only"
        assert not errors and not external,(errors,external)
        b.close()
    print("PASS dual-profile ATX3 preview: same document/caret TEXT↔GUI, widget action, editing, restricted profiles, host TXT export; offline")
if __name__=="__main__":main()
