#!/usr/bin/env python3
"""Runnable actual-top mutants must fail the same opt-in CRC checks."""
import argparse,subprocess,tempfile
from pathlib import Path
from test_atlas_codesign_crc import ROOT,HW

def main(args):
    tool=args.iverilog_root.resolve()
    source=(HW/'atlas16_top.sv').read_text()
    cases=[
        ('classic_decode','assign sel_crc_candidate=hack_plus&&!cpu_rst_combined&&','assign sel_crc_candidate=!cpu_rst_combined&&',2,'Classic/disabled/reset aperture inert'),
        ('irq_decode','!cpu_irq_context_valid&&!overlay_selector_access&&','!overlay_selector_access&&',3,'IRQ context cannot read/mutate arithmetic session'),
        ('rmw_route',"wire [2:0] crc_offset=crc_candidate_write&&cpu_read_intent ?\n                                3'd7 : cpu_mem_addr[2:0];","wire [2:0] crc_offset=cpu_mem_addr[2:0];",0,'RMW must fault'),
        ('right_neighbor',"cpu_mem_addr>=16'h6600&&cpu_mem_addr<=16'h6607;","cpu_mem_addr>=16'h6600&&cpu_mem_addr<=16'h6608;",0,'neighbor apertures isolated'),
        ('loader_reset','atlas_crc32_mmio device(.clk(clk),.rst(cpu_rst_combined),','atlas_crc32_mmio device(.clk(clk),.rst(rst),',0,'loader halt flushes device'),
        ('overlay_alias',"""OVERLAY_SELECTOR_FIXTURE<16'h7000 &&
                                    !(CRC_MMIO_CANDIDATE!=0 &&
                                      OVERLAY_SELECTOR_FIXTURE>=16'h6600 &&
                                      OVERLAY_SELECTOR_FIXTURE<=16'h6607);""","OVERLAY_SELECTOR_FIXTURE<16'h7000;",None,'candidate address exclusion')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for tag,old,new,profile,expected in cases:
            assert source.count(old)==1,tag
            m=d/'atlas16_top.sv';m.write_text(source.replace(old,new,1))
            runner='test_atlas_crc32_top.py' if profile is not None else 'test_atlas_crc32_overlay_collision.py'
            which=['--profile',str(profile)] if profile is not None else ['--collision-only']
            p=subprocess.run(['python',str(ROOT/'Tools'/runner),'--iverilog-root',str(tool),'--top-source',str(m),*which],capture_output=True,text=True,timeout=300)
            if not p.returncode or 'FATAL:' not in p.stderr or expected not in p.stderr:
                raise RuntimeError(f'{tag}: wrong mutant outcome\n'+p.stdout[-3000:]+p.stderr[-3000:])
            print('REJECTED',tag,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');main(p.parse_args())
