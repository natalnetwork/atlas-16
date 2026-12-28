#!/usr/bin/env python3
"""Real NE2000, complete ordinary envelope CDC, supervisor in NIC domain."""
import test_ne2000_host_envelope_frontend as envelope

envelope.FILES=(*envelope.FILES,"atlas_ne2000_host_envelope_frontend","atlas_ne2000_cdc_mailbox")
# Reuse its runner and exact packet fixture, switch the top/fixture and source.
from pathlib import Path
import argparse, json, shutil, subprocess, tempfile, zlib

HW=envelope.HW
FILES=envelope.FILES
TOP="atlas_ne2000_host_cdc_frontend"
TB="tb_ne2000_host_cdc_frontend"
MUTANTS={
    "no_host_stop":(".h_stop(!h_control_up||!run_sync[1])",".h_stop(1'b0)"),
    "premature_ack":("else if(h_drained)ack<=0;","else ack<=0;"),
    "skip_start_ack":("START:if(ack_sync[1])","START:if(1'b1)"),
    "destination_only_stop":("state==STOPPED&&d_drained","d_drained"),
    "ungated_open":("peer_reset_confirmed&&proof_armed&&stop&&drained","peer_reset_confirmed&&proof_armed"),
    "stale_peer_proof":("peer_reset_confirmed&&proof_armed&&stop&&drained","peer_reset_confirmed&&stop&&drained"),
    "loss_no_revoke":(".quiesce(quiesce||transport_reset)",".quiesce(quiesce)"),
    "loss_resets_nic":(".clk(clk),.rst(rst),.quiesce",".clk(clk),.rst(mailbox_reset),.quiesce"),
    "truncate_session":(".h_req_session(d_req_payload[179:116])",".h_req_session({32'b0,d_req_payload[147:116]})"),
    "wrong_response_index":(".h_rsp_index(d_rsp_payload[50:35])",".h_rsp_index(d_rsp_payload[49:34])"),
}
def run(cc,vv,source,path,negative=False):
    out=path/"nic_cdc"
    subprocess.run(cc+["-g2012","-s",TB,"-o",str(out),str(source)]
        +[str(HW/(x+".sv")) for x in (*FILES,TB)],check=True)
    r=subprocess.run(vv+[str(out)],cwd=path,capture_output=True,text=True,timeout=180)
    if negative:
        assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
        print(r.stdout.splitlines()[0])
    else:
        print(r.stdout,end="");r.check_returncode()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--yosys")
    p.add_argument("--mutations",action="store_true")
    args=p.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        source=HW/(TOP+".sv")
        run(cc,vv,source,path)
        if args.mutations:
            original=source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name,flush=True);run(cc,vv,mutant,path,True)
            print(f"PASS {len(MUTANTS)} deliberate CDC composition defects rejected")
        if args.yosys:
            out=path/"shape.json"
            cmd="read_verilog -sv "+" ".join(f'"{q.resolve()}"' for q in (source,*[HW/(x+".sv") for x in FILES]))
            cmd+=f'; hierarchy -check -top {TOP}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{out}"'
            subprocess.run([args.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=120)
            mod=json.loads(out.read_text())["modules"][TOP]
            cells=mod["cells"]
            assert not any("latch" in c["type"] for c in cells.values())
            packet=[]
            for c in cells.values():
                if c["type"]!="$mem_v2":continue
                p=c["parameters"];size=int(p["SIZE"],2)
                if size<=16:continue
                actual={k:int(p[k],2) for k in ("WIDTH","SIZE","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE")}
                assert actual=={"WIDTH":8,"SIZE":size,"RD_PORTS":1,"WR_PORTS":1,"RD_CLK_ENABLE":1,"WR_CLK_ENABLE":1},actual
                assert set(p["INIT"])=={"x"}
                packet.append(size)
            assert sorted(packet)==[1514,1514,8192,8192],packet
            # Exact control synchronizers: first stage feeds only its own
            # second stage; check after technology-independent elaboration.
            net=mod["netnames"];ports=mod["ports"]
            for name,clock in [("run_sync","h_clk"),("ack_sync","clk")]:
                bits=net[name]["bits"]
                assert len(bits)==2 and net[name]["attributes"].get("async_reg")=="true"
                driver=[c for c in cells.values() if bits[0] in c["connections"].get("Q",[])]
                assert len(driver)==1
                c=driver[0];assert c["connections"]["CLK"]==ports[clock]["bits"]
                assert c["connections"]["Q"]==bits and c["connections"]["D"][1]==bits[0],c
                uses=[(n,k) for n,c in cells.items() for k,v in c["connections"].items()
                    if c["port_directions"][k]=="input" and bits[0] in v]
                assert len(uses)==1,uses
            print("PASS actual CDC NIC: exact supervisor synchronizers, zero SCC/latches, four synchronous packet memories")
if __name__=="__main__":main()
