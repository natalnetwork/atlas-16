"""Reject compiling AFSB stage/owner/accepted snapshot regressions."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
RTL={
 'read-before-ack':('h_phase==H_CAP_READ&&cap_return[1]','(h_phase==H_CAP_READ||h_phase==H_CAP_WAIT)&&cap_return[1]'),
 'wrong-index':('avs_address==32+cap_count&&avs_read','avs_read'),
 'early-publish':('&&cap_count==141&&rsp_count==31&&same_frame','&&same_frame'),
 'wrong-frame':('&&same_frame&&cap_return[1]','&&cap_return[1]'),
 'wrong-ack':('&&avs_writedata==h_reply[255:224]',''),
 'owner-mask':('&&cap_return[1]&&cap_count<141','&&cap_count<141'),
}
C={
 'skip-capture-count':('return counts(l,141,0)?0:-1;','return 0;','bad_capture_counter'),
 'skip-response-count':('if(!counts(l,141,31)||!transaction','if(!transaction','bad_response_counter'),
 'skip-consistency':('memcmp(a,b,sizeof a)||','', 'changed_snapshot_word'),
 'ignore-sequence':('a[0]!=seq||','', 'wrong_snapshot_seq'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);args=p.parse_args()
 iv=str(args.iverilog_root.resolve())
 rtl=(ROOT/'Hardware/atlas_file_hps_bulk_bridge.sv').read_text();c=(ROOT/'Software/tools/atlas_file_hps_link.c').read_text()
 rcmd=[sys.executable,str(HERE/'test_atlas_file_hps_bulk_bridge.py'),'--iverilog-root',iv,'--ratio','3','5']
 ccmd=[sys.executable,str(HERE/'test_atlas_file_hps_bulk_link.py'),'--iverilog-root',iv,'--ratio','3','5','--case']
 with tempfile.TemporaryDirectory() as td:
  def rejected(name,src,old,new,cmd,env,suffix):
   assert src.count(old)==1,(name,src.count(old))
   base=subprocess.run(cmd,capture_output=True,text=True,timeout=60);assert base.returncode==0,(name,base.stdout,base.stderr)
   file=Path(td)/(name+suffix);file.write_text(src.replace(old,new,1))
   z=subprocess.run(cmd,env=os.environ|{env:str(file)},capture_output=True,text=True,timeout=60)
   assert z.returncode!=0 and 'AssertionError' in z.stderr and 'CalledProcessError' not in z.stderr and 'error:' not in z.stderr,(name,z.stdout,z.stderr)
   print('REJECT',name,flush=True)
  for n,(a,b) in RTL.items():rejected(n,rtl,a,b,rcmd,'ATLAS_BULK_SOURCE','.sv')
  for n,(a,b,case) in C.items():rejected(n,c,a,b,[*ccmd,case],'ATLAS_HPS_LINK_SOURCE','.c')
 print('PASS',len(RTL)+len(C),'compiling regressions rejected',flush=True)
if __name__=='__main__':main()
