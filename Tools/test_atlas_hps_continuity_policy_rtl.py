#!/usr/bin/env python3
"""Actual C v4 private policy against actual typed RTL/authority fixture.
External boot receipt is a test stimulus, not physical reset proof.
"""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_file_admin_client import Bus
ROOT=Path(__file__).resolve().parents[1]
class Receipt(C.Structure):
 _fields_=[('event',C.c_uint64),('kernel_boot',C.c_uint8*16),('bitstream',C.c_uint8*32),('qsys_map',C.c_uint8*32),('exclusive_session',C.c_uint8*16)]
class Snapshot(C.Structure):
 _fields_=[('receipt',Receipt),('flags',C.c_uint32)]
OBS=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Snapshot));READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint32));WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint32);REVOKE=C.CFUNCTYPE(None,C.c_void_p)
class Backend(C.Structure):
 _fields_=[('context',C.c_void_p),('observe',OBS),('read32',READ),('write32',WRITE),('revoke',REVOKE)]
class Policy(C.Structure):
 _fields_=[('backend',Backend),('receipt',Receipt),('status',C.c_uint32),('rank',C.c_uint32),('arm_issued',C.c_uint32),('nonfresh',C.c_uint32),('phase',C.c_uint32)]
class Peer:
 def __init__(self,cmd,lib):
  self.bus=Bus(cmd);self.snap=Snapshot();self.snap.receipt.event=42;self.snap.flags=255
  for n,b in [('kernel_boot',1),('bitstream',2),('qsys_map',3),('exclusive_session',4)]:
   a=getattr(self.snap.receipt,n);a[:]=[b]*len(a)
  self.l=lib;self.c=Policy();self.errors=[];self.writes=[];self.revokes=0;self.lose_reply=False
  self.obs=OBS(self.observe);self.rd=READ(self.read);self.wr=WRITE(self.write);self.rv=REVOKE(self.revoke);self.b=Backend(None,self.obs,self.rd,self.wr,self.rv)
 def observe(self,_,out):out[0]=self.snap;return 0
 def read(self,_,port,word,out):
  try:assert port==2;out[0]=self.bus.op(1,word);return 0
  except Exception as e:self.errors.append(e);return -1
 def write(self,_,port,word,value):
  try:assert port==2;self.writes.append((word,value));self.bus.op(2,word,value);return -1 if self.lose_reply else 0
  except Exception as e:self.errors.append(e);return -1
 def revoke(self,_):self.revokes+=1
 def bind(self):return self.l.atlas_continuity_bind(C.byref(self.c),C.byref(self.b),C.byref(self.snap.receipt))
 def probe(self):return self.l.atlas_continuity_probe(C.byref(self.c))
 def arm(self,command):return self.l.atlas_continuity_arm_for_manager(C.byref(self.c),command)
 def boot(self):
  self.bus.op(2,9,0x101);assert self.bus.op(1,10)==1
  self.bus.op(3);self.bus.op(4,d=31);self.bus.op(8,d=7)
  assert self.probe()==0 and self.c.status==0x31f,hex(self.c.status)
 def close(self):self.bus.close();assert not self.errors,self.errors

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';driver=ROOT/'Software/driver'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);exe=d/'rtl';so=d/'policy.so'
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',str(driver),str(driver/'atlas_hps_continuity_policy.c'),'-o',str(so)],check=True)
  l=C.CDLL(str(so));l.atlas_continuity_bind.argtypes=[C.POINTER(Policy),C.POINTER(Backend),C.POINTER(Receipt)];l.atlas_continuity_bind.restype=C.c_int
  l.atlas_continuity_probe.argtypes=[C.POINTER(Policy)];l.atlas_continuity_probe.restype=C.c_int;l.atlas_continuity_arm_for_manager.argtypes=[C.POINTER(Policy),C.c_uint32];l.atlas_continuity_arm_for_manager.restype=C.c_int
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-DAFSM_DOCUMENT_STREAM','-s','tb_atlas_document_supervisor_mmio','-Ptb_atlas_document_supervisor_mmio.LIFETIME=1','-Ptb_atlas_document_supervisor_mmio.CONTINUITY=1','-o',str(exe),*map(str,[hw/'atlas_file_supervisor_mmio.sv',hw/'atlas_fpga_continuity_guard.sv',hw/'atlas_file_admin_window.sv',hw/'atlas_file_board_authority.sv',hw/'tb_atlas_document_supervisor_mmio.sv'])],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  for case in ('normal','lost-write','external-receipt'):
   peer=Peer(cmd,l)
   try:
    assert peer.bind()==0 and peer.c.status==0x407 and not peer.writes,hex(peer.c.status)
    assert peer.arm(0x103)==2 and not peer.writes
    peer.boot();assert peer.arm(0x103)==2 and not peer.writes
    if case=='external-receipt':
     peer.snap.receipt.event+=1;assert peer.arm(0x203)==3 and peer.revokes==1 and not peer.writes
    elif case=='lost-write':
     peer.lose_reply=True;assert peer.arm(0x203)==3 and peer.revokes==1 and len(peer.writes)==1
     assert peer.arm(0x203)==2 and len(peer.writes)==1
    else:
     assert peer.arm(0x203)==0 and peer.writes==[(22,0x344d5241)] and peer.c.status==0x1bf
     peer.bus.op(2,9,0x203);assert peer.bus.op(1,10)==1 and peer.probe()==0
     peer.bus.op(2,9,0x306);assert peer.bus.op(1,10)==1
     assert peer.arm(0x403)==0 and len(peer.writes)==1
     peer.bus.op(2,9,0x403);assert peer.bus.op(1,10)==1
     peer.bus.op(9);assert peer.probe()==3 and peer.revokes==1 and peer.arm(0x503)==2 and len(peer.writes)==1
    print('PASS actual C/RTL v4 handshake',case)
   finally:peer.close()
if __name__=='__main__':main()
