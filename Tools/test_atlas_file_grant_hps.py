"""Directed real RTL HPS grant crossing and compiling fault mutations."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTATIONS={
 'omit-mask':('||stage_mask!=7\'h7f',''),
 'duplicate-stage':('||stage_mask[avs_address-8]',''),
 'partial-write':('if(!full_write)illegal_write=1;','if(!avs_write)illegal_write=1;'),
 'wrong-go-seq':('||stage_seq!=seq_next',''),
 'wrong-ack':('&&avs_writedata==h_reply[208:177]',''),
 'stop-mask':('.live(transport_live&&!d_stop&&!cpu_inhibit)','.live(transport_live&&!cpu_inhibit)'),
 'cpu-reset-inhibit':('else if(!d_up||cpu_rst)cpu_inhibit<=1;','else if(!d_up)cpu_inhibit<=1;'),
 'drop-access':('||!h_access||!h_up','||!h_up'),
 'wrong-accepted-epoch':("install_pulse?d_payload[175:0]:176'd0","install_pulse?(d_payload[175:0]^176'd1):176'd0"),
}
def run(iv,src,ratio):
 lib=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim'
  c=subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_file_grant_hps',
    f'-Ptb_atlas_file_grant_hps.H_HALF={ratio[0]}',f'-Ptb_atlas_file_grant_hps.C_HALF={ratio[1]}',
    str(ROOT/'Hardware/tb_atlas_file_grant_hps.sv'),str(src),
    str(ROOT/'Hardware/atlas_file_grant_echo.sv'),str(ROOT/'Hardware/atlas_ne2000_cdc_mailbox.sv'),'-o',str(exe)],capture_output=True,text=True)
  assert c.returncode==0,(c.stdout,c.stderr)
  return subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=20)
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--no-mutations',action='store_true');a=p.parse_args()
 iv=a.iverilog_root.resolve();src=ROOT/'Hardware/atlas_file_grant_hps.sv'
 results={};failed=[]
 for ratio in [(3,5),(5,3),(1,8),(8,1),(4,7),(7,4)]:
  r=run(iv,src,ratio);print(r.stdout,end='');assert r.returncode==0,(ratio,r.stdout,r.stderr)
  match=re.search(r'checks=(\d+) grants=(\d+)',r.stdout);assert match
  results[f'{ratio[0]}:{ratio[1]}']={'checks':int(match[1]),'observed_installs':int(match[2])}
 if not a.no_mutations:
  text=src.read_text()
  with tempfile.TemporaryDirectory() as td:
   for name,(before,after) in MUTATIONS.items():
    assert text.count(before)==1,(name,text.count(before))
    m=Path(td)/(name+'.sv');m.write_text(text.replace(before,after,1))
    r=run(iv,m,(3,5))
    assert r.returncode!=0,('mutation survived',name,r.stdout)
    assert 'FATAL:' in r.stdout,(name,r.stdout,r.stderr)
    print('REJECT',name,r.stdout.splitlines()[0],flush=True);failed.append(name)
 report=dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),ratios=results,checks=sum(v['checks'] for v in results.values()),rejected_mutations=failed)
 if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
 print('PASS DOS2ab',report,flush=True)
if __name__=='__main__':main()
