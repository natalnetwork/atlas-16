#!/usr/bin/env python3
"""Real browser import/export round trip via guest keyboard; empty-only import."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
def main():
    cli=argparse.ArgumentParser();cli.add_argument("--chromium",type=Path,required=True);cli.add_argument("--full",action="store_true");cli.add_argument("--screenshot",type=Path);a=cli.parse_args()
    html=ROOT/"Software/simulator/Atlas-16-OS-Runtime-0.8-Exchange.html"
    data=b"0000000000101010\r\n1110110000010000\r\n1110101010000111\r\n"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(a.chromium.resolve()),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1,accept_downloads=True)
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(html.as_uri());page.locator("#run").click()
        page.wait_for_function("cpu.textValid && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
        assert page.locator("#screen").evaluate("el=>el.getBoundingClientRect().width")==854
        def choose(content):
            page.locator("#importHackFile").set_input_files({"name":"demo.hack","mimeType":"text/plain","buffer":content})
        start=page.evaluate("cpu.mem[187]")
        choose(b"0000000000000000\n1111111111111111\n")
        page.locator("#importHack").click()
        page.wait_for_function("document.getElementById('importStatus').textContent.includes('gültige')",timeout=10000)
        assert page.evaluate("cpu.mem[14140]===0 && cpu.mem[187]===0")
        choose(data)
        page.locator("#importHack").click()
        page.wait_for_function("document.getElementById('importStatus').textContent.includes('3/3 Wörter übernommen')",timeout=60000)
        assert page.evaluate("cpu.mem[187]")==start+3
        assert page.evaluate("Array.from(cpu.mem.slice(14200,14203))")==[42,0xec10,0xea87]
        assert page.evaluate("Array.from(cpu.mem.slice(14624,14627))")==[0,0,0]
        assert page.locator("#importHack").is_disabled()
        assert page.locator("#exportHack").is_enabled()
        if a.screenshot:page.screenshot(path=str(a.screenshot.resolve()),full_page=True)
        with page.expect_download() as info:page.locator("#exportHack").click()
        assert info.value.path().read_bytes()==data.replace(b"\r\n",b"\n")
        page.locator("#command").fill("CLR");page.locator("#send").click()
        page.wait_for_function("cpu.mem[14140]===0 && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
        choose(b"0000000000000001\n"*12)
        page.locator("#importHack").click()
        page.locator("#importCancel").click()
        page.wait_for_function("document.getElementById('importStatus').textContent.includes('Abgebrochen')",timeout=60000)
        n=page.evaluate("cpu.mem[14140]")
        assert 0<=n<12
        assert page.evaluate("Array.from(cpu.mem.slice(14200,14200+cpu.mem[14140])).every(w=>w===1)")
        if a.full:
            page.locator("#command").fill("CLR");page.locator("#send").click()
            page.wait_for_function("cpu.mem[14140]===0 && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
            expected=[i for i in range(128)]
            choose("".join(f"{w:016b}\n" for w in expected).encode())
            page.locator("#importHack").click()
            page.wait_for_function("document.getElementById('importStatus').textContent.includes('128/128 Wörter übernommen')",timeout=600000)
            assert page.evaluate("Array.from(cpu.mem.slice(14200,14328))")==expected
            assert page.locator("#importHack").is_disabled()
            with page.expect_download() as full_info:page.locator("#exportHack").click()
            assert full_info.value.path().read_bytes()=="".join(f"{w:016b}\n" for w in expected).encode()
            print("PASS browser 128-word maximum import and byte-exact export")
        assert not errors and not external,(errors,external)
        assert page.evaluate("cpu.unmodeledWrites===0 && !cpu.textReject")
        browser.close()
        print("PASS browser .hack import/export: whole-file validation, real PUTHEX commands, exact round trip, nonempty guard and cancellation")
if __name__=="__main__":main()
