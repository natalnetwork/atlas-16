"""Offline user-visible interaction checks for VID1a."""
from pathlib import Path
import tempfile,sys
from playwright.sync_api import sync_playwright
from build_visual_trace_demo import build
def main(chromium,shot=None):
 with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/"trace.html"; build(path)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chromium,args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":1280,"height":900})
        errors=[];web=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("request",lambda r: web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(path.as_uri())
        assert page.locator("#registers").inner_text().endswith("Retirements 0")
        page.click("#trigger");assert "PC 3" in page.locator("#status").inner_text() and "Retirements 3" in page.locator("#registers").inner_text()
        assert "D=D+A" in page.locator(".current").inner_text()
        page.click("#step");assert "D 0x0008" in page.locator("#registers").inner_text() and page.locator("#out").inner_text()=="0x0008"
        assert "Kein Speicherzugriff" in page.locator("#io").inner_text()
        if shot:page.screenshot(path=shot)
        page.click("#step");page.click("#step")
        assert "RAM[20] = 8" in page.locator("#mem").inner_text() and "WRITE 0x0014 = 8" in page.locator("#io").inner_text()
        assert page.locator("#bus").evaluate("e=>e.classList.contains('hot')")
        page.click("#zoom");assert not page.locator("#details").is_visible()
        page.click("#zoom");assert page.locator("#details").is_visible()
        page.click("#reset");assert "RAM[20] = 0" in page.locator("#mem").inner_text()
        assert not errors and not web,(errors,web)
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
    print("PASS offline Chromium trigger, instruction, true RAM write, detail, reset, mobile layout")
if __name__=="__main__":main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None)
