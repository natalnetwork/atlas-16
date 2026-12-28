#!/usr/bin/env python3
"""Offline protected relative administrative registers + actual retained owner."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
TOP="atlas_ne2000_admin_mmio";TB="tb_ne2000_admin_mmio"
MUTANTS={
 "no_auth_fence":("assign owner_fence=ingress_fence||!service_authorized;","assign owner_fence=ingress_fence;"),
 "ignore_lifetime":("lease_lifetime==view_lifetime&&lease_generation==view_generation","lease_generation==view_generation"),
 "ignore_generation":("lease_lifetime==view_lifetime&&lease_generation==view_generation","lease_lifetime==view_lifetime"),
 "no_low_valid":("assign bus_req_ready=allowed&&armed&&!rsp_pending;","assign bus_req_ready=allowed&&!rsp_pending;"),
 "reply_valid_leak":("assign bus_rsp_valid=allowed&&rsp_pending;","assign bus_rsp_valid=rsp_pending;"),
 "reply_data_leak":("assign bus_rsp_rdata=bus_rsp_valid?rsp_data_q:32'b0;","assign bus_rsp_rdata=rsp_data_q;"),
 "partial_writes":("wire full_word=bus_req_byteenable==4'hf;","wire full_word=1'b1;"),
 "incomplete_submit":("wire complete_stage=(&stage_mask)&&stage_data[223:195]==0;","wire complete_stage=stage_data[223:195]==0;"),
 "padding_ignored":("wire complete_stage=(&stage_mask)&&stage_data[223:195]==0;","wire complete_stage=(&stage_mask);"),
 "duplicate_overwrite":("stage_offset&&stage_kind!=NONE&&!stage_mask[stage_index]","stage_offset&&stage_kind!=NONE"),
 "keep_stale_stage":("stage_kind<=NONE;stage_mask<=0;stage_data<=0;\n            captured<=0","if(rst)begin stage_kind<=NONE;stage_mask<=0;stage_data<=0;end\n            captured<=0"),
 "keep_stale_snapshot":("captured<=0;snapshot_data<=0;armed<=0;","if(rst)begin captured<=0;snapshot_data<=0;end armed<=0;"),
 "uncaptured_reads":("snapshot_offset&&captured","snapshot_offset"),
 "live_torn_view":("rsp_data_q<=snapshot_data[snapshot_index*32+:32];","rsp_data_q<=live_snapshot[snapshot_index*32+:32];"),
 "opaque_reply_padding":("19'b0,view_response,29'b0,view_key,","19'b1,view_response,29'b0,view_key,"),
 "false_success":("rsp_error_q<=!((offer_valid&&offer_ready)||(retire_valid&&retire_ready));","rsp_error_q<=0;"),
 "wrong_key_pack":("assign retire_key=stage_data[194:0];","assign retire_key={1'b0,stage_data[193:0]};"),
 "wrong_last_pack":("assign offer_expected_last=stage_data[191:128];","assign offer_expected_last=stage_data[127:64];"),
}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path);p.add_argument("--yosys");p.add_argument("--mutations",action="store_true");a=p.parse_args()
 r=a.iverilog_root or HW.parent.parent/"toolchain/iverilog/usr"
 if r.exists():
  r=r.resolve();lib=r/"lib/x86_64-linux-gnu/ivl"
  cc=[str(r/"bin/iverilog"),"-B",str(lib)];vm=[str(r/"bin/vvp"),"-M",str(lib)]
 else:cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
 if not cc[0] or not vm[0]:p.error("Icarus required")
 src=HW/(TOP+".sv");owner=HW/"atlas_ne2000_admin_owner.sv"
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  def run(path,bad=False):
   exe=t/"test.vvp"
   subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(owner),str(path),str(HW/(TB+".sv"))],check=True)
   r=subprocess.run(vm+[str(exe)],capture_output=True,text=True,timeout=30)
   if bad:
    assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
    print(r.stdout.splitlines()[0])
   else:print(r.stdout,end="");r.check_returncode()
  run(src)
  if a.mutations:
   base=src.read_text()
   for n,(old,new) in MUTANTS.items():
    assert base.count(old)==1,(n,old)
    mutant=t/(n+".sv");mutant.write_text(base.replace(old,new));print("Reject",n,flush=True);run(mutant,True)
   print(f"PASS {len(MUTANTS)} deliberate admin register defects rejected")
  if a.yosys:
   out=t/"netlist.json"
   cmd=f'read_verilog -sv "{src}"; hierarchy -check -top {TOP}; proc; opt; check -assert; scc -expect 0; write_json "{out}"'
   subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
   cells=json.loads(out.read_text())["modules"][TOP]["cells"]
   assert not any("latch" in c["type"] for c in cells.values())
   print("PASS generic synthesis: no undriven nets, loops or latches")
if __name__=="__main__":main()
