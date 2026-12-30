"""Generic synthesis memory inference, not Cyclone V fit/timing."""
from pathlib import Path
import tempfile,subprocess,json,shutil
ROOT=Path(__file__).resolve().parents[1]
def main():
    yosys=ROOT.parent/"toolchain/yosys/usr/bin/yosys"
    if not yosys.is_file():
        binary=shutil.which("yosys")
        if not binary:raise SystemExit("yosys required for this optional synthesis audit")
        yosys=Path(binary)
    with tempfile.TemporaryDirectory() as d:
        result=Path(d)/"netlist.json"
        for pages, address_bits in ((4, 16), (8, 17)):
            # Execute the unchanged default profile without chparam as well.
            param = "" if pages == 4 else f"chparam -set MAX_PAGES {pages} atlas_instruction_overlay; "
            script = (f'read_verilog -sv "{ROOT}/Hardware/atlas_instruction_overlay.sv"; '
                      f'{param}hierarchy -top atlas_instruction_overlay; proc; opt; memory_dff; '
                      f'memory_collect; opt_clean; check -assert; stat; write_json "{result}"')
            subprocess.run([str(yosys), "-Q", "-p", script], check=True, capture_output=True, text=True)
            module = json.loads(result.read_text())["modules"]["atlas_instruction_overlay"]
            cells = module["cells"]
            memories = [c for c in cells.values() if c["type"] == "$mem_v2"]
            assert len(memories) == 1
            props = {k:int(memories[0]["parameters"][k], 2) for k in
                     ("ABITS","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE","SIZE","WIDTH")}
            words = 24576 + 8192*pages
            assert props == {"ABITS":address_bits,"RD_PORTS":1,"WR_PORTS":1,
                             "RD_CLK_ENABLE":1,"WR_CLK_ENABLE":1,"SIZE":words,"WIDTH":16}, props
            ports = module["ports"]
            for name, width in {"load_addr":address_bits, "written_words":address_bits,
                                "verified_words":address_bits, "load_pages":pages.bit_length(),
                                "published_pages":pages.bit_length(), "selected_page":pages.bit_length()-1,
                                "pc":15, "instruction":16, "selector_wdata":16}.items():
                assert len(ports[name]["bits"]) == width, (pages, name, width)
            print(f"PASS generic synthesis, one {words}x16 memory, one clocked read and one clocked write port; no Quartus fit claim")
if __name__=="__main__":main()
