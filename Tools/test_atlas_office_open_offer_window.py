"""AOG1 relative stage window: ordered 12-word payload and exact CDC admission."""
import argparse,subprocess,tempfile,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTATIONS={
 'early-go':('count==12&&matching&&staged=={30\'d0,snapshot}', 'count!=0&&matching'),
 'reordered-words':('&&avs_address==count+FIRST',''),
 'narrow-write':("&&avs_byteenable==4'b1111;",';'),
 'simultaneous-read':('&&avs_write&&!avs_read&&','&&avs_write&&'),
 'unchecked-payload':("&&staged=={30'd0,snapshot}",''),
 'wrong-ack':('&&ok&&avs_writedata==nonce','&&ok'),
 'access-loss':('!h_access||!matching||fault','!matching||fault'),
 'inaccessible-read':('if(accessible&&avs_read','if(!reset&&up&&avs_read'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--mutations',action='store_true');a=p.parse_args()
 iv=a.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_office_open_offer_window'
 original=(hw/'atlas_office_open_offer_window.sv').read_text()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(name,source,h,c):
   (d/'dut.sv').write_text(source)
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,f'-P{top}.H={h}',f'-P{top}.C={c}','-o',str(d/'rtl'),str(hw/'atlas_ne2000_cdc_mailbox.sv'),str(hw/'atlas_office_open_offer_cdc.sv'),str(d/'dut.sv'),str(hw/(top+'.sv'))],check=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(d/'rtl')],capture_output=True,text=True,timeout=20)
   if name=='baseline':
    assert r.returncode==0 and re.search(r'PASS staged OPEN window H:C \d+:\d+ checks \d+',r.stdout),(r.stdout,r.stderr)
    print(r.stdout.splitlines()[0])
   else:
    assert r.returncode!=0 and 'FATAL' in r.stdout,(name,r.stdout,r.stderr)
    print('PASS mutant rejected:',name,r.stdout.splitlines()[0])
  for h,c in [(7,5),(3,11),(11,3)]:run('baseline',original,h,c)
  if a.mutations:
   for name,(old,new) in MUTATIONS.items():
    assert original.count(old)==1,(name,old);run(name,original.replace(old,new),7,5)
   print('PASS',len(MUTATIONS),'compiling staged-window mutations rejected')
if __name__=='__main__':main()
