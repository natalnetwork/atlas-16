#!/usr/bin/env python3
"""Independent test of experimental two-line read FIFO; no board build."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
EXP=HW/'experimental'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    p.add_argument('--mutants',action='store_true',help='verify data/order, reservation and overlap scoreboards reject deliberately broken RTL')
    a=p.parse_args()
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    source=EXP/'atlas_hps_ddr_backend_prefetch.sv';guard=EXP/'atlas_hps_ddr_prefetch_guard.sv'
    expected=(HW/'atlas_hps_ddr_guard.sv').read_text().replace('module atlas_hps_ddr_guard(','module atlas_hps_ddr_prefetch_guard(').replace('atlas_hps_ddr_backend backend(','atlas_hps_ddr_backend_prefetch backend(')
    assert guard.read_text()==expected,'candidate guard must have identical ownership and drain semantics'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'run.vvp'
        def run(top,rtl,expect_pass,extra=()):
            c=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,'-o',str(out),str(rtl),*map(str,extra),str(EXP/(top+'.sv'))],capture_output=True,text=True)
            if c.returncode:raise RuntimeError('elaboration failed: '+c.stderr)
            v=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],capture_output=True,text=True,timeout=30)
            if expect_pass:
                assert v.returncode==0 and 'PASS HPS DDR prefetch' in v.stdout,v.stdout+v.stderr
                print(v.stdout,end='')
            else:
                assert v.returncode!=0 and 'FATAL:' in v.stdout,v.stdout+v.stderr
                print(v.stdout.splitlines()[0])
        run('tb_hps_ddr_prefetch',source,True)
        run('tb_hps_ddr_prefetch_guard',source,True,[guard])
        if a.mutants:
            text=source.read_text()
            for name,before,after in (
                ('wrong_head','front=head?line1:line0','front=head?line0:line1'),
                ('overbook','!pending&&count<2','!pending&&count<3'),
                ('wrap_sentinel','next_issue<=next_issue+1\'b1','next_issue<={1\'b0,(next_issue[21:0]+22\'d1)}'),
                ('serial','!pending&&count<2','!pending&&count==0'),
                ('bad_simultaneous','default:;','2\'b11:count<=count+1\'b1; default:;'),
                ('bad_write_mask',"32'h3<<(lane*2)","32'h1<<(lane*2)"),
            ):
                assert text.count(before)==1,(name,before)
                mutated=Path(d)/(name+'.sv');mutated.write_text(text.replace(before,after))
                print('reject',name,end=': ')
                run('tb_hps_ddr_prefetch',mutated,False)
if __name__=='__main__':main()
