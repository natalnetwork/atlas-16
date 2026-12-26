#!/usr/bin/env python3
"""Build a portable full-RAM HDMI diagnostic using exact fitted R2 controller.

The input ZIP is the previously reviewed R2 artifact; its hash is pinned
so the diagnostic changes only scanner/display/top/board I/O, not R2
PHY or controller. The integrated M3e17c worker remains a separate fit.
"""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT/"Hardware"
BASE = HW/"sdram_selftest"
R2_SHA = "7bbde57c625d7b98750e1bb7be9e58a051ef128b046d0bdd38ba688a4b6e6881"
BASELINE = {"atlas_xsd_maintenance.sv", "atlas_xsd_transfer.sv", "atlas_xsd_backend.sv", "atlas_xsd_phy.sv"}
GUIDE = """ATLAS-16 XSD25 FULL RAM HDMI DIAGNOSTIC

IMPORTANT: this diagnostic will OVERWRITE ALL 128 MiB of volatile SDRAM.
It never accesses HPS software, SD card, flash or any permanent storage.
Only use with the identified XSD v2.5 module on GPIO0 / JP1. Do not
attach/remove the module while powered.

1. Extract this ZIP into a NEW folder. Close the other Quartus project.
2. Open xsd_full_diag.qpf and select Processing > Start Compilation.
3. Zip the complete output_files_XSD25_FULL folder and send for review.
   Do NOT load the new SOF until pin and timing review passes.
4. After release: use JTAG only, Auto Detect, 5CSEBA6, Change File.
   Remove old SOF, select xsd_full_diag.sof, Program/Configure, Start.
5. Connect HDMI, briefly press KEY0 to restart the test. Wait for DONE.
   LED0 init; LED1 activity; LED2 PASS; LED3 any error; LED4 done/fault;
   LED5 HDMI initialization.

Every one of 67,108,864 16-bit WORD addresses is written, then read
and checked, for EACH of four patterns:
  low address bits XOR A5A5, inverse; high address bits XOR 5AC3, inverse.
These signatures jointly distinguish all 26 address bits and exercise
both states of each data bit. This is comprehensive address/data
coverage, not a proof of all dynamic/analog memory faults.
Data mismatches count and the test continues; transport faults stop.
Monitor shows cumulative WRITTEN / VERIFIED (target 10000000 hex,
i.e. 268,435,456 words each) and errors, first and last mismatch word
address, expected value and actual value. All numeric fields are hex.
At DONE, zero errors and full verified count mean this diagnostic PASS.
HDMI display uses FPGA logic only; no external-SDRAM framebuffer.
Send a monitor photo of the completed result.

The controller/PHY are byte-for-byte identical to the R2 physical
scratch-test design; the full scanner and HDMI wrapper are new, so
a separate actual Quartus fit/timing review is mandatory.
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("r2_zip", type=Path)
    parser.add_argument("output_zip", type=Path)
    options = parser.parse_args()
    assert hashlib.sha256(options.r2_zip.read_bytes()).hexdigest()==R2_SHA, "wrong R2 baseline ZIP"
    qsf=(BASE/"xsd_full_diag.qsf").read_text()
    names=re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$",qsf,re.M)
    flat=qsf
    for name in names:
        flat=flat.replace("SYSTEMVERILOG_FILE "+name,"SYSTEMVERILOG_FILE "+Path(name).name)
    root="Atlas-16-XSD25-FULL/"
    with zipfile.ZipFile(options.r2_zip) as old, zipfile.ZipFile(options.output_zip,"w",zipfile.ZIP_DEFLATED) as out:
        for name in names:
            basename=Path(name).name
            if basename in BASELINE:
                data=old.read(next(n for n in old.namelist() if n.endswith("/"+basename)))
            else:
                data=(BASE/name).read_bytes()
            out.writestr(root+basename,data)
        out.writestr(root+"xsd_full_diag.qsf",flat)
        out.writestr(root+"xsd_full_diag.qpf",(BASE/"xsd_full_diag.qpf").read_bytes())
        out.writestr(root+"xsd_full_diag.sdc",(BASE/"xsd_full_diag.sdc").read_bytes())
        out.writestr(root+"XSD_V25_GPIO0.csv",(ROOT/"Spec/XSD_V25_GPIO0.csv").read_bytes())
        out.writestr(root+"START-HIER.txt",GUIDE)
    with zipfile.ZipFile(options.r2_zip) as old, zipfile.ZipFile(options.output_zip) as z:
        assert z.testzip() is None
        for n in BASELINE:
            assert z.read(root+n)==old.read(next(x for x in old.namelist() if x.endswith("/"+n)))
        assert len(z.namelist())==15
    print("PASS portable ZIP integrity and identical R2 controller/PHY sources")
if __name__=="__main__":
    main()
