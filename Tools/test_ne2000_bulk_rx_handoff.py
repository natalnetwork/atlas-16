#!/usr/bin/env python3
"""Actual bulk RX handoff and real NIC composition; independent packet FCS oracle."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import zlib
import json

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_bulk_rx_handoff.sv")
    parser.add_argument("--mutations",action="store_true")
    parser.add_argument("--duplex",action="store_true")
    parser.add_argument("--yosys",type=Path)
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
        Path(d,"packet.hex").write_text(packet.hex("\n")+"\n")
        for length,next_page in ((61,0x49),(63,0x4a)):
            payload=bytes.fromhex("024154160001")+bytes((k*47+11)&255 for k in range(length-6))
            frame=bytes((1,next_page,length+4,0))+payload+zlib.crc32(payload).to_bytes(4,"little")
            Path(d,f"odd{length}.hex").write_text(frame.hex("\n")+"\n")
        maximum=b"\xff"*6+bytes((k*107+9)&255 for k in range(1508))
        # CURR 7f, ring 78..7f: six pages wrap to 7d, four FCS bytes.
        packet=bytes((0x21,0x7d,0xee,0x05))+maximum+zlib.crc32(maximum).to_bytes(4,"little")
        assert len(packet)==1522
        Path(d,"maximum.hex").write_text(packet.hex("\n")+"\n")
        def run(source, negative=False):
            binary=Path(d,"nic")
            subprocess.run(cc+["-g2012","-s","tb_ne2000_bulk_rx_handoff",f"-Ptb_ne2000_bulk_rx_handoff.ENABLE_TX={int(args.duplex)}","-o",str(binary),str(source),
              *[str(ROOT/"Hardware"/(x+".sv")) for x in ("atlas_ne2000_bulk_rx_stage","atlas_ne2000_host_rx_frontend","atlas_ne2000_host_full_frontend","atlas_ne2000_host_tx_guard","atlas_ne2000_rx_frontend","atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard","atlas_ne2000_probe","atlas_ne2000_rx_stage",
              "atlas_ne2000_rx_plan","atlas_ne2000_rx_writer","atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan",
              "atlas_ne2000_tx_snapshot","tb_ne2000_bulk_rx_handoff")]],check=True)
            out=subprocess.run(vv+[str(binary)],cwd=d,capture_output=True,text=True,timeout=60)
            if negative:
                assert out.returncode!=0 and "FATAL:" in out.stdout, out.stdout+out.stderr
            else:
                print(out.stdout,end="")
                out.check_returncode()
        run(args.source)
        if args.mutations:
            original=args.source.read_text()
            replacements=(
                ("lease-change fence","(bound&&!bound_same)","(bound&&boot_lifetime!=bound_lifetime)"),
                ("launch high tag lifetime","launch_lifetime==bound_lifetime","launch_lifetime[31:0]==bound_lifetime[31:0]"),
                ("launch high tag lease","launch_lease==bound_lease","launch_lease[31:0]==bound_lease[31:0]"),
                ("launch high tag session","launch_session==bound_session","launch_session[31:0]==bound_session[31:0]"),
                ("wrong terminal lifetime","terminal_lifetime==bound_lifetime","1'b1"),
                ("wrong terminal lease","terminal_lease==bound_lease","1'b1"),
                ("wrong terminal session","terminal_session==bound_session","1'b1"),
                ("premature terminal ACK","state==WAIT_RESULT&&actual_terminal&&take_terminal","state==WAIT_RESULT&&actual_terminal"),
                ("pending reply bypass","!busy&&!external_pending&&!stage_req_valid","!busy&&!stage_req_valid"),
                ("uploader lock bypass","live&&!busy&&stage_ready_i","live&&stage_ready_i"),
                ("unsealed preflight","&&stage_data_i[1:0]==2",""),
                ("length preflight","&&stage_data_i[12:2]==length_q",""),
                ("reversed lane","word_q[{pos[1:0],3'b0}+:8]","word_q[{~pos[1:0],3'b0}+:8]"),
                ("lost LAST",".msg_last(msg_last)",".msg_last(1'b0)"),
                ("wrong terminal code","?result_code:4'b0","?4'd7:4'b0"),
                ("early cleanup","if(take_terminal&&msg_accepted)state<=DROP_SEND","if(take_terminal&&msg_accepted)state<=IDLE"),
            )
            if args.duplex:
                replacements=(
                    ("TX request wrong lifetime","tx_req_lifetime==bound_lifetime","1'b1"),
                    ("TX request wrong lease","tx_req_lease==bound_lease","1'b1"),
                    ("TX request wrong session","tx_req_session==bound_session","1'b1"),
                    ("TX ticket truncation",".msg_ticket(tx_req_ticket)",".msg_ticket({32'b0,tx_req_ticket[31:0]})"),
                    ("TX response wrong lifetime","tx_rsp_lifetime==bound_lifetime","1'b1"),
                    ("TX response wrong lease","tx_rsp_lease==bound_lease","1'b1"),
                    ("TX response wrong session","tx_rsp_session==bound_session","1'b1"),
                    ("TX descriptor ticket disclosure","tx_descriptor_valid?descriptor_ticket_i:64'b0","descriptor_ticket_i"),
                    ("TX byte disclosure","tx_byte_valid?byte_data_i:8'b0","byte_data_i"),
                    ("TX stale reader consumes byte",".byte_ready(tx_byte_ready&&tx_response_allowed)",".byte_ready(tx_byte_ready)"),
                    ("TX stale admin ticket truncation",".host_abort_ticket(host_abort_ticket)",".host_abort_ticket({32'b0,host_abort_ticket[31:0]})"),
                    ("TX fake pending drain",".host_pending(host_pending)",".host_pending()"),
                    ("RX LAST lost in combined",".rx_msg_last(msg_last)",".rx_msg_last(1'b0)"),
                    ("RX ACK not combined",".rx_msg_accepted(msg_accepted)",".rx_msg_accepted()"),
                    ("authority fence bypass","(bound&&!bound_same)","(bound&&boot_lifetime!=bound_lifetime)"),
                    ("actual TX completion hidden",".msg_accepted(tx_accepted_i)",".msg_accepted()"),
                    ("extra local drain proof bypass",".transport_drained(!busy&&!external_pending&&(!ENABLE_EXTRA_DRAIN||extra_transport_drained))",".transport_drained(!busy&&!external_pending)"),
                )
            for name,old,new in replacements:
                assert original.count(old)==1,(name,old)
                mutant=Path(d,"mutant.sv")
                mutant.write_text(original.replace(old,new))
                run(mutant,negative=True)
                print("Rejected:",name)
        if args.yosys:
            top="atlas_ne2000_bulk_rx_handoff"
            out=Path(d,"net.json")
            sources=[args.source]+[ROOT/"Hardware"/(x+".sv") for x in (
                "atlas_ne2000_bulk_rx_stage","atlas_ne2000_host_rx_frontend","atlas_ne2000_host_full_frontend","atlas_ne2000_host_tx_guard","atlas_ne2000_rx_frontend",
                "atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard","atlas_ne2000_probe","atlas_ne2000_rx_stage",
                "atlas_ne2000_rx_plan","atlas_ne2000_rx_writer","atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan",
                "atlas_ne2000_tx_snapshot")]
            script="read_verilog -sv "+" ".join(map(str,sources))+f"; chparam -set ENABLE_TX {int(args.duplex)} -set ENABLE_EXTRA_DRAIN {int(args.duplex)} {top}; hierarchy -check -top {top}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {out}"
            subprocess.run([str(args.yosys.resolve()),"-Q","-T","-p",script],check=True,stdout=subprocess.DEVNULL)
            cells=json.loads(out.read_text())["modules"][top]["cells"]
            assert not any("latch" in c["type"].lower() for c in cells.values())
            memories=[(n,c["parameters"]) for n,c in cells.items() if c["type"]=="$mem_v2"]
            def shape(p):
                return tuple(int(p[k],2) for k in ("SIZE","WIDTH","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE"))
            stage=[shape(p) for n,p in memories if n.startswith("stage.")]
            assert stage==[(379,32,1,1,1,1)],stage
            # Compare actual underlying NIC memories against independently
            # elaborated unchanged baseline, apart from the one word stage.
            baseline="atlas_ne2000_host_full_frontend" if args.duplex else "atlas_ne2000_host_rx_frontend"
            raw=Path(d,"baseline.json")
            baseline_script="read_verilog -sv "+" ".join(map(str,sources[1:]))+f"; hierarchy -check -top {baseline}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {raw}"
            subprocess.run([str(args.yosys.resolve()),"-Q","-T","-p",baseline_script],check=True,stdout=subprocess.DEVNULL)
            base_cells=json.loads(raw.read_text())["modules"][baseline]["cells"]
            def memory_shapes(cs):
                return sorted(shape(c["parameters"]) for c in cs.values() if c["type"]=="$mem_v2")
            expected=memory_shapes(base_cells)+[(379,32,1,1,1,1)]
            actual=memory_shapes(cells)
            assert sorted(expected)==actual,(expected,actual)
            print("PASS generic flattened composition, unchanged underlying NIC memories + one RX block RAM; ENABLE_TX",int(args.duplex),"shapes:",actual)
if __name__=="__main__":main()
