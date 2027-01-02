#!/usr/bin/env python3
"""Actual offline SDK32 guest, tested in a temporary Chrome profile.

Requires Chrome/Chromium and Python websocket-client. Uses local CDP
only, blocks page HTTP(S) requests, and never opens a user's profile.
"""
import argparse,hashlib,json,subprocess,tempfile,time,urllib.request,zipfile
from pathlib import Path
import websocket
SHA='69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad'
KIT='Atlas-BASIC-Compiler-0.6-Testkit/'
CASES=[
 ('BCHELLO',42,b'HELLO ATLAS16\n'),('BCCOUNT',42,b'0\n1\n2\n30\n4\n'),
 ('BCDIV',42,b'4\n-4\n9\n'),('BCMOD',42,b'1\n-1\n1\n4\n6\n'),
 ('BCFOR',5,b'Atlas BASIC\n1\n3\n5\nDONE\n'),('BCZERO',None,None),
 ('BCSTEP0',None,None),
]
def run(archive,chrome,*,expected_sha=SHA,prefix=KIT,cases=CASES,
        program='FOR A = 1 TO 5 STEP 2\nPRINT A * 10\nNEXT A\nEXIT 42\n'):
 assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected_sha
 with tempfile.TemporaryDirectory(prefix='atlas-basic-06-local-') as td:
  d=Path(td);kit=d/'kit';kit.mkdir()
  with zipfile.ZipFile(archive) as z:
   for name in z.namelist():
    assert name.startswith(prefix) and '..' not in name.split('/')
    target=kit/name.removeprefix(prefix);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(z.read(name))
  original=(kit/'BASICCC.IMG').read_bytes()
  (kit/'WELT.BAS').write_text(program)
  subprocess.run(['python3','sdk/atlas_basic.py','WELT.BAS','WELT.ATX'],cwd=kit,check=True)
  subprocess.run(['python3','sdk/atlasfs.py','copy','BASICCC.IMG','MYDISK.IMG','WELT.ATX=WELT.ATX'],cwd=kit,check=True)
  updated=(kit/'MYDISK.IMG').read_bytes()
  assert (kit/'BASICCC.IMG').read_bytes()==original
  profile=d/'chrome-profile';log=(d/'chrome.log').open('wb')
  proc=subprocess.Popen([str(chrome),'--headless=new','--no-first-run','--no-default-browser-check',
   '--disable-background-networking','--disable-background-timer-throttling','--disable-renderer-backgrounding',
   '--disable-dev-shm-usage','--remote-debugging-port=0','--remote-allow-origins=*',
   '--user-data-dir='+str(profile),'about:blank'],stdout=log,stderr=log)
  try:
   for _ in range(200):
    if (profile/'DevToolsActivePort').is_file():break
    if proc.poll() is not None:raise RuntimeError((d/'chrome.log').read_text()[-3000:])
    time.sleep(.05)
   port=(profile/'DevToolsActivePort').read_text().splitlines()[0]
   pages=json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json/list',timeout=5))
   ws=websocket.create_connection(next(x['webSocketDebuggerUrl'] for x in pages if x['type']=='page'),timeout=10,suppress_origin=True)
   seq=0;errors=[];external=[]
   def cdp(method,params=None):
    nonlocal seq
    seq+=1;idx=seq;ws.send(json.dumps({'id':idx,'method':method,'params':params or {}}))
    while True:
     msg=json.loads(ws.recv())
     if msg.get('id')==idx:
      if 'error' in msg:raise RuntimeError(msg['error'])
      return msg.get('result',{})
     if msg.get('method')=='Runtime.exceptionThrown':errors.append(msg['params'])
     if msg.get('method')=='Network.requestWillBeSent':
      u=msg['params']['request']['url']
      if u.startswith(('http:','https:')):external.append(u)
   def ev(js):
    r=cdp('Runtime.evaluate',{'expression':js,'returnByValue':True,'awaitPromise':True})
    if 'exceptionDetails' in r:raise RuntimeError(r['exceptionDetails'])
    return r.get('result',{}).get('value')
   def wait(js,seconds=60):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
     if ev(js):return
     time.sleep(.04)
    raise RuntimeError('timeout '+js+'; '+str(errors[-1:]))
   cdp('Runtime.enable');cdp('Page.enable');cdp('Network.enable')
   cdp('Network.setBlockedURLs',{'urls':['http://*','https://*']})
   cdp('Page.navigate',{'url':(kit/'Atlas16-BASIC-Compiler-Test.html').as_uri()})
   wait("document.readyState==='complete'&&typeof cpu!=='undefined'")
   ready="cpu.mem[189]===1&&cpu.mem[3000]===1&&cpu.mem[155]===1&&!cpu.textPending&&!cpu.mem[13619]"
   ev("document.getElementById('run').click()");wait(ready)
   assert ev("document.getElementById('diskname').textContent").startswith('BASICCC.IMG')
   assert bytes(ev('Array.from(cpu.disk)'))==original
   def command(name,value,output):
    old=ev('cpu.mem[187]');pub=ev('cpu.textPublishes')
    ev('document.getElementById("command").value='+json.dumps('RUN '+name+'.ATX')+';document.getElementById("send").click()')
    wait(f'cpu.mem[187]==={old+1}&&cpu.mem[155]===1')
    wait(f'cpu.textPublishes>{pub}&&!cpu.textPending&&!cpu.mem[13619]')
    reply=ev('Array.from(cpu.mem.slice(9217,9221))')
    rows=ev("Array.from({length:34},(_,i)=>String.fromCharCode(...cpu.textFront.slice(i*106,(i+1)*106).map(w=>w&255)))")
    if value is None:
     assert reply==[3,0,0,0],(name,reply,rows)
     assert ev('cpu.mem[188]')!=19
     assert not any(r.strip() in ('99','NEVER','Withheld') for r in rows),(name,rows)
    else:
     assert reply[:3]==[1,value,len(output)],(name,reply,rows)
     actual=bytes(ev(f'Array.from(cpu.mem.slice(9408,9408+{len(output)}))'))
     assert actual==output,(name,actual,output)
     assert ev('cpu.mem[188]')==19
     assert all(any(line in r for r in rows) for line in output.decode().splitlines()),(name,rows)
    print('PASS',name,reply,flush=True)
   for name,value,out in cases:command(name,value,out)
   assert bytes(ev('Array.from(cpu.disk)'))==original
   root=cdp('DOM.getDocument')['root']['nodeId']
   node=cdp('DOM.querySelector',{'nodeId':root,'selector':'#disk'})['nodeId']
   cdp('DOM.setFileInputFiles',{'nodeId':node,'files':[str(kit/'MYDISK.IMG')]})
   wait("document.getElementById('diskname').textContent.startsWith('MYDISK.IMG')")
   ev("document.getElementById('run').click()");wait(ready)
   assert bytes(ev('Array.from(cpu.disk)'))==updated
   command('WELT',42,b'10\n30\n50\n')
   assert bytes(ev('Array.from(cpu.disk)'))==updated and (kit/'BASICCC.IMG').read_bytes()==original
   assert ev('cpu.unmodeledReads===0&&cpu.unmodeledWrites===0')
   assert not errors and not external,(errors,external)
   print(f'PASS actual offline Chrome: {len(cases)} compiled examples, own CLI program, original disk intact; no network',flush=True)
   ws.close()
  finally:
   proc.terminate()
   try:proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
   log.close()
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('archive',type=Path);a.add_argument('chrome',type=Path)
 args=a.parse_args();run(args.archive,args.chrome)
