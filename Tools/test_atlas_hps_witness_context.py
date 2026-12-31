"""Exact HPS-local ADW1 association from acknowledged real WNS1 SNAP.
No raw async CPU data copied into HPS; default profile exposes no hint.
"""
import argparse,subprocess,tempfile,struct,os
from pathlib import Path
from test_atlas_file_hps_bulk_bridge import BulkBus,make_frame
from test_atlas_file_hps_bridge import ROOT,ARM,SNAP,CLAIM,PUBLISH,READY,IDLE,GO,CLR
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'rtl';n=0
  raw=bytes((i*73+19)&255 for i in range(564));rsp=bytes((i*19+5)&255 for i in range(124));tag=(0x1234567887654321,0x76543210fedcba98,7)
  for h,c in [(3,5),(7,2),(2,9)]:
   for enabled in (0,1):
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_file_hps_bulk_bridge',f'-Ptb_file_hps_bulk_bridge.H_HALF={h}',f'-Ptb_file_hps_bulk_bridge.C_HALF={c}',f'-Ptb_file_hps_bulk_bridge.WITNESS_SNAP={enabled}','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_file_transport.sv','atlas_file_bulk_mover.sv')],os.environ.get('ATLAS_BULK_SOURCE',str(hw/'atlas_file_hps_bulk_bridge.sv')),str(hw/'tb_file_hps_bulk_bridge.sv')],check=True)
    b=BulkBus([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)])
    def ctx():
     return tuple(b.op(10,32+i)['data'] for i in range(7))
    def none():assert ctx()==(0,)*7
    try:
     b.op(9,8);none();b.stopped();b.op(5,tag[0],tag[1],tag[2]|0x10000);b.unstop();assert b.call(ARM,tag)['armed'];none()
     rid=make_frame(b,raw);b.call(CLAIM,tag,rid);none()
     assert struct.pack('<141I',*(b.rd(32+i) for i in range(141)))==raw;none()
     expected=(1,tag[0]&0xffffffff,tag[0]>>32,tag[1]&0xffffffff,tag[1]>>32,tag[2],rid)
     if enabled:
      seq=b.launch(SNAP);b.reply(seq,ack=False);none() # not yet ACKed
      b.wr(17,seq);b.poll(lambda q:q&2);assert ctx()==expected
      # Read-only data remains exact; new staging/GO invalidates before
      # a different snapshot can become visible.
      b.wr(8,0);none() # even a partial new stage invalidates prior context
      seq=b.launch(SNAP);b.reply(seq,ack=False);none()
      b.wr(17,seq);b.poll(lambda q:q&2);assert ctx()==expected
     else:none()
     b.wr(32,struct.unpack_from('<I',rsp)[0]);none()
     for i,w in enumerate(struct.unpack('<31I',rsp)[1:],1):b.wr(32+i,w)
     b.call(PUBLISH,tag,rid);none()
     assert struct.pack('<62H',*(b.op(4)['word'] for _ in range(62)))==rsp
     assert b.op(2,3)['phase']==IDLE
     b.call(SNAP);assert ctx()==(expected if enabled else (0,)*7)
     b.wr(18,1);none();b.stopped();b.wr(19,CLR);b.call(SNAP);none()
     print('PASS coherent HPS-local context profile',h,c,enabled,b.ops,flush=True);n+=1
    finally:b.close()
  print('PASS',n,'actual context profile/clock cases')
if __name__=='__main__':main()
