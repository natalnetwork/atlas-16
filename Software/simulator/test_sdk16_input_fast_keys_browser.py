"""Rapid real browser key presses are serialized through the native KBD HAL."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
def run(html,chromium):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage"])
        p=b.new_page(viewport={"width":1920,"height":1080})
        p.goto(html.resolve().as_uri());p.locator("#run").click()
        p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
        old=p.evaluate("cpu.mem[187]");p.locator("#command").fill("BASIC INPUT.BAS");p.locator("#send").click()
        p.wait_for_function("cpu.mem[155]===19&&cpu.mem[5866]===6&&!cpu.mem[13619]",timeout=60000)
        p.locator("#screen").focus()
        # Real zero-delay keydown/up events, no direct CPU/RAM mutations.
        p.keyboard.type("20");p.keyboard.press("Enter")
        try:p.wait_for_function("cpu.mem[155]===19&&cpu.mem[5866]===6&&cpu.mem[5848]===1&&!cpu.mem[13619]",timeout=15000)
        except Exception as e:
            raise AssertionError(("rapid keyboard events did not reach INPUT",p.evaluate("({n:cpu.mem[5857],target:cpu.mem[5848],value:cpu.mem[4224],kbd:cpu.mem[24],ack:cpu.mem[156],state:cpu.mem[155],phase:cpu.mem[5866]})"))) from e
        assert p.evaluate("cpu.mem[4224]===20")
        p.keyboard.type("22");p.keyboard.press("Enter")
        p.wait_for_function("old=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&!cpu.mem[13619]",arg=old,timeout=60000)
        assert p.evaluate("Array.from(cpu.mem.slice(9990,9994))")==[1,42,3,0]
        b.close()
    print("PASS rapid actual browser keyboard events serialized to native INPUT 20 + 22 = 42")
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("html",type=Path);a.add_argument("--chromium",type=Path,required=True);x=a.parse_args();run(x.html,x.chromium)
