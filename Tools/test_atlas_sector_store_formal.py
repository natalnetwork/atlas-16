#!/usr/bin/env python3
"""Prove the two actual Hack ALU datapaths equivalent when the sector is selected.

This is a combinational SAT model, not a physical FPGA timing measurement.
"""
import argparse
import re
import subprocess
import tempfile
from pathlib import Path

WRAPPER = '''
module prove_sector(input [15:0] a,d,sector,other, input [5:0] comp,
                    input use_m,selected,output good);
  wire [15:0] shared_result,isolated_result;
  wire [15:0] mem_read=selected?sector:other;
  hack_alu a_shared(d,use_m?mem_read:a,comp,shared_result,,);
  hack_alu a_isolated(d,use_m?sector:a,comp,isolated_result,,);
  assign good=shared_result==isolated_result;
endmodule
'''

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--yosys', default='yosys')
    a = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    cpu = (root/'Hardware/hack_cpu.sv').read_text()
    alu = re.findall(r'^module hack_alu\s*\(.*?^endmodule', cpu, re.M | re.S)
    assert len(alu) == 1
    with tempfile.TemporaryDirectory() as td:
        src = Path(td)/'cone.sv'
        src.write_text(alu[0] + WRAPPER)
        subprocess.run([a.yosys,'-Q','-p',f'read_verilog -sv {src}; hierarchy -top prove_sector; flatten; proc; opt; sat -verify -prove good 1 -set selected 1'],check=True)

if __name__ == '__main__':
    main()
