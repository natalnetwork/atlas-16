import argparse,hashlib,tempfile,zipfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
def run(sdk,chromium,out):
 assert hashlib.sha256(sdk.read_bytes()).hexdigest()=="49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a"
 out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix="atlas-basic-book-") as td:
  d=Path(td)
  with zipfile.ZipFile(sdk) as z:
   name="Atlas16-Desktop-Runtime-0.38.html"
   (d/name).write_bytes(z.read("Atlas-Native-App-SDK-0.32/"+name))
  run_browser(d/name,chromium,out)
def crop(locator,out,name,w,h):
 full=locator.screenshot()
 from io import BytesIO
 Image.open(BytesIO(full)).crop((0,0,w,h)).save(out/name)
def run_browser(html,chromium,out):
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=str(chromium.resolve()),args=['--no-sandbox','--disable-dev-shm-usage'])
  p=b.new_page(viewport={'width':1500,'height':1200},device_scale_factor=1)
  errors=[];web=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http:','https:')) else None)
  p.route('http**',lambda r:r.abort())
  p.goto(html.as_uri())
  p.locator('#run').click()
  p.wait_for_function("cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
  original=p.evaluate("Array.from(cpu.disk)")
  def command(s):
   p.locator('#command').fill(s);p.locator('#send').click()
  command("NEW WELT.BAS")
  p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
  p.locator('#screen').focus()
  p.keyboard.type('PRINT "Hello World"',delay=25);p.keyboard.press('Enter');p.keyboard.type('EXIT 0',delay=25)
  p.wait_for_function("()=>{try{return nativeDocumentSnapshot().text==='PRINT \"Hello World\"\\nEXIT 0'}catch(e){return false}}",timeout=60000)
  snap=p.evaluate("nativeDocumentSnapshot()")
  crop(p.locator('#screen'),out,'basic-sdk32-hello-editor.png',640,125)
  p.locator('#testBasic').click()
  p.wait_for_function("document.getElementById('basicTestStatus').textContent.startsWith('Fertig')",timeout=60000)
  assert 'Hello World\nBASIC OK 0' in p.locator('#basicTestOutput').inner_text()
  assert p.evaluate("nativeDocumentSnapshot()")==snap
  print(p.locator('#testBasic').bounding_box(),p.locator('#basicTestOutput').bounding_box())
  print(p.locator('#basicTestOutput').inner_text())
  crop(p.locator('#basicTestOutput'),out,'basic-sdk32-hello-result.png',480,86)
  p.locator('#screen').focus();p.keyboard.press('Escape')
  p.wait_for_function("cpu.mem[155]===1&&!cpu.graphics&&!cpu.textPending&&!cpu.mem[13619]",timeout=60000)
  command('OPEN COUNTER.BAS')
  p.wait_for_function("cpu.mem[155]===14&&!cpu.textPending&&!cpu.blitBusy&&!cpu.modeDelay&&!cpu.vgaDelay",timeout=60000)
  p.wait_for_function("!document.getElementById('testAppGui').disabled",timeout=60000)
  p.locator('#testAppGui').click()
  p.wait_for_function("appPreviewJob?.controller&&!appPreviewJob.busy&&appPreviewJob.controller.guest.mem[2805]===2",timeout=60000)
  crop(p.locator('#appPreviewCanvas'),out,'basic-sdk32-counter-gui.png',520,180)
  assert p.evaluate("Array.from(cpu.disk)")==original and not errors and not web,(errors,web)
  b.close()
 print("PASS exact extracted SDK32: new lesson 1 guest editor, native Hello World, immutable source/disk and graphical counter preview")

if __name__=="__main__":
 p=argparse.ArgumentParser(description="Capture and test exact offline SDK32 beginner examples")
 p.add_argument("sdk",type=Path);p.add_argument("--chromium",type=Path,required=True);p.add_argument("--output",type=Path,default=ROOT/"Doc/figures")
 a=p.parse_args();run(a.sdk,a.chromium,a.output)
