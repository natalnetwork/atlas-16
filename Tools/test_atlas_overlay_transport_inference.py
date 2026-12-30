"""Generic synthesis of both typed capabilities; not Cyclone V fit/timing."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--yosys",type=Path)
    opt=p.parse_args()
    tool=opt.yosys or ROOT.parent/"toolchain/yosys/usr/bin/yosys"
    if not tool.is_file():
        binary=shutil.which("yosys")
        if not binary:raise SystemExit("yosys required for this optional audit")
        tool=Path(binary)
    with tempfile.TemporaryDirectory() as d:
        result=Path(d)/"netlist.json"
        for pages,a,c in ((4,16,3),(8,17,4)):
            param="" if pages==4 else "chparam -set MAX_PAGES 8 atlas_overlay_transport; "
            script=(f'read_verilog -sv "{ROOT}/Hardware/atlas_sha256_block.sv" "{ROOT}/Hardware/atlas_overlay_transport.sv"; '
                    f'{param}hierarchy -top atlas_overlay_transport; proc; opt; check -assert; stat; write_json "{result}"')
            subprocess.run([str(tool),"-Q","-p",script],check=True,capture_output=True,text=True)
            m=json.loads(result.read_text())["modules"]["atlas_overlay_transport"]
            for sig,w in dict(req_address=a,load_addr=a,written_words=a,verified_words=a,req_pages=c,
                              load_pages=c,published_pages=c,req_word=16,rsp_word=16,capability=32).items():
                assert len(m["ports"][sig]["bits"])==w,(pages,sig)
            assert not any("latch" in cell["type"] for cell in m["cells"].values())
            print(f"PASS generic ATO{1 if pages==4 else 2} port widths and no inferred latch; {len(m['cells'])} hierarchical cells")
if __name__=="__main__":main()
