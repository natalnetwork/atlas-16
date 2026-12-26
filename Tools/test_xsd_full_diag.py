#!/usr/bin/env python3
"""Independent full scanner, text raster, CDC and combined behavioral top."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "Hardware"
TESTS = {
    "tb_xsd_full_memtest": ["atlas_xsd_full_memtest.sv"],
    "tb_diag_snapshot": ["atlas_diag_snapshot.sv"],
    "tb_xsd_memtest_screen": ["atlas_xsd_memtest_screen.sv"],
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root", type=Path, default=ROOT.parent/"toolchain/iverilog/usr")
    parser.add_argument("--package", type=Path, help="also test exact portable flat ZIP source")
    args = parser.parse_args()
    tool = args.iverilog_root.resolve()
    lib = tool/"lib/x86_64-linux-gnu/ivl"
    compiler = [str(tool/"bin/iverilog"), "-B", str(lib), "-g2005-sv"]
    sim = [str(tool/"bin/vvp"), "-M", str(lib)]
    base = HW/"sdram_selftest"
    qsf = (base/"xsd_full_diag.qsf").read_text()
    old = (base/"xsd_memdiag.qsf").read_text()
    video = (HW/"video_selftest/video_diag.qsf").read_text()
    def pins(text, prefix):
        return {name: pin for pin, name in re.findall(
            r"^set_location_assignment (PIN_\w+) -to (\S+)$", text, re.M)
            if name.startswith(prefix)}
    assert pins(qsf, "SDRAM_") == pins(old, "SDRAM_") and len(pins(qsf,"SDRAM_")) == 36
    assert pins(qsf, "HDMI_") == pins(video, "HDMI_") and len(pins(qsf,"HDMI_")) == 30
    for prefix in ("LED","KEY","CLOCK_50"):
        assert pins(qsf,prefix)==pins(old,prefix)
    bindings=re.findall(r"^set_location_assignment (PIN_\w+) -to (\S+)$",qsf,re.M)
    assert len(bindings)==74 and len({p for p,_ in bindings})==74
    assert len({n for _,n in bindings})==74
    for _,n in bindings:
        assert f'set_instance_assignment -name IO_STANDARD "3.3-V LVTTL" -to {n}' in qsf
    sdc=(base/"xsd_full_diag.sdc").read_text()
    assert len(re.findall(r"^create_clock ",sdc,re.M))==1
    assert len(re.findall(r"^create_generated_clock ",sdc,re.M))==3
    assert "set_clock_groups" not in sdc and not re.search(r"^set_false_path",sdc,re.M)
    assert "AS INPUT TRI-STATED" in qsf
    print("PASS full diagnostic source pin/clock contract: 74 unique pins, 36 SDRAM, 30 HDMI, 8 board",flush=True)
    with tempfile.TemporaryDirectory(prefix="atlas-full-ram-") as directory:
        work = Path(directory)
        def run(top, sources, flags=()):
            out = work/(top+".vvp")
            subprocess.run([*compiler,*flags,"-s",top,"-o",str(out),*map(str,sources)],check=True)
            subprocess.run([*sim,str(out)],check=True)
        for top, sources in TESTS.items():
            run(top,[HW/f for f in sources+[top+".sv"]])
        base = HW/"sdram_selftest"
        qsf = (base/"xsd_full_diag.qsf").read_text()
        sources = [(base/f).resolve() for f in re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$",qsf,re.M)]
        run("tb_xsd_full_diag_top",[*sources,HW/"sim/xsd_command_model.sv",HW/"tb_xsd_full_diag_top.sv"],["-DATLAS_BEHAVIORAL_XSD_PHY"])
        if args.package:
            with zipfile.ZipFile(args.package) as z:
                folder = work/"package"
                folder.mkdir()
                assert z.testzip() is None
                for member in z.infolist():
                    if member.is_dir(): continue
                    target = folder/Path(member.filename).name
                    assert not target.exists()
                    target.write_bytes(z.read(member))
            q = next(folder.glob("*.qsf")).read_text()
            names = re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$",q,re.M)
            assert all(Path(n).name==n and (folder/n).is_file() for n in names)
            run("tb_xsd_full_diag_top",[folder/n for n in names]+[HW/"sim/xsd_command_model.sv",HW/"tb_xsd_full_diag_top.sv"],["-DATLAS_BEHAVIORAL_XSD_PHY"])
            print("PASS exact portable full RAM diagnostic ZIP RTL")
if __name__=="__main__":
    main()
