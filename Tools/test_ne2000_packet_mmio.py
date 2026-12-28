#!/usr/bin/env python3
"""Offline ordinary packet protected register adapter, controlled mailbox."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
TOP="atlas_ne2000_packet_mmio";TB="tb_ne2000_packet_mmio"
MUTANTS={
 "ignore_auth":("!rst&&!ingress_fence&&service_authorized&&lease_token!=0","!rst&&!ingress_fence&&lease_token!=0"),
 "ignore_lease_change":("lease_token==lease_q&&authorized_session==session_q","authorized_session==session_q"),
 "ignore_session_change":("lease_token==lease_q&&authorized_session==session_q","lease_token==lease_q"),
 "held_request_repeats":("assign bus_req_ready=allowed&&armed&&!rsp_pending;","assign bus_req_ready=allowed&&!rsp_pending;"),
 "leak_response":("assign bus_rsp_rdata=bus_rsp_valid?rsp_data_q:32'b0;","assign bus_rsp_rdata=rsp_data_q;"),
 "partial_write":("wire full_word=bus_req_byteenable==4'hf;","wire full_word=1'b1;"),
 "incomplete_stage":("wire complete_stage=(&stage_mask)&&stage_data[191:183]==0;","wire complete_stage=stage_data[191:183]==0;"),
 "padding_ignored":("wire complete_stage=(&stage_mask)&&stage_data[191:183]==0;","wire complete_stage=(&stage_mask);"),
 "wrong_session":("state==IDLE&&authorized_session!=0&&stage_data[179:116]==authorized_session;","state==IDLE&&authorized_session!=0;"),
 "valid_without_ready":("assign h_req_valid=submit&&h_req_ready;","assign h_req_valid=submit;"),
 "duplicate_overwrite":("stage_offset&&stage_kind!=NONE&&!stage_mask[stage_index]","stage_offset&&stage_kind!=NONE"),
 "keep_partial_stage":("stage_kind<=NONE;stage_mask<=0;stage_data<=0;\n            captured<=0;","if(rst)begin stage_kind<=NONE;stage_mask<=0;stage_data<=0;end\n            captured<=0;"),
 "keep_stale_snapshot":("captured<=0;snap_state<=IDLE;snap_request<=0;snap_response<=0;","if(rst)begin captured<=0;snap_state<=IDLE;snap_request<=0;snap_response<=0;end"),
 "snapshot_not_frozen":("wire [191:0] snap_rsp_words={6'b0,snap_response};","wire [191:0] snap_rsp_words={6'b0,retained_response};"),
 "early_release":("assign h_rsp_ready=ack;","assign h_rsp_ready=ack||(control_write&&bus_req_wdata==3);"),
 "incomplete_read_ack":("snap_state==REPLY&&snap_response_valid&&(&read_mask)&&","snap_state==REPLY&&snap_response_valid&&"),
 "wrong_request_ack":("stage_data[182:0]==retained_request&&snap_request==retained_request&&","snap_request==retained_request&&"),
 "no_live_check":("snap_response==retained_response&&exact_live;","snap_response==retained_response&&h_rsp_valid;"),
 "ignore_echo":("if(echo_matches)begin","if(1'b1)begin"),
 "ignore_wait_loss":("WAIT_REPLY:if(h_drained)state<=LOST;","WAIT_REPLY:if(h_drained)state<=WAIT_REPLY;"),
 "allow_old_session_recover":("h_drained&&!h_rsp_valid&&authorized_session>retained_request[179:116];","h_drained&&!h_rsp_valid;"),
 "clear_history_on_recover":("LOST:if(recover)state<=IDLE;","LOST:if(recover)begin state<=IDLE;has_request<=0;end"),
}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path);p.add_argument("--yosys");p.add_argument("--mutations",action="store_true");a=p.parse_args()
 r=a.iverilog_root or HW.parent.parent/"toolchain/iverilog/usr"
 if r.exists():
  r=r.resolve();lib=r/"lib/x86_64-linux-gnu/ivl"
  cc=[str(r/"bin/iverilog"),"-B",str(lib)];vm=[str(r/"bin/vvp"),"-M",str(lib)]
 else:cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
 if not cc[0] or not vm[0]:p.error("Icarus required")
 src=HW/(TOP+".sv")
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  def run(path,bad=False):
   exe=t/"test.vvp"
   subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(path),str(HW/(TB+".sv"))],check=True)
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
   print(f"PASS {len(MUTANTS)} deliberate ordinary register defects rejected")
  if a.yosys:
   out=t/"netlist.json"
   cmd=f'read_verilog -sv "{src}"; hierarchy -check -top {TOP}; proc; opt; check -assert; scc -expect 0; write_json "{out}"'
   subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
   cells=json.loads(out.read_text())["modules"][TOP]["cells"]
   assert not any("latch" in c["type"] for c in cells.values())
   print("PASS generic synthesis: no undriven signals, loops or latches")
if __name__=="__main__":main()
