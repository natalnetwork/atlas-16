#!/usr/bin/env python3
"""Inspect exact linked-candidate ARM object read boundaries."""
import argparse,hashlib,os,re,subprocess
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('build',type=Path);p.add_argument('cross',type=Path);a=p.parse_args()
 e=a.build/'drivers/fpga/atlas16/atlas_r11_etr_kernel.o';r=a.build/'drivers/reset/reset-socfpga.o'
 assert hashlib.sha256(e.read_bytes()).hexdigest()=='c41044c233bcabeea26670e2d4de2492959930dd7d5a1d8c1cf55c4a8ca56bd7'
 assert hashlib.sha256(r.read_bytes()).hexdigest()=='c9c15d1ead5438d4f16250a269d12976983240a4cb3d2d71c4e1663c306fc3f6'
 cross=a.cross.resolve();env=dict(os.environ,LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
 def dis(obj,sym):return subprocess.check_output([str(cross/'usr/bin/arm-linux-gnueabihf-objdump'),'-dr','--disassemble='+sym,str(obj)],text=True,env=env)
 sample=dis(e,'sample')
 offsets=[int(x) for x in re.findall(r'\bldr\s+r\d+,\s*\[r6, #(\d+)\]',sample)]
 assert offsets==[0xff0,0xff4,0xff8,0xffc,0xfc8,0xf00,0x20,0xc],offsets
 assert not re.search(r'\bstr\w*\s+\w+,\s*\[r6(?:,|\])',sample)
 assert sample.count('<precheck>')==2
 obs=dis(e,'atlas_r11_etr_observe')
 assert obs.count('R_ARM_CALL\tioremap')==1 and obs.count('R_ARM_CALL\tiounmap')==2
 assert re.search(r'mov\s+r1, #4096.*\n.*mov\s+r0, #24576.*\n.*movt\s+r0, #65280',obs)
 ck=dis(e,'precheck')
 assert re.search(r'ldr\s+r3, \[r3, #96\]',ck) and not re.search(r'str\w*\s+\w+,\s*\[r3(?:,|\])',ck)
 reset=dis(r,'atlas_r11_debug_reset_readback')
 assert 'ldr\tip, [ip]' in reset and 'ldr\tr2, [r2, #16]' in reset
 assert reset.count('dsb\tsy')==2 and not re.search(r'str\w*\s+\w+,\s*\[(?:r2|ip)(?:,|\])',reset)
 print('PASS exact ARM ETR page, eight read offsets, clock/readback and no store into mapped addresses')
if __name__=='__main__':main()
