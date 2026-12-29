#!/usr/bin/env python3
"""Tagged ingress gate + actual packet adapter; optional mutation/synthesis."""
from pathlib import Path
import argparse, shutil, subprocess, tempfile
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware';TOOL=ROOT.parent/'toolchain/iverilog/usr'
TOP='tb_ne2000_packet_ingress_gate';GATE=HW/'atlas_ne2000_packet_ingress_gate.sv';PEER=HW/'atlas_ne2000_packet_mmio.sv'
MUTANTS=[
 ('stale-request-ready','allowed&&req_exact&&!busy_q&&down_req_ready','allowed&&!busy_q&&down_req_ready'),
 ('stale-request-forward','allowed&&req_exact&&!busy_q&&req_valid','allowed&&!busy_q&&req_valid'),
 ('wrong-response-reader','allowed&&busy_q&&owner_live&&rsp_exact&&down_rsp_valid','allowed&&busy_q&&owner_live&&down_rsp_valid'),
 ('wrong-response-consume','rsp_valid&&rsp_ready','down_rsp_valid&&rsp_ready'),
 ('reuse-revoked-grant','same_grant&&!revoked_q','same_grant'),
 ('allow-lower-lease','lease_token>last_lease&&authorized_session>=last_session','lease_token!=last_lease&&authorized_session>=last_session'),
 ('allow-regressed-session','lease_token>last_lease&&authorized_session>=last_session','lease_token>last_lease'),
 ('skip-stable-identity','authority_nonzero&&stable&&','authority_nonzero&&'),
 ('skip-adapter-fence','adapter_fence=!allowed','adapter_fence=rst'),
 ('forward-while-held','allowed&&req_exact&&!busy_q&&req_valid','allowed&&req_exact&&req_valid'),
]
def run(gate,work,success):
    lib=TOOL/'lib/x86_64-linux-gnu/ivl';cc=[str(TOOL/'bin/iverilog'),'-B',str(lib)] if (TOOL/'bin/iverilog').exists() else [shutil.which('iverilog') or 'iverilog']
    vm=[str(TOOL/'bin/vvp'),'-M',str(lib)] if (TOOL/'bin/vvp').exists() else [shutil.which('vvp') or 'vvp']
    path=work/'sim';subprocess.run([*cc,'-g2012','-s',TOP,'-o',str(path),str(HW/(TOP+'.sv')),str(PEER),str(gate)],check=True)
    r=subprocess.run([*vm,str(path)],capture_output=True,text=True,timeout=10)
    if success:assert r.returncode==0 and 'PASS tagged' in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
    else:assert r.returncode!=0 and 'check failed line' in r.stdout,(r.returncode,r.stdout,r.stderr)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mutations',action='store_true');p.add_argument('--yosys');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='atlas-ne-gate-') as d:
        work=Path(d);run(GATE,work,True)
        if a.mutations:
            src=GATE.read_text();m=work/GATE.name
            for name,before,after in MUTANTS:
                assert src.count(before)==1,(name,before);m.write_text(src.replace(before,after,1));run(m,work,False);print('REJECT',name)
            print('PASS',len(MUTANTS),'gate mutants rejected')
        if a.yosys:
            script=f'read_verilog -sv {GATE}; hierarchy -check -top atlas_ne2000_packet_ingress_gate; proc; opt; check -assert; scc -expect 0; stat'
            subprocess.run([a.yosys,'-Q','-T','-p',script],check=True)
if __name__=='__main__':main()
