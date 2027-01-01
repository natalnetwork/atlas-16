#!/usr/bin/env python3
"""Explicitly enabled, local-only ARDP terminal over private child pipes.
No socket, SSH deployment, shell interpreter, physical media or MMIO.
"""
import argparse,json,os,select,subprocess,sys,time
from pathlib import Path
from atlas_ardp_reference import Session,dispatch,ProviderError,IDE_COMMANDS,TRACE_COMMANDS,FRAME_MAX,IDLE,LIFETIME
class PipeProvider:
 identity='simulator-sdk32'
 generation=1
 capabilities=IDE_COMMANDS|TRACE_COMMANDS|{'capabilities','status'}
 def __init__(self,html,disk):
  worker=Path(__file__).resolve().parents[1]/'simulator/atlas_ardp_sdk32_worker.cjs'
  self.process=subprocess.Popen(['node',str(worker),str(html),str(disk)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
  self.ident=0;self.deadline=None
  try:
   r=self._read()
   if r!={'ready':True,'provider':self.identity,'generation':self.generation}:raise RuntimeError('worker identity')
  except Exception:self.stop();raise
 def _read(self):
  data=b'';deadline=min(time.monotonic()+30,self.deadline) if self.deadline is not None else time.monotonic()+30
  while b'\n' not in data:
   remaining=deadline-time.monotonic()
   if remaining<=0 or not select.select([self.process.stdout],[],[],remaining)[0]:raise TimeoutError('worker timeout')
   block=os.read(self.process.stdout.fileno(),min(4096,FRAME_MAX+1-len(data)))
   if not block:raise ConnectionError('worker closed')
   data+=block
   if len(data)>FRAME_MAX:raise ValueError('worker receipt too large')
  if not data.endswith(b'\n') or data.count(b'\n')!=1:raise ValueError('worker receipt framing')
  return json.loads(data)
 def invoke(self,cmd,a):
  self.ident+=1
  message=(json.dumps(dict(id=self.ident,cmd=cmd,args=a),separators=(',',':'))+'\n').encode()
  try:
   self.process.stdin.write(message);self.process.stdin.flush();r=self._read()
   if r.get('id')!=self.ident or r.get('provider')!=self.identity or r.get('generation')!=self.generation:raise ConnectionError('worker identity changed')
   if r.get('ok') is True:return r['result']
   if r.get('error') not in ('FRAME','FIXTURE_SCOPE','SESSION_STATE','NO_EDITOR','ARGUMENT','DOCUMENT_LIMIT','UNSUPPORTED','COMPILER_REJECTED','TRACE_NOT_ARMED'):raise ConnectionError('uncertain operation')
   raise ProviderError(r['error'])
  except ProviderError:raise
  except Exception:self.stop();raise
 def neutralize(self):self.stop()
 def stop(self):
  if self.process.poll() is None:
   self.process.terminate()
   try:self.process.wait(timeout=3)
   except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
  for f in (self.process.stdin,self.process.stdout):
   if f and not f.closed:f.close()
class FrameReader:
 def __init__(self,fd):
  self.fd=fd;self.pending=b''
 def read(self,deadline):
  # No buffered stdio prefetch or idle session left waiting on a line.
  while True:
   if time.monotonic()>=deadline:return b''
   if b'\n' in self.pending:
    first,_,rest=self.pending.partition(b'\n');self.pending=rest
    return first+b'\n'
   if len(self.pending)>FRAME_MAX:return self.pending
   left=deadline-time.monotonic()
   if left<=0 or not select.select([self.fd],[],[],left)[0]:return b''
   block=os.read(self.fd,min(4096,FRAME_MAX+1-len(self.pending)))
   if not block:
    r=self.pending;self.pending=b'';return r
   self.pending+=block
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('html',type=Path);parser.add_argument('disk',type=Path);parser.add_argument('--enable-test-session',action='store_true');a=parser.parse_args()
 # Disabled by default: never even open or validate the supplied paths.
 if not a.enable_test_session:
  sys.stdin.buffer.readline(FRAME_MAX+1)
  print(json.dumps(dict(v=1,seq=None,provider=PipeProvider.identity,generation=1,ok=False,error='DISABLED',result=None)));return
 p=PipeProvider(a.html,a.disk)
 s=Session(p.identity,p.generation,time.monotonic());s.enable(now=time.monotonic())
 reader=FrameReader(sys.stdin.fileno())
 try:
  while True:
   raw=reader.read(min(s.last+IDLE,s.started+LIFETIME))
   if not raw:break
   now=time.monotonic();p.deadline=min(now+IDLE,s.started+LIFETIME)
   r=dispatch(s,p,raw,now=now)
   print(json.dumps(r,ensure_ascii=True,separators=(',',':')),flush=True)
   # Never interpret the remainder of an oversized line as a new request.
   if len(raw)>FRAME_MAX or s.fenced or not s.enabled:break
 finally:s.close(p);p.stop()
if __name__=='__main__':main()
