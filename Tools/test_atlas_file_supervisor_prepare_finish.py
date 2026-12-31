"""Exact pre-withdrawal idle proof, independent revoke and no host replay.
Actual synchronous mailbox and C regular-image supervisor; no real media.
"""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_file_supervisor import ROOT,build,Scenario,RTL,OK,DENIED,FAULT,NEEDS,WAIT,BEGIN,CHUNK,COMMIT,RELEASE,STATUS,md,RESOLVED,CLEAR
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=build(d/'sup.so')
  prepare=l.atlas_sup_prepare_finish;prepare.argtypes=[C.c_void_p];prepare.restype=C.c_int
  l.atlas_sup_withdraw.argtypes=[C.c_void_p];l.atlas_sup_withdraw.restype=C.c_int
  exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(ROOT/'Hardware/atlas_file_transport.sv'),str(ROOT/'Hardware/tb_atlas_file_transport_cosim.sv')],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  for f in ('normal','unconsumed','withdraw-after-prepare','lost-live'):
   c=Scenario(l,d/f,RTL(cmd))
   try:
    assert prepare(c.s)==DENIED and c.finish()==OK and c.bind()[0]==OK
    t=c.exchange(BEGIN,name=b'DOC.TXT',offset=1,payload=md(b'Z'))['txid'];assert t
    assert c.exchange(CHUNK,txid=t,payload=b'Z')['code']=='OK'
    assert c.exchange(COMMIT,txid=t)['outcome']=='COMMITTED'
    assert c.exchange(RELEASE,txid=t)['code']=='OK' and c.j.snapshot()['phase']==RESOLVED
    if f=='unconsumed':
     assert c.a.rtl.fill(c.packet(STATUS,txid=t))['req'] and c.pump()==OK
     assert prepare(c.s)==FAULT and c.finish()==NEEDS
    elif f=='lost-live':
     c.a.enabled=False;assert prepare(c.s)==FAULT and c.finish()==NEEDS
    else:
     assert prepare(c.s)==OK
     calls=c.a.calls.copy();assert prepare(c.s)==DENIED and c.a.calls==calls
     assert c.a.rtl.fill(c.packet(STATUS,txid=t))['req']
     assert c.pump()==DENIED and c.a.calls==calls
     if f=='withdraw-after-prepare':
      assert l.atlas_sup_withdraw(c.s)==FAULT and c.finish()==NEEDS
     else:
      c.a.rtl.op(8) # actual independent withdrawal after captured idle proof
      assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
    if f!='normal':
     assert c.j.snapshot()['phase']==RESOLVED
     assert c.recover()[0]==OK and c.finish()==OK and c.j.snapshot()['phase']==CLEAR
    assert c.store.read().receipt.generation==1
    print('PASS pre-withdrawal exact idle gate',f,flush=True)
   finally:c.close()
if __name__=='__main__':main()
