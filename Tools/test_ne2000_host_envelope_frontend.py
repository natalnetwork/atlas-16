#!/usr/bin/env python3
"""Real five-lane NE2000 composition through the public envelope only."""
import argparse,json,shutil,subprocess,tempfile,zlib
from pathlib import Path
from test_ne2000_host_word_frontend import HW, RTL
FILES=(*RTL,"atlas_ne2000_host_envelope","atlas_ne2000_host_word_frontend")
MUTANTS={
    "bypass_envelope_drain":(".ENABLE_EXTERNAL_DRAIN(1)",".ENABLE_EXTERNAL_DRAIN(0)"),
    "no_view_mode":(".ENABLE_VIEWS(1)",".ENABLE_VIEWS(0)"),
    "wrong_view_lane":(".view_req_valid(p_valid[4:2])",".view_req_valid({p_valid[2],p_valid[3],p_valid[4]})"),
    "word_response_key":(".word_rsp_token(p_rt[127:0])",".word_rsp_token()"),
    "wrong_view_data":(".view_rsp_data(p_rd[159:64])",".view_rsp_data(p_rd[95:0])"),
    "wrong_result_token":(".word_result_token(result_token)",".word_result_token()"),
    "wrong_result_code":(".word_result_code(result_code)",".word_result_code()"),
    "wrong_epoch":(".next_epoch(open_session)",".next_epoch(64'b1)"),
}
def run(cc,vv,source,path,negative=False):
    out=path/"nic"
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_envelope_frontend","-o",str(out),str(source)]
       +[str(HW/(x+".sv")) for x in (*FILES,"tb_ne2000_host_envelope_frontend")],check=True)
    r=subprocess.run(vv+[str(out)],cwd=path,capture_output=True,text=True,timeout=120)
    if negative:
        assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
        print(r.stdout.splitlines()[0])
    else:
        print(r.stdout,end="");r.check_returncode()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--yosys")
    parser.add_argument("--mutations",action="store_true")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    source=HW/"atlas_ne2000_host_envelope_frontend.sv"
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        run(cc,vv,source,path)
        if args.mutations:
            original=source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name);run(cc,vv,mutant,path,True)
            print(f"PASS {len(MUTANTS)} deliberate envelope binding defects rejected")
        if args.yosys:
            out=path/"shape.json"
            cmd="read_verilog -sv "+" ".join(f'"{p.resolve()}"' for p in (source,*[HW/(x+".sv") for x in FILES]))
            cmd+="; hierarchy -check -top atlas_ne2000_host_envelope_frontend; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; "
            cmd+=f'write_json "{out}"'
            subprocess.run([args.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=120)
            cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_envelope_frontend"]["cells"]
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
            print("PASS real envelope NIC: zero SCC/latches, exact two 8192x8 and two 1514x8 synchronous memories")
if __name__=="__main__":main()
