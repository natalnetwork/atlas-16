#!/usr/bin/env python3
"""Real local Chromium test of the offline text runtime fullscreen layout."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--screenshot',type=Path);a=p.parse_args()
exe=ROOT.parent/'toolchain/browser/root/usr/lib/chromium/chromium-headless-shell'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=str(exe.resolve()),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1920,'height':1080},device_scale_factor=1)
    page.goto((ROOT/'Software/simulator/Atlas-16-OS-Runtime-0.5.1.html').as_uri())
    page.locator('#run').click()
    page.wait_for_function("cpu.textValid && document.getElementById('shell').textContent==='Bereit'",timeout=30000)
    page.locator('#fullscreen').click()
    page.wait_for_function("document.getElementById('pixelScale').textContent.includes('2×')",timeout=10000)
    result=page.evaluate("""() => ({fullscreen:!!document.fullscreenElement, canvas:[document.getElementById('screen').getBoundingClientRect().width,document.getElementById('screen').getBoundingClientRect().height], scale:document.getElementById('pixelScale').textContent})""")
    assert result=={'fullscreen':True,'canvas':[1708,960],'scale':'2× Pixelmaßstab'},result
    if a.screenshot:page.screenshot(path=str(a.screenshot.resolve()))
    print('PASS real Chromium native boot and fullscreen 1708x960 at 1920x1080, 2x physical pixel scaling')
    browser.close()
