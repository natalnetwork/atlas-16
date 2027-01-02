"""Dedicated actor register policy and compiling negative RTL mutations."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTATIONS={
    'unqualified-actor':('state==ACTIVE&&active_live&&actor_attempt','state==ACTIVE&&actor_attempt'),
    'wrong-page':('&&!irq_context&&cpu_page==2&&','&&!irq_context&&'),
    'wrong-pc':("cpu_pc==15'(ACTOR_ENTRY_PC)","1'b1"),
    'allow-rmw':('actor_attempt&&cpu_ri&&!cpu_wi','actor_attempt&&cpu_ri'),
    'allow-irq':('cpu_ri&&!cpu_wi&&!irq_context&&cpu_page==2','cpu_ri&&!cpu_wi&&cpu_page==2'),
    'return-first':("actor_entry_seen&&!actor_return_seen&&cpu_pc==15'(ACTOR_RETURN_PC)","!actor_return_seen&&cpu_pc==15'(ACTOR_RETURN_PC)"),
    'duplicate-entry':("!actor_entry_seen&&cpu_pc==15'(ACTOR_ENTRY_PC)","cpu_pc==15'(ACTOR_ENTRY_PC)"),
    'duplicate-return':("actor_entry_seen&&!actor_return_seen&&cpu_pc==15'(ACTOR_RETURN_PC)","actor_entry_seen&&cpu_pc==15'(ACTOR_RETURN_PC)"),
    'missing-actor':('(!ACTOR_ENABLED||(actor_entry_seen&&actor_return_seen))&&gate_free','gate_free'),
    'stale-receiver':('(state==ACTIVE||state==COMPLETE)&&active_live','(state==ACTIVE||state==COMPLETE)'),
}
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--mutations',action='store_true');a=p.parse_args()
    iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
    original=(hw/'atlas_office_open_scheduler.sv').read_text()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(name,src):
            (d/'dut.sv').write_text(src)
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s','tb_atlas_office_open_actor','-o',str(d/'rtl'),str(d/'dut.sv'),str(hw/'tb_atlas_office_open_actor.sv')],check=True)
            r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(d/'rtl')],capture_output=True,text=True,timeout=10)
            if name=='baseline':assert r.returncode==0 and '98 checks' in r.stdout,(r.stdout,r.stderr);print(r.stdout,end='')
            else:assert r.returncode!=0 and 'FATAL' in r.stdout,(name,r.stdout,r.stderr);print('PASS mutant rejected:',name,r.stdout.splitlines()[0])
        run('baseline',original)
        if a.mutations:
            for k,(old,new) in MUTATIONS.items():
                assert original.count(old)==1,(k,old);run(k,original.replace(old,new))
            print('PASS',len(MUTATIONS),'compiling actor mutants rejected')
if __name__=='__main__':main()
