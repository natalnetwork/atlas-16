#!/usr/bin/env python3
"""Actual C HID client against actual RTL typed command gate. No physical input."""
import ctypes as C,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware';SW=ROOT/'Software/tools';P=C.c_void_p
RD=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.POINTER(C.c_uint32));WR=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.c_uint32);REVOKE=C.CFUNCTYPE(None,P)
class IO(C.Structure):_fields_=[('context',P),('read32',RD),('write32',WR),('emergency',REVOKE)]
class Client(C.Structure):_fields_=[('io',IO),('next',C.c_uint32),('live',C.c_bool),('dead',C.c_bool)]
def main():
 t=ROOT.parent/'toolchain/iverilog/usr';lib=t/'lib/x86_64-linux-gnu/ivl';checks=0
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);so=d/'client.so';exe=d/'rtl';subprocess.run(['cc','-shared','-fPIC','-O2','-Wall','-Wextra','-Werror','-pedantic','-std=c11',str(SW/'atlas_hid_client.c'),'-o',str(so)],check=True)
  subprocess.run([str(t/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_hid_mmio_cosim','-o',str(exe),*[str(HW/n) for n in ('atlas_hid_gate.sv','atlas_hid_mmio.sv','tb_atlas_hid_mmio_cosim.sv')]],check=True)
  l=C.CDLL(str(so));l.atlas_hid_client_open.argtypes=[C.POINTER(Client),C.POINTER(IO)];l.atlas_hid_client_open.restype=C.c_int
  l.atlas_hid_client_keyboard.argtypes=[C.POINTER(Client),C.c_uint16];l.atlas_hid_client_keyboard.restype=C.c_int;l.atlas_hid_client_mouse.argtypes=[C.POINTER(Client),C.c_uint16,C.c_uint16,C.c_uint16];l.atlas_hid_client_mouse.restype=C.c_int;l.atlas_hid_client_close.argtypes=[C.POINTER(Client)]
  class Case:
   def __init__(self,fault=None):
    self.fault=fault;self.reads=0;self.writes=0;self.revokes=0;self.cmds=0;self.state=None;self.p=subprocess.Popen([str(t/'bin/vvp'),'-M',str(lib),str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,text=True)
    self.op(3);self.op(2,1)
    @RD
    def read(_,word,out):
     self.reads+=1
     if word==1:out[0]=4 if self.fault=='v4' else 5;return 0
     data=self.op(0,word)[0]
     if self.fault=='lost-read' and word==29 and self.cmds:return -1
     if self.fault=='bad-result' and word==30 and self.cmds:data^=1
     if self.fault=='bad-next' and word==28 and self.cmds:data+=1
     out[0]=data;return 0
    @WR
    def write(_,word,value):
     self.writes+=1
     if word==27:self.cmds+=1
     if self.fault=='revoke-before-commit' and word==27:self.op(2,0)
     self.op(1,word,value)
     if self.fault=='lost-stage' and word in (25,26):return -1
     if self.fault=='lost-go' and word==27:return -1
     return 0
    @REVOKE
    def revoke(_):self.revokes+=1;self.op(2,0)
    self.io=IO(None,read,write,revoke);self.c=Client()
   def op(self,op,a=0,b=0):
    self.p.stdin.write(f'{op:x} {a:x} {b:x}\n');self.p.stdin.flush();line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read());self.state=tuple(int(x,16) for x in line.split()[1:]);return self.state
   def open(self):return l.atlas_hid_client_open(C.byref(self.c),C.byref(self.io))
   def key(self,k):return l.atlas_hid_client_keyboard(C.byref(self.c),k)
   def mouse(self,x,y,b):return l.atlas_hid_client_mouse(C.byref(self.c),x,y,b)
   def close(self):self.p.stdin.close();err=self.p.stderr.read();self.p.wait(10);assert self.p.returncode==0,err
  c=Case();assert c.open()==0;checks+=1
  assert c.key(65)==0 and c.state[1]==65;checks+=1
  assert c.mouse(853,479,0x8001)==0 and c.state[2]==0xa6000000|0x800000|0x80000|(479<<10)|853 and c.state[4]==1;checks+=1
  w=c.writes;assert c.key(127)==-1 and c.mouse(854,10,0x8000)==-1 and c.writes==w;checks+=1
  l.atlas_hid_client_close(C.byref(c.c));assert c.state[1]==0 and c.state[4]==0 and c.revokes==0;checks+=1;c.close()
  for fault in ('v4','lost-stage','lost-go','lost-read','bad-result','bad-next','revoke-before-commit'):
   c=Case(fault)
   if fault=='v4':assert c.open()==-1 and c.writes==0
   else:assert c.open()==0 and c.key(65)==-1
   assert c.revokes==1 and c.state[1]==0;w=c.writes;assert c.key(66)==-1 and c.writes==w and c.revokes==1;checks+=3;c.close()
  c=Case();c.op(3);assert c.open()==1 and c.writes==0;c.op(2,1);assert c.open()==0;checks+=2;c.close()
  print('PASS',checks,'actual C/RTL typed HID client checks, seven fault classes no replay')
if __name__=='__main__':main()
