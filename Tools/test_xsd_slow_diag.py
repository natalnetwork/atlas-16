#!/usr/bin/env python3
"""Check exact 25 MHz diagnostic package, including half-time refresh gate."""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip",type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-xsd-slow-") as directory:
        work=Path(directory)
        with zipfile.ZipFile(args.zip) as z:
            assert z.testzip() is None
            for member in z.infolist():
                if member.is_dir():continue
                path=work/Path(member.filename).name
                assert not path.exists()
                path.write_bytes(z.read(member))
        q=(work/"xsd_full_diag_25.qsf").read_text()
        s=(work/"xsd_full_diag_25.sdc").read_text()
        names=re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$",q,re.M)
        assert all(Path(n).name==n and (work/n).is_file() for n in names)
        pins=re.findall(r"^set_location_assignment (PIN_\w+) -to (\S+)$",q,re.M)
        assert len(pins)==74 and len(set(p for p,_ in pins))==74
        assert 'create_generated_clock -name sdram_clk -source [get_registers {*clkgen|clk_div}] -divide_by 1' in s
        assert s.index("create_generated_clock -name clk_25")<s.index("create_generated_clock -name sdram_clk")<s.index("set_input_delay")
        print("PASS 25 MHz source pins, generated clock and unchanged IO timing constraints",flush=True)
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        comp=[str(TOOL/"bin/iverilog"),"-B",str(lib),"-g2005-sv","-DATLAS_BEHAVIORAL_XSD_PHY"]
        sim=[str(TOOL/"bin/vvp"),"-M",str(lib)]
        model=HW/"sim/xsd_command_model.sv"
        base=[work/n for n in ["atlas_xsd_maintenance.sv","atlas_xsd_transfer.sv","atlas_xsd_backend.sv","atlas_xsd_phy.sv"]]
        for delay in ("5.4","14.0"):
            out=work/"phy.vvp"
            subprocess.run([*comp,"-s","tb_xsd_phy","-Ptb_xsd_phy.CLOCK_HALF_NS=20",
                            "-Ptb_xsd_phy.REFRESH_LIMIT=175","-Ptb_xsd_phy.READ_DELAY_NS="+delay,
                            "-o",str(out),*map(str,base),str(model),str(HW/"tb_xsd_phy.sv")],check=True)
            subprocess.run([*sim,str(out)],check=True)
        out=work/"full.vvp"
        subprocess.run([*comp,"-s","tb_xsd_full_diag_top","-Ptb_xsd_full_diag_top.SLOW_MEMORY=1",
                        "-o",str(out),*(str(work/n) for n in names),str(model),str(HW/"tb_xsd_full_diag_top.sv")],check=True)
        subprocess.run([*sim,str(out)],check=True)
        print("PASS exact portable 25 MHz diagnostic, two PHY delays and full HDMI status")
if __name__=="__main__":
    main()
