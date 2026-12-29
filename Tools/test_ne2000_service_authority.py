#!/usr/bin/env python3
"""Managed source authority + actual tagged gate/packet adapter; mutation/synthesis."""
from pathlib import Path
import argparse, shutil, subprocess, tempfile
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware';TOOL=ROOT.parent/'toolchain/iverilog/usr'
TOP='tb_ne2000_service_authority';GATE=HW/'atlas_ne2000_service_authority.sv';PEER=HW/'atlas_ne2000_packet_mmio.sv';INGRESS=HW/'atlas_ne2000_packet_ingress_gate.sv'
MUTANTS=[
 ('stale-lifetime-grant','grant_lifetime==boot_lifetime&&',''),
 ('stale-lease-grant','grant_expected_lease==last_lease&&',''),
 ('stale-session-grant','grant_session==current_session',"1'b1"),
 ('skip-arm','&&!active_q&&armed_q&&!lease_exhausted','&&!active_q&&!lease_exhausted'),
 ('held-invalid-rearm','||active_q||grant_valid)armed_q<=0','||active_q||allocate)armed_q<=0'),
 ('allow-wrap','&&armed_q&&!lease_exhausted&&grant_exact','&&armed_q&&grant_exact'),
 ('skip-settle','active_q&&!settle_q&&live','active_q&&live'),
 ('no-immediate-fence','!rst&&!external_fence&&!authority_fault&&current_session_valid','!rst&&!authority_fault&&current_session_valid'),
 ('ignore-withdrawal','!authority_fault&&current_session_valid','!authority_fault'),
 ('ignore-session-change','source_ok&&current_session==authorized_session','source_ok'),
 ('allow-regression','current_session==0||current_session<session_high','current_session==0'),
 ('no-sticky-fault','if(bad_lifetime||bad_session)fault_q<=1;','fault_q<=0;'),
 ('reuse-lease',"lease_token<=last_lease+64'd1;",'lease_token<=last_lease;'),
]
def run(gate,work,success):
    lib=TOOL/'lib/x86_64-linux-gnu/ivl';cc=[str(TOOL/'bin/iverilog'),'-B',str(lib)] if (TOOL/'bin/iverilog').exists() else [shutil.which('iverilog') or 'iverilog']
    vm=[str(TOOL/'bin/vvp'),'-M',str(lib)] if (TOOL/'bin/vvp').exists() else [shutil.which('vvp') or 'vvp']
    path=work/'sim';subprocess.run([*cc,'-g2012','-s',TOP,'-o',str(path),str(HW/(TOP+'.sv')),str(PEER),str(INGRESS),str(gate)],check=True)
    r=subprocess.run([*vm,str(path)],capture_output=True,text=True,timeout=10)
    if success:assert r.returncode==0 and 'PASS managed' in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
    else:assert r.returncode!=0 and 'check failed line' in r.stdout,(r.returncode,r.stdout,r.stderr)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mutations',action='store_true');p.add_argument('--yosys');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='atlas-ne-authority-') as d:
        work=Path(d);run(GATE,work,True)
        if a.mutations:
            src=GATE.read_text();m=work/GATE.name
            for name,before,after in MUTANTS:
                assert src.count(before)==1,(name,before);m.write_text(src.replace(before,after,1));run(m,work,False);print('REJECT',name)
            print('PASS',len(MUTANTS),'authority mutants rejected')
        if a.yosys:
            script=f'read_verilog -sv {GATE}; hierarchy -check -top atlas_ne2000_service_authority; proc; opt; check -assert; scc -expect 0; stat'
            subprocess.run([a.yosys,'-Q','-T','-p',script],check=True)
if __name__=='__main__':main()
