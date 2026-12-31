"""Opt-in WNS1 capability and exact mid-frame read-only snapshot gate.
Real RTL/CDC; no physical mapped registers or media."""
import argparse,subprocess,tempfile,struct,os
from pathlib import Path
from test_atlas_file_hps_bulk_bridge import BulkBus,make_frame
from test_atlas_file_hps_bridge import ROOT,SNAP,ARM,CLAIM,PUBLISH,IDLE,CLAIMED,READY,GO,CLR
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'rtl';cases=0
  raw=bytes((i*73+19)&255 for i in range(564));rsp=bytes((i*19+5)&255 for i in range(124));tag=(12,13,7)
  for h,c in [(3,5),(7,2),(2,9)]:
   for enabled in (0,1):
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_file_hps_bulk_bridge',f'-Ptb_file_hps_bulk_bridge.H_HALF={h}',f'-Ptb_file_hps_bulk_bridge.C_HALF={c}',f'-Ptb_file_hps_bulk_bridge.WITNESS_SNAP={enabled}','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_file_transport.sv','atlas_file_bulk_mover.sv')],os.environ.get('ATLAS_BULK_SOURCE',str(hw/'atlas_file_hps_bulk_bridge.sv')),str(hw/'tb_file_hps_bulk_bridge.sv')],check=True)
    for mode in (('normal','partial-capture','partial-response','tagged','nonzero-id','nonzero-word') if enabled else ('disabled',)):
     b=BulkBus([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)])
     try:
      b.op(9,8);assert b.rd(30)==(0x31534e57 if enabled else 0)
      b.stopped();b.op(5,tag[0],tag[1],tag[2]|0x10000);b.unstop();assert b.call(ARM,tag)['armed']
      rid=make_frame(b,raw);q=b.call(CLAIM,tag,rid);assert q['phase']==CLAIMED
      n=140 if mode=='partial-capture' else 141
      assert struct.pack('<%dI'%n,*(b.rd(32+i) for i in range(n)))==raw[:4*n]
      if mode=='partial-response':b.wr(32,0x12345678)
      if mode=='normal':
       for _ in range(2):
        got=b.call(SNAP);assert all(got[k]==q[k] for k in ('boot','lease','owner','id','phase','cwords','hwords','armed','read_valid','rejected','req','quiet','word'))
        assert b.rd(28)==141 and b.rd(29)==0
       for i,w in enumerate(struct.unpack('<31I',rsp)):b.wr(32+i,w)
       q=b.call(PUBLISH,tag,rid);assert q['phase']==READY
       assert struct.pack('<62H',*(b.op(4)['word'] for _ in range(62)))==rsp
       assert b.op(2,3)['phase']==IDLE
      else:
       seq=b.rd(2);b.stage(seq,SNAP,tag if mode=='tagged' else (0,0,0),rid if mode=='nonzero-id' else 0,1 if mode=='nonzero-word' else 0);b.wr(16,GO)
       assert b.rd(1)&8 and b.rd(2)==seq and not b.rd(1)&4
       assert not b.op(4)['cvalid']
      b.wr(18,1);b.stopped();b.wr(19,CLR);assert b.call(SNAP)['quiet'];cases+=1
      print('PASS WNS1',h,c,mode,'register operations',b.ops,flush=True)
     finally:b.close()
  print('PASS',cases,'RTL profile/phase/clock cases')
if __name__=='__main__':main()
