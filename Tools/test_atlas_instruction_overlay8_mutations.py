"""Negative controls for eight-bank RTL; each compiling faulty variant must fail."""
from pathlib import Path
import tempfile, subprocess, shutil

ROOT = Path(__file__).resolve().parents[1]
MUTATIONS = {
    "count_truncate": ("target_words<=COMMON_WORDS+{load_pages,13'b0};",
                       "target_words<=COMMON_WORDS+{load_pages[2:0],13'b0};"),
    "write_counter_wrap": ("written_words<=written_words+1'b1;",
                           "written_words<={1'b0,(written_words[15:0]+16'd1)};"),
    "verify_counter_wrap": ("verified_words<=verified_words+1'b1;",
                            "verified_words<={1'b0,(verified_words[15:0]+16'd1)};"),
    "write_address_alias": ("rom_mem[load_addr]<=load_data;", "rom_mem[load_addr[15:0]]<=load_data;"),
    "fetch_address_alias": ("check_enable?load_addr:physical_pc;", "check_enable?load_addr:{1'b0,physical_pc[15:0]};"),
    "selector_alias": ("selector_wdata<16'(MAX_PAGES)&&\n                    selector_wdata<{{(16-PAGE_COUNT_WIDTH){1'b0}},published_pages}",
                       "selector_wdata[BANK_WIDTH-1:0]<published_pages"),
    "early_commit": ("load_active&&written_words==target_words&&verified_words==target_words",
                     "load_active&&written_words==target_words"),
}
def main():
    source = (ROOT / "Hardware/atlas_instruction_overlay.sv").read_text()
    tool = ROOT.parent / "toolchain/iverilog/usr"
    lib = tool / "lib/x86_64-linux-gnu/ivl"
    cc = [str(tool / "bin/iverilog"), "-B", str(lib)] if tool.exists() else [shutil.which("iverilog")]
    vv = [str(tool / "bin/vvp"), "-M", str(lib)] if tool.exists() else [shutil.which("vvp")]
    with tempfile.TemporaryDirectory() as d:
        rtl, tb = Path(d)/"mutant.sv", Path(d)/"tb"
        for name, (old, new) in MUTATIONS.items():
            assert source.count(old) == 1, name
            rtl.write_text(source.replace(old, new))
            subprocess.run(cc + ["-g2012", "-s", "tb_atlas_instruction_overlay8", "-o", str(tb),
                                str(rtl), str(ROOT / "Hardware/tb_atlas_instruction_overlay8.sv")], check=True)
            out = subprocess.run(vv + [str(tb)], capture_output=True, text=True, timeout=180)
            assert out.returncode != 0 and "FATAL:" in out.stdout, (name, out.stdout, out.stderr)
            # Do not accept watchdog failures as detection of incorrect behavior.
            assert "timeout" not in out.stdout, (name, out.stdout)
            print(f"PASS rejected {name}: {out.stdout.splitlines()[0]}", flush=True)

if __name__ == "__main__":
    main()
