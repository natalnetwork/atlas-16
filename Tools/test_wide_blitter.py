#!/usr/bin/env python3
"""Experimental 720x480 and 854x480 blitter: complete fill, range, odd pixels and copy."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    a=p.parse_args();tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    hw=ROOT/'Hardware'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'wide-blitter.vvp'
        for profile in (0,1):
            subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_blitter_wide',
                        f'-Ptb_blitter_wide.PROFILE_854={profile}','-o',str(out),str(hw/'blitter.sv'),str(hw/'tb_blitter_wide.sv')],check=True)
            subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
if __name__=='__main__':main()
