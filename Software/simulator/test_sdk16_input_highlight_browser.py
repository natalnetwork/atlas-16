"""INPUT keyword is configured, not baked in; actual editor framebuffer."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,chromium):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080})
        p.goto(html.resolve().as_uri());p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        p.locator("#command").fill("OPEN INPUT.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
        p.wait_for_function("!document.getElementById('testBasic').disabled",timeout=60000)
        cells=p.evaluate("Array.from(cpu.textFront)")
        for row in (3,4):
            words=cells[row*106:row*106+7]
            assert bytes(v&255 for v in words[:6])==b"INPUT "
            colors=[(v>>8)&15 for v in words[:5]]
            assert len(set(colors))==1 and colors[0]!=(words[6]>>8)&15,("INPUT keyword not highlighted",row,colors)
        assert not p.locator("#basicInputRow").is_visible(),"Inactive INPUT form should be hidden"
        b.close()
    print("PASS INPUT configured keyword actual resident TEXT renderer and inactive form hidden")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
