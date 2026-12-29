#!/usr/bin/env python3
"""Actual Chromium integration for the exact offline SDK0.11 archive."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools"),str(ROOT/"Software/tools")]
from build_sdk_boot_payload import read_sdk
from atlas_writer_print import pdf
from atlasfs import parse_image,build_image

def run(root,html,chromium,disk,font):
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
  p=b.new_page(viewport={'width':1920,'height':1080},accept_downloads=True)
  errors=[];external=[]
  p.on('pageerror',lambda e: errors.append(str(e)))
  p.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
  p.goto(html.resolve().as_uri())
  p.locator('#run').click()
  p.wait_for_function('cpu.textValid && cpu.mem[155]===1',timeout=60000)
  print('boot',flush=True)
  def send(s):
   p.locator('#command').fill(s);p.locator('#send').click()
  def cmd(s,status):
   old=p.evaluate('cpu.mem[187]');send(s)
   p.wait_for_function('([old,status])=>cpu.mem[187]===old+1&&cpu.mem[155]===1&&cpu.mem[188]===status&&!cpu.textPending&&!cpu.mem[13619]',arg=[old,status],timeout=60000)
  def key(k):
   old=p.evaluate('cpu.mem[2806]');p.locator('#screen').focus();p.keyboard.press(k)
   p.wait_for_function('old=>cpu.mem[2806]!==old&&cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay',arg=old,timeout=60000)
  def dl(id,name):
   with p.expect_download(timeout=60000) as ev:p.locator(id).click()
   d=ev.value;d.save_as(root/name);return d.suggested_filename
  cmd('MOUNT',6);cmd('FONT ATLAS.FNT',70);print('mount/font',flush=True)
  send('WOPEN LETTER.TXT')
  p.wait_for_function('cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay',timeout=60000)
  key('End')
  key('ArrowLeft');key('ArrowRight')
  for c in 'Regards':key(c)
  key('F1')
  p.wait_for_function('cpu.graphics&&cpu.mem[2805]===2&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay',timeout=60000)
  print('writer GUI',flush=True)
  assert p.locator('#printWriter').is_enabled()
  assert dl('#printWriter','writer.pdf')=='atlas-writer.pdf'
  assert dl('#exportEditor','writer.txt')=='atlas-writer.txt'
  p.locator('#editorImageName').fill('NEW.TXT')
  assert dl('#copyEditorImage','writer.img')=='atlas-edited.img'
  expected=b"Dear Reader,\nA letter from Atlas16.\nRegards"
  assert (root/"writer.txt").read_bytes()==expected
  assert (root/"writer.pdf").read_bytes()==pdf(expected.decode("ascii"),font)
  files={e.name:e.data for e in parse_image(disk).entries}
  assert "NEW.TXT" not in files
  files["NEW.TXT"]=expected
  assert (root/"writer.img").read_bytes()==build_image(files)
  assert p.evaluate("Array.from(cpu.disk)")==list(disk)
  assert not errors and not external,(errors,external)
  print('PASS actual Chromium writer, key focus, F1, PDF/TXT/IMG downloads; no external request or JS errors', flush=True)
  b.close()

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("sdk",type=Path);p.add_argument("--chromium",type=Path,required=True)
 a=p.parse_args()
 _,_,disk,info=read_sdk(a.sdk,"7b8aad32c1f279b16b81ee1f4c47e8bcaa988f53681b19113b60c6b22a14c435")
 assert info["profile"]=="Atlas-Native-App-SDK-0.11"
 with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(a.sdk) as z:
  root=Path(d);prefix=info["profile"]+"/"
  html=root/"Atlas16-Native-Editor-Runtime-0.17.html";html.write_bytes(z.read(prefix+html.name))
  font=z.read(prefix+"ATLAS.FNT")
  run(root,html,a.chromium,disk,font)
if __name__=="__main__":main()
