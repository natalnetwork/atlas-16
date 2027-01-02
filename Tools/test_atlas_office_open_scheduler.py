"""Source-only one-shot CPU-domain OPEN scheduler; test and compiling mutants.
No physical map/CDC or ROM-image authority.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTATIONS={
    'no-post-rearm':('&&post_rearmed&&gate_free','&&gate_free'),
    'no-closed-result':('&&result_closed&&grant_live','&&grant_live'),
    'no-selected-job':('&&dispatch_selected&&!withdrawn','&&!withdrawn'),
    'wrong-context':('&&offer_context==live_context&&offer_grant','&&offer_grant'),
    'wrong-grant':('offer_grant==live_grant)begin','1\'b1)begin'),
    'save-admitted':('==2&&!offer_context[64]&&','==2&&'),
    'wrong-address':("&&cpu_addr==16'(BASE)",""),
    'wrong-page':('&&!irq_context&&cpu_page==0','&&!irq_context'),
    'allow-rmw':('&&cpu_ri&&!cpu_wi&&cpu_pc','&&cpu_ri&&cpu_pc'),
    'allow-irq':('cpu_retire&&!irq_context&&cpu_page','cpu_retire&&cpu_page'),
    'stale-serial':('offer_context[63:32]>serial_high&&',''),
    'stale-ticket':('offer_context[31:0]>ticket_high&&',''),
    'stale-lease':('&&offer_grant[127:64]>lease_high',''),
    'stale-epoch':('offer_grant[63:32]>epoch_high&&',''),
    'stale-version':('offer_grant[31:0]>version_high&&',''),
    'stale-owner':('&&(!serial_high||offer_domain==domain_high)',''),
    'skip-branch-address':("state==BRANCH_A&&cpu_pc==15'(READ_PC+1)","state==BRANCH_A"),
    'skip-branch-instruction':("state==BRANCH_J&&cpu_pc==15'(READ_PC+2)","state==BRANCH_J"),
    'never-timeout':("wait_count>=32'(WAIT_LIMIT-1)","1'b0"),
    'unchanged-bank':('&&live_context[65]!=held_ctx[65]',''),
    'wrong-delivery':('&&delivery_context==held_ctx',''),
    'no-joint-drain':('withdrawn&&drained&&!grant_live','withdrawn&&!grant_live'),
    'loss-before-delivery':('if(!active_live)state<=FENCED;','if(1\'b0)state<=FENCED;'),
}
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--mutations',action='store_true');a=p.parse_args()
    iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
    original=(hw/'atlas_office_open_scheduler.sv').read_text()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(name,src):
            (d/'dut.sv').write_text(src)
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s','tb_atlas_office_open_scheduler','-o',str(d/'rtl'),str(d/'dut.sv'),str(hw/'tb_atlas_office_open_scheduler.sv')],check=True)
            r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(d/'rtl')],capture_output=True,text=True,timeout=10)
            if name=='baseline':assert r.returncode==0 and '245 checks' in r.stdout,(r.stdout,r.stderr);print(r.stdout,end='')
            else:assert r.returncode!=0 and 'FATAL' in r.stdout,(name,r.stdout,r.stderr);print('PASS mutant rejected:',name,r.stdout.splitlines()[0])
        run('baseline',original)
        if a.mutations:
            for k,(old,new) in MUTATIONS.items():
                assert original.count(old)==1,(k,old)
                run(k,original.replace(old,new))
            print('PASS',len(MUTATIONS),'compiling mutants rejected')
if __name__=='__main__':main()
