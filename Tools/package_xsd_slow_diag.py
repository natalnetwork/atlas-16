#!/usr/bin/env python3
"""Controlled 25 MHz diagnostic from exact physically tested FULL-HF1.
Keep scanner, R2 transfer worker and PHY RTL byte-identical.
Only divide memory clock, tighten refresh interval in cycles, update
clock constraint, project/output names and visible diagnostic label.
"""
import argparse
import hashlib
from pathlib import Path
import zipfile

BASELINE_SHA = "461568e1873c606ad7663305ae57a6431d4f0886cd406d4034f74497a1b16c7b"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hf1_zip",type=Path)
    parser.add_argument("output_zip",type=Path)
    args=parser.parse_args()
    assert hashlib.sha256(args.hf1_zip.read_bytes()).hexdigest()==BASELINE_SHA,"wrong physical baseline"
    def change(text,old,new,expected=1):
        assert text.count(old)==expected,(old,text.count(old))
        return text.replace(old,new)
    with zipfile.ZipFile(args.hf1_zip) as old,zipfile.ZipFile(args.output_zip,"w",zipfile.ZIP_DEFLATED) as out:
        for info in old.infolist():
            if info.is_dir():continue
            name=Path(info.filename).name
            data=old.read(info)
            s=data.decode()
            if name=="atlas_xsd_maintenance.sv":
                s=change(s,"REFRESH_CUTOFF=220, FAULT_CUTOFF=330","REFRESH_CUTOFF=70, FAULT_CUTOFF=160")
                s=change(s,"for the 50 MHz profile.","for the dedicated 25 MHz diagnostic profile.")
            elif name=="atlas_xsd_full_diag_top.sv":
                s=change(s,"tester(.clk(CLOCK_50),.rst(sys_rst)","tester(.clk(pix_clk),.rst(pix_rst)")
                s=change(s,"controller(.clk(CLOCK_50),.rst(sys_rst)","controller(.clk(pix_clk),.rst(pix_rst)")
                s=change(s,"phy(.clk(CLOCK_50),.rst(sys_rst)","phy(.clk(pix_clk),.rst(pix_rst)")
                s=change(s,"snapshot(.sys_clk(CLOCK_50),.sys_rst(sys_rst)","snapshot(.sys_clk(pix_clk),.sys_rst(pix_rst)")
            elif name=="atlas_xsd_memtest_screen.sv":
                s=change(s,' ATLAS-16   XSD25 FULL RAM TEST         ',' ATLAS-16   XSD25 FULL RAM TEST 25MHZ   ')
            elif name=="xsd_full_diag.qsf":
                s=change(s,"output_files_XSD25_FULL","output_files_XSD25_FULL_25")
                s=change(s,"SDC_FILE xsd_full_diag.sdc","SDC_FILE xsd_full_diag_25.sdc")
                name="xsd_full_diag_25.qsf"
            elif name=="xsd_full_diag.qpf":
                s=change(s,'PROJECT_REVISION = "xsd_full_diag"','PROJECT_REVISION = "xsd_full_diag_25"')
                name="xsd_full_diag_25.qpf"
            elif name=="xsd_full_diag.sdc":
                line="create_generated_clock -name sdram_clk -source [get_ports CLOCK_50] -divide_by 1 [get_ports SDRAM_CLK]\n"
                s=change(s,line,"")
                pixel="create_generated_clock -name clk_25 -source [get_ports CLOCK_50] -edges {2 4 6} [get_registers {*clkgen|clk_div}]\n"
                s=change(s,pixel,pixel+"create_generated_clock -name sdram_clk -source [get_registers {*clkgen|clk_div}] -divide_by 1 [get_ports SDRAM_CLK]\n")
                # SDRAM delay constraints appear before the generated clock
                # in the original; reorder them after the new declaration.
                a=s.index("set xsdo");b=s.index("# No blanket false-path",a)
                delay=s[a:b];s=s[:a]+s[b:]
                after="create_generated_clock -name sdram_clk -source [get_registers {*clkgen|clk_div}] -divide_by 1 [get_ports SDRAM_CLK]\n"
                s=change(s,after,after+delay)
                name="xsd_full_diag_25.sdc"
            elif name=="START-HIER.txt":
                s=s.replace("xsd_full_diag.qpf","xsd_full_diag_25.qpf").replace("xsd_full_diag.sof","xsd_full_diag_25.sof").replace("output_files_XSD25_FULL","output_files_XSD25_FULL_25")
                s="CONTROLLED 25 MHz SDRAM TEST. Same four patterns, slower memory clock, same HDMI.\n\n"+s
            out.writestr("Atlas-16-XSD25-FULL-25/"+name,s.encode())
    with zipfile.ZipFile(args.hf1_zip) as old,zipfile.ZipFile(args.output_zip) as out:
        assert out.testzip() is None
        for n in ("atlas_xsd_transfer.sv","atlas_xsd_backend.sv","atlas_xsd_phy.sv","atlas_xsd_full_memtest.sv","atlas_diag_snapshot.sv","atlas_video_clock.sv","atlas_diag_hdmi_init.sv","XSD_V25_GPIO0.csv"):
            assert old.read("Atlas-16-XSD25-FULL/"+n)==out.read("Atlas-16-XSD25-FULL-25/"+n),n
    print("PASS 25 MHz package: exact scanner/PHY/worker, adjusted refresh and generated clock")
if __name__=="__main__":
    main()
