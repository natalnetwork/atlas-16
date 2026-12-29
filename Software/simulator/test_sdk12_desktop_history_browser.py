"""Real Chromium browser: native history, read-only host field recall,
actual desktop pointer clicks and verified automatically loaded font."""
import argparse, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(html,chromium,disk_name="APPS12.IMG"):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=browser.new_page(viewport={"width":1920,"height":1080},accept_downloads=True)
        errors=[];web=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:web.append(r.url) if r.url.startswith(("http:","https:")) else None)
        p.goto(html.resolve().as_uri())
        def ready():
            p.wait_for_function("cpu.mem[155]===1&&!cpu.mem[146]&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        def cmd(s,status):
            old=p.evaluate("cpu.mem[187]");p.locator("#command").fill(s);p.locator("#send").click()
            p.wait_for_function("old=>cpu.mem[187]===old+1",arg=old,timeout=60000);ready()
            assert p.evaluate("cpu.mem[188]")==status,(s,p.evaluate("cpu.mem[188]"))
        def screen_key(k):
            old=p.evaluate("cpu.mem[156]");p.locator("#screen").focus()
            p.keyboard.down(k);p.wait_for_function("old=>cpu.mem[156]!==old",arg=old,timeout=60000)
            p.keyboard.up(k);p.wait_for_function("cpu.mem[23]===0",timeout=60000);ready()
        p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.mem[14461]&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000);ready()
        assert p.evaluate("cpu.mem[14463]===0")
        assert p.locator("#atlasConfStatus").inner_text()=="Automount: "+disk_name
        print("PASS actual Chromium default boot automount and font",flush=True)
        # Invalid config must not reset or select an arbitrary host path.
        p.locator("#atlasConfFile").set_input_files({"name":"ATLAS.CONF","mimeType":"text/plain","buffer":b"DEFAULT_PARTITION=../other.img\nAUTO_MOUNT=1\n"})
        p.wait_for_function("document.getElementById('error').textContent.includes('ATLAS.CONF')",timeout=60000)
        assert p.evaluate("running&&cpu.mem[189]===1&&cpu.mem[3000]===1")
        assert p.locator("#atlasConfStatus").inner_text()=="Automount: "+disk_name
        p.locator("#atlasConfFile").set_input_files({"name":"ATLAS.CONF","mimeType":"text/plain","buffer":f"DEFAULT_PARTITION={disk_name}\nAUTO_MOUNT=0\n".encode()})
        p.wait_for_function("!running&&cpu.mem[189]===0&&cpu.mem[14463]===0",timeout=60000)
        assert p.locator("#atlasConfStatus").inner_text()=="Manuell: "+disk_name
        p.locator("#run").click();p.wait_for_function("cpu.textValid",timeout=60000);ready()
        assert p.evaluate("cpu.mem[189]===0&&cpu.mem[3000]===0")
        cmd("VERSION",2);cmd("HELP",1)
        p.locator("#command").fill("draft")
        p.locator("#command").press("ArrowUp");assert p.locator("#command").input_value()=="HELP"
        p.locator("#command").press("ArrowUp");assert p.locator("#command").input_value()=="VERSION"
        p.locator("#command").press("ArrowDown");p.locator("#command").press("ArrowDown")
        assert p.locator("#command").input_value()=="draft"
        assert p.evaluate("cpu.mem[157]")==0
        screen_key("ArrowUp")
        assert p.evaluate("String.fromCharCode(...cpu.mem.slice(160,160+cpu.mem[157]))")=="HELP"
        screen_key("ArrowDown");assert p.evaluate("cpu.mem[157]")==0
        cmd("DESKTOP",47)
        assert p.evaluate("cpu.graphics&&cpu.mem[14084]===1&&!cpu.mem[189]&&!cpu.mem[3000]")
        assert p.locator("#send").is_disabled()
        p.locator("#screen").screenshot(path=str(html.parent/"desktop.png"))
        def click(x,y):
            box=p.locator("#screen").bounding_box()
            xx=box["x"]+x*box["width"]/854;yy=box["y"]+y*box["height"]/480
            p.mouse.move(xx,yy);p.wait_for_timeout(120)
            p.mouse.down();p.wait_for_timeout(120);p.mouse.up()
        def app(profile):
            p.wait_for_function("cpu.mem[155]===14&&cpu.graphics&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
            assert p.evaluate("cpu.mem[9905]")==profile
            assert p.evaluate("cpu.mem[189]===1&&cpu.mem[3000]===1")
        def close():
            old=p.evaluate("cpu.mem[187]");p.locator("#screen").focus();p.keyboard.press("Escape")
            p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.graphics&&cpu.mem[14084]===1",arg=old,timeout=60000)
            assert p.evaluate("cpu.mem[188]")==47
        click(300,303);app(1);close()
        click(410,303);app(2)
        old=p.evaluate("cpu.mem[2806]");p.locator("#screen").focus();p.keyboard.press("A")
        p.wait_for_function("old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
        doc=p.evaluate("()=>{const a=cpu.page(208+cpu.mem[2806]);return [Array.from(a.slice(64,64+a[0])),a[1],cpu.mem[2806]]}")
        for x,name in [(370,"MONO.FNT"),(460,"SERIF.FNT"),(298,"ATLAS.FNT")]:
            old=p.evaluate("cpu.mem[3001]");click(x,40)
            p.wait_for_function("old=>cpu.mem[3001]!==old&&cpu.mem[155]===14&&!cpu.mem[14460]&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",arg=old,timeout=60000)
            raw=p.evaluate("()=>Array.from(cpu.page(213+cpu.mem[3001]).slice(0,2003)).flatMap(w=>[w&255,w>>8])")
            assert bytes(raw)==(html.parent/"fonts"/name).read_bytes()
            assert doc==p.evaluate("()=>{const a=cpu.page(208+cpu.mem[2806]);return [Array.from(a.slice(64,64+a[0])),a[1],cpu.mem[2806]]}")
        p.locator("#screen").screenshot(path=str(html.parent/"writer.png"))
        with p.expect_download(timeout=60000) as ev:p.locator("#printWriter").click()
        ev.value.save_as(html.parent/"writer.pdf")
        assert (html.parent/"writer.pdf").read_bytes().startswith(b"%PDF")
        print("PASS actual Chromium Writer font menus, document and caret preserved, PDF download",flush=True)
        close()
        click(530,303);app(0);close()
        click(59,168)
        p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.mem[14084]",timeout=60000);ready()
        assert p.evaluate("cpu.mem[188]")==40
        assert p.evaluate("cpu.unmodeledReads===0&&cpu.unmodeledWrites===0")
        assert not errors and not web,(errors,web)
        print("PASS actual Chromium native + input-field history, three click launches auto MOUNT/FONT, Escape desktop return, terminal; no web/JS errors")
        browser.close()

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);a.add_argument("--disk-name",default="APPS12.IMG");x=a.parse_args();run(x.html,x.chromium,x.disk_name)
if __name__=="__main__":main()
