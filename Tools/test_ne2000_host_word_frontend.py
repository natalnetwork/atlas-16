#!/usr/bin/env python3
"""Real word commands to shared NIC, independent packet FCS and flattened gates."""
import argparse,json,shutil,subprocess,tempfile,zlib
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
RTL=("atlas_ne2000_probe","atlas_ne2000_rx_frontend","atlas_ne2000_tx_frontend",
     "atlas_ne2000_rx_stage","atlas_ne2000_rx_plan","atlas_ne2000_rx_writer",
     "atlas_ne2000_tx_plan","atlas_ne2000_tx_snapshot","atlas_ne2000_session_guard",
     "atlas_ne2000_host_rx_guard","atlas_ne2000_host_tx_guard",
     "atlas_ne2000_host_full_frontend","atlas_ne2000_host_word_lane")
MUTANTS={
    "omit_rx_word_drain":(".transport_drained(&word_drained)",".transport_drained(word_drained[1])"),
    "omit_tx_word_drain":(".transport_drained(&word_drained)",".transport_drained(word_drained[0])"),
    "bypass_word_drain":(".ENABLE_TRANSPORT_DRAIN(1)",".ENABLE_TRANSPORT_DRAIN(0)"),
    "truncate_rx_sequence":(".rx_msg_sequence(rx_payload[63:0])",".rx_msg_sequence({32'b0,rx_payload[31:0]})"),
    "truncate_tx_ticket":(".msg_ticket(tx_payload[63:0])",".msg_ticket({32'b0,tx_payload[31:0]})"),
    "truncate_tx_index":(".msg_index(tx_payload[79:64])",".msg_index({8'b0,tx_payload[71:64]})"),
    "truncate_rx_length":(".rx_msg_length(rx_payload[79:64])",".rx_msg_length({8'b0,rx_payload[71:64]})"),
    "truncate_rx_index":(".rx_msg_index(rx_payload[95:80])",".rx_msg_index({8'b0,rx_payload[87:80]})"),
    "wrong_rx_last":(".rx_msg_last(rx_payload[104])",".rx_msg_last(!rx_payload[104])"),
    "wrong_rx_byte":(".rx_msg_data(rx_payload[103:96])",".rx_msg_data(~rx_payload[103:96])"),
    "wrong_tx_completion":(".msg_ok(tx_payload[80])",".msg_ok(!tx_payload[80])"),
    "wrong_rx_peer_verdict":(".peer_accepted(rx_peer_accepted),.peer_rejected(rx_peer_rejected)",".peer_accepted(rx_peer_rejected),.peer_rejected(rx_peer_accepted)"),
}

def run(cc,vv,source,path,negative=False):
    out=path/"nic"
    cmd=cc+["-g2012","-s","tb_ne2000_host_word_frontend","-o",str(out),str(source)]
    subprocess.run(cmd+[str(HW/(x+".sv")) for x in (*RTL,"tb_ne2000_host_word_frontend")],check=True)
    result=subprocess.run(vv+[str(out)],cwd=path,capture_output=True,text=True,timeout=60)
    if negative:
        assert result.returncode!=0 and "FATAL:" in result.stdout and "check " in result.stdout,result.stdout+result.stderr
        print(result.stdout.splitlines()[0])
    else:
        print(result.stdout,end="");result.check_returncode()
def shape(yosys,source,path):
    out=path/"shape.json"
    files=(source,*[HW/(x+".sv") for x in RTL])
    cmd="read_verilog -sv "+" ".join(f'"{p.resolve()}"' for p in files)+"; "
    cmd+="hierarchy -check -top atlas_ne2000_host_word_frontend; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; "
    cmd+=f'write_json "{out}"'
    result=subprocess.run([yosys,"-Q","-T","-q","-p",cmd],capture_output=True,text=True,timeout=120)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_word_frontend"]["cells"]
    assert not any("latch" in c["type"] for c in cells.values())
    packet=[]
    for name,c in cells.items():
        if c["type"]!="$mem_v2":continue
        p=c["parameters"];size=int(p["SIZE"],2)
        if size<=16:continue
        actual={k:int(p[k],2) for k in ("WIDTH","SIZE","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE")}
        assert actual=={"WIDTH":8,"SIZE":size,"RD_PORTS":1,"WR_PORTS":1,"RD_CLK_ENABLE":1,"WR_CLK_ENABLE":1},actual
        assert set(p["INIT"])=={"x"}
        packet.append(size)
    assert sorted(packet)==[1514,1514,8192,8192],packet
    print("PASS flattened word-command NIC: zero SCC/latches, exactly two 8192x8 packet lanes and two 1514x8 stages")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=HW/"atlas_ne2000_host_word_frontend.sv")
    parser.add_argument("--yosys")
    parser.add_argument("--mutations",action="store_true")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        run(cc,vv,args.source,path)
        if args.yosys:shape(args.yosys,args.source,path)
        if args.mutations:
            original=args.source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name);run(cc,vv,mutant,path,True)
            print(f"PASS {len(MUTANTS)} deliberate wiring regressions rejected")
if __name__=="__main__":main()
