#!/usr/bin/env python3
"""Actual retained NIC with protected relative admin register adapter."""
import argparse,subprocess,tempfile,shutil,zlib,json
from pathlib import Path
import test_ne2000_retained_frontend as retained
import test_ne2000_host_cdc_frontend as cdc
TOP="atlas_ne2000_admin_mmio_frontend";TB="tb_ne2000_admin_mmio_frontend"
FILES=(*cdc.FILES,"atlas_ne2000_retained_frontend","atlas_ne2000_admin_mmio")
HW=cdc.HW
MUTANTS={
 "no_protected_fence":(".ingress_fence(owner_fence)",".ingress_fence(ingress_fence)"),
 "ignore_service_auth":(".service_authorized(service_authorized)",".service_authorized(1'b1)"),
 "wrong_admin_clock":(".clk(a_clk),.rst(rst),.ingress_fence(ingress_fence)",".clk(h_clk),.rst(rst),.ingress_fence(ingress_fence)"),
 "wrong_generation":(".lease_generation(lease_generation)",".lease_generation(64'd1)"),
 "no_hps_loss":(".hps_reset_active(hps_reset_active)",".hps_reset_active(1'b0)"),
 "no_packet_loss":(".service_loss(service_loss)",".service_loss(1'b0)"),
 "fake_peer_proof":(".peer_reset_confirmed(peer_reset_confirmed)",".peer_reset_confirmed(1'b1)"),
 "wrong_trusted_generation":("assign trusted_generation=view_generation;","assign trusted_generation=64'd1;"),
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
   r=subprocess.run(vm+[str(exe)],cwd=t,capture_output=True,text=True,timeout=180)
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
   print(f"PASS {len(MUTANTS)} deliberate MMIO NIC binding defects rejected")
  if a.yosys:
   out=t/"shape.json"
   cmd="read_verilog -sv "+" ".join(f'"{q.resolve()}"' for q in (src,*[HW/(x+".sv") for x in FILES]))
   cmd+=f'; hierarchy -check -top {TOP}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{out}"'
   subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=120)
   mod=json.loads(out.read_text())["modules"][TOP];cells=mod["cells"]
   assert not any("latch" in c["type"] for c in cells.values())
   print("PASS generic actual MMIO NIC hierarchy no latches, loops or undriven nets")
if __name__=="__main__":main()
