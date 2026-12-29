#!/usr/bin/env python3
"""Local pre-effect RX block stage, exact directed/mutation/synthesis checks."""
import argparse,subprocess,tempfile,shutil,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/"Hardware";TOOL=ROOT.parent/"toolchain/iverilog/usr"
TOP="tb_ne2000_bulk_rx_stage";SRC=HW/"atlas_ne2000_bulk_rx_stage.sv"
MUTANTS=[
    ("request-tag","eligible&&req_exact&&!reply_q","eligible&&!reply_q"),
    ("response-tag","eligible&&rsp_exact&&reply_q","eligible&&reply_q"),
    ("fence","!rst&&!ingress_fence&&service_authorized","!rst&&service_authorized"),
    ("out-of-order","req_index==loaded&&loaded<words","loaded<words"),
    ("wrong-byte-enable","&&req_be==expected_be",""),
    ("stale-upper-bytes","memory[req_index]<=masked_data","memory[req_index]<=req_wdata"),
    ("early-seal","zero_args&&loaded==words","zero_args"),
    ("read-before-seal","stage_state==SEALED&&same_frame","same_frame"),
    ("out-of-range","&&req_index<words",""),
    ("reuse-id","req_frame_id>last_frame_id","req_frame_id>=last_frame_id"),
    ("hidden-upload-after-fence","stage_state<=EMPTY;frame_id<=0;length_q<=0;loaded<=0;\n            reply_q<=0;error_q<=0;data_q<=0;read_reply_q<=0;\n            if(authority","reply_q<=0;error_q<=0;data_q<=0;read_reply_q<=0;\n            if(authority"),
]
def run(path,work,good):
    lib=TOOL/"lib/x86_64-linux-gnu/ivl"
    cc=[str(TOOL/"bin/iverilog"),"-B",str(lib)] if (TOOL/"bin/iverilog").exists() else [shutil.which("iverilog") or "iverilog"]
    vm=[str(TOOL/"bin/vvp"),"-M",str(lib)] if (TOOL/"bin/vvp").exists() else [shutil.which("vvp") or "vvp"]
    out=work/"sim"
    subprocess.run([*cc,"-g2012","-s",TOP,"-o",str(out),str(HW/(TOP+".sv")),str(path)],check=True)
    r=subprocess.run([*vm,str(out)],capture_output=True,text=True,timeout=10)
    if good:assert r.returncode==0 and "PASS local RX block stage" in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
    else:assert r.returncode!=0 and "check failed line" in r.stdout,(r.returncode,r.stdout,r.stderr)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mutations",action="store_true");p.add_argument("--yosys");a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-ne-block-") as tmp:
        work=Path(tmp);run(SRC,work,True)
        if a.mutations:
            original=SRC.read_text();m=work/SRC.name
            for name,before,after in MUTANTS:
                assert original.count(before)==1,(name,before);m.write_text(original.replace(before,after,1));run(m,work,False);print("REJECT",name)
            print("PASS",len(MUTANTS),"block stage mutants rejected")
        if a.yosys:
            out=work/"net.json";top="atlas_ne2000_bulk_rx_stage"
            subprocess.run([a.yosys,"-Q","-T","-p",f"read_verilog -sv {SRC}; hierarchy -check -top {top}; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {out}"],check=True,stdout=subprocess.DEVNULL)
            cells=json.loads(out.read_text())["modules"][top]["cells"]
            assert not any("latch" in c["type"].lower() for c in cells.values())
            mem=[c["parameters"] for c in cells.values() if c["type"]=="$mem_v2"]
            assert len(mem)==1,mem
            m=mem[0];shape=tuple(int(m[k],2) for k in ("SIZE","WIDTH","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE"))
            assert shape[:4]==(379,32,1,1) and shape[4:]==(1,1),shape
            print("PASS generic one synchronous block memory (size,width,read,write,clocked-read,clocked-write):",shape)
if __name__=="__main__":main()
