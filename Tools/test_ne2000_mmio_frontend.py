#!/usr/bin/env python3
"""Actual independent administrative and ordinary MMIO ports + real NIC."""
import argparse,subprocess,tempfile,shutil,zlib,json
from pathlib import Path
from test_ne2000_admin_mmio_frontend import FILES as ADMIN_FILES,HW
TOP="atlas_ne2000_mmio_frontend";TB="tb_ne2000_mmio_frontend"
FILES=(*ADMIN_FILES,"atlas_ne2000_admin_mmio_frontend","atlas_ne2000_packet_mmio")
MUTANTS={
 "wrong_packet_clock":(".clk(h_clk),.rst(rst),.ingress_fence(h_ingress_fence)",".clk(a_clk),.rst(rst),.ingress_fence(h_ingress_fence)"),
 "ignore_packet_fence":(".ingress_fence(h_ingress_fence)",".ingress_fence(1'b0)"),
 "ignore_packet_auth":(".service_authorized(h_service_authorized)",".service_authorized(1'b1)"),
 "wrong_session_authority":(".authorized_session(h_authorized_session)",".authorized_session(64'h100000001)"),
 "wrong_token_bits":(".h_req_token(h_req_payload[115:52])",".h_req_token(h_req_payload[116:53])"),
 "wrong_reply_index":("h_rsp_op,h_rsp_index,h_rsp_accepted","h_rsp_op,{h_rsp_index[14:0],1'b0},h_rsp_accepted"),
 "drop_drain_observation":(".h_rsp_payload(h_rsp_payload),.h_drained(h_drained)",".h_rsp_payload(h_rsp_payload),.h_drained(1'b0)"),
}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path);p.add_argument("--mutations",action="store_true");p.add_argument("--yosys");a=p.parse_args()
 r=a.iverilog_root or HW.parent.parent/"toolchain/iverilog/usr"
 if r.exists():
  r=r.resolve();lib=r/"lib/x86_64-linux-gnu/ivl"
  cc=[str(r/"bin/iverilog"),"-B",str(lib)];vm=[str(r/"bin/vvp"),"-M",str(lib)]
 else:cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
 if not cc[0] or not vm[0]:p.error("Icarus required")
 src=HW/(TOP+".sv")
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54));packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
  (t/"packet.hex").write_text(packet.hex("\n")+"\n")
  def run(path,bad=False):
   exe=t/"test.vvp"
   subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(path)]+[str(HW/(x+".sv")) for x in (*FILES,TB)],check=True)
   r=subprocess.run(vm+[str(exe)],cwd=t,capture_output=True,text=True,timeout=240)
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
   print(f"PASS {len(MUTANTS)} deliberate dual MMIO NIC binding defects rejected")
  if a.yosys:
   out=t/"shape.json"
   cmd="read_verilog -sv "+" ".join(f'"{q.resolve()}"' for q in (src,*[HW/(x+".sv") for x in FILES]))
   cmd+=f'; hierarchy -check -top {TOP}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{out}"'
   subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=120)
   mod=json.loads(out.read_text())["modules"][TOP];cells=mod["cells"]
   assert not any("latch" in c["type"] for c in cells.values())
   print("PASS generic actual dual MMIO NIC hierarchy no latches, loops or undriven nets")
if __name__=="__main__":main()
