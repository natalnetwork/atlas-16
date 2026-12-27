#!/usr/bin/env python3
"""Actual host RX session and real NIC composition; independent packet FCS oracle."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import zlib

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_host_rx_frontend.sv")
    parser.add_argument("--mutations",action="store_true")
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
        maximum=b"\xff"*6+bytes((k*107+9)&255 for k in range(1508))
        # CURR 7f, ring 78..7f: six pages wrap to 7d, four FCS bytes.
        packet=bytes((0x21,0x7d,0xee,0x05))+maximum+zlib.crc32(maximum).to_bytes(4,"little")
        assert len(packet)==1522
        Path(d,"maximum.hex").write_text(packet.hex("\n")+"\n")
        def run(source, negative=False):
            binary=Path(d,"nic")
            subprocess.run(cc+["-g2012","-s","tb_ne2000_host_rx_frontend","-o",str(binary),str(source),
              *[str(ROOT/"Hardware"/(x+".sv")) for x in ("atlas_ne2000_rx_frontend","atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard","atlas_ne2000_probe","atlas_ne2000_rx_stage",
              "atlas_ne2000_rx_plan","atlas_ne2000_rx_writer","atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan",
              "atlas_ne2000_tx_snapshot","tb_ne2000_host_rx_frontend")]],check=True)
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
                ("local-drain bypass",".local_drained(drained)",".local_drained(1'b1)"),
                ("peer-proof bypass",".peer_reset_confirmed(peer_reset_confirmed)",".peer_reset_confirmed(1'b1)"),
                ("abort disconnected",".abort_frame(abort_frame)",".abort_frame(1'b0)"),
                ("fabricated terminal",".nic_done_result(done_result)",".nic_done_result(4'd7)"),
                ("LAST lost",".byte_last(byte_last)",".byte_last(1'b0)"),
                ("session identity truncated",".rx_session(msg_session)",".rx_session({32'b0,msg_session[31:0]})"),
            )
            for name,old,new in replacements:
                assert original.count(old)==1,(name,old)
                mutant=Path(d,"mutant.sv")
                mutant.write_text(original.replace(old,new))
                run(mutant,negative=True)
                print("Rejected:",name)
if __name__=="__main__":main()
