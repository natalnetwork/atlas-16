#!/usr/bin/env python3
"""Actual guard TX word extraction and full real guest NIC."""
import argparse, subprocess, tempfile, shutil, json, zlib
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
RTL=("atlas_ne2000_bulk_rx_handoff","atlas_ne2000_bulk_rx_stage","atlas_ne2000_host_rx_frontend",
     "atlas_ne2000_host_full_frontend","atlas_ne2000_host_tx_guard","atlas_ne2000_rx_frontend",
     "atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard","atlas_ne2000_probe","atlas_ne2000_rx_stage",
     "atlas_ne2000_rx_plan","atlas_ne2000_rx_writer","atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan",
     "atlas_ne2000_tx_snapshot")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=HW/"atlas_ne2000_bulk_tx_word.sv")
    parser.add_argument("--wrapper",type=Path,default=HW/"atlas_ne2000_bulk_duplex_word_frontend.sv")
    parser.add_argument("--mutations",action="store_true")
    parser.add_argument("--yosys",type=Path)
    a=parser.parse_args()
    if a.iverilog_root:
        tool=a.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);binary=path/"nic"
        payload=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+payload+zlib.crc32(payload).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        def run(source,negative=False,wrapper=None,fault=False):
            subprocess.run(cc+["-g2012","-s","tb_ne2000_bulk_tx_word",f"-Ptb_ne2000_bulk_tx_word.FAULT_CASE={int(fault)}","-o",str(binary),str(source),str(wrapper or a.wrapper)]+[str(HW/(x+".sv")) for x in (*RTL,"tb_ne2000_bulk_tx_word")],check=True)
            result=subprocess.run(vv+[str(binary)],cwd=path,capture_output=True,text=True,timeout=60)
            if negative:
                assert result.returncode!=0 and "FATAL:" in result.stdout,result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="");result.check_returncode()
        run(a.source)
        original=a.source.read_text()
        wrapper_original=a.wrapper.read_text()
        fault_wrapper=path/"fault_wrapper.sv"
        before=".tx_byte_index(tx_byte_index)"
        assert wrapper_original.count(before)==1
        fault_wrapper.write_text(wrapper_original.replace(before,".tx_byte_index(tx_byte_index^16'h0001)"))
        run(a.source,wrapper=fault_wrapper,fault=True)
        if a.mutations:
            mutations=(
                ("high request lifetime","word_req_lifetime==life_q","1'b1"),
                ("high request lease","word_req_lease==lease_q","1'b1"),
                ("high request session","word_req_session==session_q","1'b1"),
                ("high reader lifetime","word_rsp_lifetime==life_q","1'b1"),
                ("high reader lease","word_rsp_lease==lease_q","1'b1"),
                ("high reader session","word_rsp_session==session_q","1'b1"),
                ("wrong ticket","word_req_ticket==ticket_q","1'b1"),
                ("wrong index","word_req_index==pos[10:2]","1'b1"),
                ("word disclosure","word_valid?packed_q:32'b0","packed_q"),
                ("stale reader consumes word","WORD_HELD:if(word_valid&&word_ready)","WORD_HELD:if(word_ready)"),
                ("wrong final mask","word_valid?final_mask:4'b0","word_valid?4'hf:4'b0"),
                ("reverse lane","packed_q[{pos[1:0],3'b0}+:8]","packed_q[{~pos[1:0],3'b0}+:8]"),
                ("fake completion success","complete_offer&&word_req_ok","complete_offer"),
                ("actual completion backpressure bypass","(!(release_offer||complete_offer)||tx_req_ready)","1'b1"),
                ("wrong actual index","inner_read?{5'b0,pos}:16'b0","inner_read?{5'b0,pos}+16'd1:16'b0"),
                ("old actual owner ignored","&&host_pending&&host_ticket==ticket_q&&state!=IDLE","&&state!=IDLE"),
            )
            for name,before,after in mutations:
                assert original.count(before)==1,(name,before)
                mutant=path/"mutant.sv";mutant.write_text(original.replace(before,after))
                run(mutant,negative=True)
                print("Rejected:",name)
            for name,before,after in (
                ("corrupt actual metadata accepted","&&tx_byte_index=={5'b0,pos}",""),
                ("bad byte consumed before fault","&&matching_byte&&!tx_fault","&&!tx_fault"),
            ):
                assert original.count(before)==1,(name,before)
                mutant=path/"mutant.sv";mutant.write_text(original.replace(before,after))
                run(mutant,negative=True,wrapper=fault_wrapper,fault=True)
                print("Rejected:",name)
        if a.yosys:
            top="atlas_ne2000_bulk_duplex_word_frontend"
            raw=path/"net.json"
            sources=[str(a.source),str(a.wrapper)]+[str(HW/(x+".sv")) for x in RTL]
            def synth(top,files,extra=""):
                script="read_verilog -sv "+" ".join(files)+f"; {extra}hierarchy -check -top {top}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {raw}"
                subprocess.run([str(a.yosys.resolve()),"-Q","-T","-p",script],check=True,stdout=subprocess.DEVNULL)
                cells=json.loads(raw.read_text())["modules"][top]["cells"]
                assert not any("latch" in c["type"].lower() for c in cells.values())
                memories=sorted(tuple(int(c["parameters"][k],2) for k in ("SIZE","WIDTH","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE")) for c in cells.values() if c["type"]=="$mem_v2")
                ff_bits=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"].lower())
                return memories,ff_bits
            base,base_bits=synth("atlas_ne2000_bulk_rx_handoff",sources[2:],"chparam -set ENABLE_TX 1 -set ENABLE_EXTRA_DRAIN 1 atlas_ne2000_bulk_rx_handoff; ")
            combined,combined_bits=synth(top,sources)
            isolated,isolated_bits=synth("atlas_ne2000_bulk_tx_word",[str(a.source)])
            assert not isolated,isolated
            assert combined==base,(combined,base)
            print("PASS generic same underlying memory shapes, no extra RAM; isolated TX word FF bits",isolated_bits,"combined delta",combined_bits-base_bits)
            # Reintroducing raw snapshot visibility into the actual
            # offer cone was the synthesis-only regression discovered
            # by the first flattened hardware composition.
            bad=path/"bad_feedback.sv"
            before="wire inner_read=current&&state==READ_REQUEST&&!tx_fault;"
            assert original.count(before)==1
            bad.write_text(original.replace(before,"wire inner_read=current&&snapshot&&state==READ_REQUEST&&!tx_fault;"))
            files=[str(bad),*sources[1:]]
            script="read_verilog -sv "+" ".join(files)+f"; hierarchy -check -top {top}; proc; flatten; opt; memory -nomap; opt; scc -expect 0"
            structural=subprocess.run([str(a.yosys.resolve()),"-Q","-T","-p",script],capture_output=True,text=True)
            assert structural.returncode!=0 and "Found an SCC:" in structural.stdout,structural.stdout+structural.stderr
            print("Rejected: reintroduced combinational actual snapshot offer feedback")
if __name__=="__main__":main()
