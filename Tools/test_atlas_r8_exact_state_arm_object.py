#!/usr/bin/env python3
"""Actual ARM compiler must compare the entire three-bit enum before accepting."""
import re,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]);assert p.is_file()
for name,wanted in [('socfpga_fpga_ops_configure_init',(1,2)),('socfpga_fpga_ops_configure_complete',(4,))]:
 d=subprocess.check_output(['arm-linux-gnueabihf-objdump','-dr','--disassemble='+name,str(p)],text=True)
 for mode in wanted:
  assert re.search(r'and\s+(r\d+),\s*r\d+, #7\s*\n[^\n]*cmp\s+\1, #'+str(mode)+r'\s*\n[^\n]*beq\s',d),f'missing exact comparison {name}:{mode}'
print('PASS ARM machine instructions mask 3 bits then compare enum values 1, 2, 4 exactly')
