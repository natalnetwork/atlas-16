#!/usr/bin/env python3
"""Actual serial CRC MMIO endpoint checks, including negative mutants."""
import argparse,subprocess,tempfile
from pathlib import Path
from test_atlas_codesign_crc import ROOT,EXP
def main(args):
    tool=args.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    src=EXP/'atlas_crc32_mmio.sv'
    tests=[('actual',None,None),('busy_accept','offset==3&&ready','offset==3&&active&&!fault'),
           ('expose_partial','if(done)rdata=crc[31:16]','rdata=crc[31:16]'),
           ('no_sticky_fault','active<=0;fault<=1;accepted<=0','active<=0;fault<=0;accepted<=0'),
           ('bad_count','accepted<=accepted+1\'b1','accepted<=accepted+2\'d2'),
           ('lost_abort','if(rst||!enable||abort)','if(rst||!enable)')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for name,old,new in tests:
            candidate=src
            if old:
                s=src.read_text();assert s.count(old)==1,(name,s.count(old))
                candidate=d/'mutant.sv';candidate.write_text(s.replace(old,new))
            exe=d/'bench'
            cp=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_crc32_mmio','-o',str(exe),str(EXP/'atlas_crc32_experiment.sv'),str(candidate),str(EXP/'tb_atlas_crc32_mmio.sv')],capture_output=True,text=True)
            if cp.returncode:raise RuntimeError(cp.stderr)
            p=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=60)
            if old:
                assert p.returncode and 'FATAL:' in p.stdout,(name,p.stdout)
                print('REJECTED',name)
            else:
                assert not p.returncode and 'PASS isolated CRC MMIO 13470 checks, 36 complete transactions' in p.stdout,p.stdout
                print(p.stdout.strip())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');main(p.parse_args())
