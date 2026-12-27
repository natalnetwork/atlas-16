#!/usr/bin/env python3
"""Verify fixed 427-word/three-slot prefetch, held offer and abort/drain."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT/'Hardware'/'experimental'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    p.add_argument('--mutants',action='store_true')
    a=p.parse_args()
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    rtl=EXP/'atlas_854_burst_prefetch.sv'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'prefetch.vvp'
        def run(src,passed):
            c=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_854_burst_prefetch','-o',str(out),str(src),str(EXP/'atlas_854_line_slot.sv'),str(EXP/'tb_854_burst_prefetch.sv')],capture_output=True,text=True)
            assert c.returncode==0,c.stderr
            v=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],capture_output=True,text=True,timeout=60)
            if passed:
                assert v.returncode==0 and 'PASS 854 burst prefetch' in v.stdout,v.stdout+v.stderr
                print(v.stdout,end='',flush=True)
            else:
                assert v.returncode and 'FATAL:' in v.stdout,v.stdout+v.stderr
                print(v.stdout.splitlines()[0],flush=True)
        run(rtl,True)
        if a.mutants:
            text=rtl.read_text()
            for name,before,after in (
                ('wrong_pitch','(wide_y<<1)+wide_y','(wide_y<<1)'),
                ('unaligned_first',"6'd32-{2'b0,next_base[3:0]}","6'd32"),
                ('wrong_length',"new_line_words=9'd427","new_line_words=9'd426"),
                ('retract_offer','!rst && state==SEND;','!rst && state==SEND && !cancelled;'),
            ):
                assert text.count(before)==1,(name,before)
                mutated=Path(d)/(name+'.sv');mutated.write_text(text.replace(before,after))
                print('reject',name,end=': ',flush=True);run(mutated,False)
if __name__=='__main__':main()
