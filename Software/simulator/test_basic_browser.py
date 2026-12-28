#!/usr/bin/env python3
"""Real browser: actual distributed demo image, file input, native ROM, text cells."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('package',type=Path);p.add_argument('--screenshot',type=Path);a=p.parse_args()
exe=ROOT.parent/'toolchain/browser/root/usr/lib/chromium/chromium-headless-shell'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=str(exe.resolve()),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1920,'height':1080},device_scale_factor=1)
    page.goto((a.package/'Atlas-16-OS-Runtime-0.5.1.html').resolve().as_uri())
    page.locator('#disk').set_input_files(str((a.package/'DEMO.ATLASFS').resolve()))
    page.wait_for_function("document.getElementById('diskname').textContent.includes('DEMO.ATLASFS')")
    page.locator('#speed').focus();page.locator('#speed').press('End')
    page.locator('#run').click()
    page.wait_for_function("cpu.textValid && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
    def command(text,count,result):
        before=page.evaluate('cpu.textPublishes')
        page.locator('#command').fill(text);page.locator('#send').click()
        page.wait_for_function("""args => +document.getElementById('commands').textContent===args[0] &&
          document.getElementById('shell').textContent==='Bereit' &&
          cpu.textPublishes>args[1]&&!cpu.textPending&&!cpu.mem[13619]""",arg=[count,before],timeout=30000)
        assert page.locator('#result').text_content()==str(result)
        assert page.locator('#error').text_content()==''
    def row_text():
        return page.evaluate("Array.from({length:34},(_,n)=>String.fromCharCode(...cpu.textFront.slice(n*106,(n+1)*106).map(w=>w&255)))")
    command('MOUNT',1,6)
    command('DIR',2,16)
    assert 'HELLO.BAS' in row_text()[0] and 'HELLO.ATX' in row_text()[0]
    command('TYPE HELLO.BAS',3,7)
    assert any('LET RESULT = 41 + OSVERSION()' in row for row in row_text())
    command('RUN HELLO.ATX',4,19)
    assert page.evaluate('cpu.mem[9218]')==42
    assert page.locator('#atx').text_content()=='HALT · 0x002A'
    assert any('HELLO ATLAS16' in row for row in row_text())
    assert any('RUN OK 0x002A' in row for row in row_text())
    page.locator('#fullscreen').click()
    page.wait_for_function("document.getElementById('pixelScale').textContent.includes('2×')")
    if a.screenshot:page.screenshot(path=str(a.screenshot.resolve()))
    print('PASS real Chromium: demo image input, MOUNT DIR TYPE native BASIC source, RUN=42, fullscreen')
    browser.close()
