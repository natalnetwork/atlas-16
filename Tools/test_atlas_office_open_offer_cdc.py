"""Trusted selected-job offer CDC, clock-ratio and compiling mutations."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTATIONS={
 'host-replay':('&&h_nonce>h_last',''),
 'host-save':('x[73:66]==2&&!x[64]&&','x[73:66]==2&&'),
 'wrong-context':('d_context==c_context&&d_grant','d_grant'),
 'wrong-grant':('&&d_grant==c_grant&&','&&'),
 'unready-scheduler':('&&c_scheduler_ready&&','&&'),
 'cpu-live-loss':('!c_fenced&&c_live&&c_scheduler_ready','!c_fenced&&c_scheduler_ready'),
 'no-host-loss-mask':('||(h_pending&&!h_current)',''),
 'idle-payload':("c_offer_valid?d_context:'0","d_context"),
 'wrong-nonce':('h_rsp_valid?h_qnonce:0','h_rsp_valid?h_qnonce+1:0'),
}
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--mutations',action='store_true');p.add_argument('--source-dir',type=Path);p.add_argument('--hw-dir',type=Path);a=p.parse_args()
    iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=a.hw_dir or ROOT/'Hardware';src=a.source_dir or hw;top='tb_atlas_office_open_offer_cdc'
    original=(src/'atlas_office_open_offer_cdc.sv').read_text()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(name,s,h,c,checks=None):
            (d/'dut.sv').write_text(s)
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,f'-P{top}.H={h}',f'-P{top}.C={c}','-o',str(d/'rtl'),str(hw/'atlas_ne2000_cdc_mailbox.sv'),str(d/'dut.sv'),str(src/(top+'.sv'))],check=True)
            r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(d/'rtl')],capture_output=True,text=True,timeout=10)
            if name=='baseline':assert r.returncode==0 and f'checks {checks}' in r.stdout,(r.stdout,r.stderr);print(r.stdout,end='')
            else:assert r.returncode!=0 and 'FATAL' in r.stdout,(name,r.stdout,r.stderr);print('PASS mutant rejected:',name,r.stdout.splitlines()[0])
        for h,c,checks in [(7,5,412),(3,11,267),(11,3,716)]:run('baseline',original,h,c,checks)
        if a.mutations:
            for name,(old,new) in MUTATIONS.items():
                assert original.count(old)==1,(name,old);run(name,original.replace(old,new),7,5)
            print('PASS',len(MUTATIONS),'compiling selected-offer CDC mutants rejected')
if __name__=='__main__':main()
