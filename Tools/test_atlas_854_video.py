#!/usr/bin/env python3
"""Independent 854x480 scanout and logical three-row-store verification."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import json

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'/'experimental'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    p.add_argument('--yosys',type=Path,help='optional generic RTL/dual-clock RAM checks')
    p.add_argument('--mutants',action='store_true',help='check deliberately broken mapper/row-release rules')
    p.add_argument('--only',choices=('scanout','pool'),help='run only one of the long fixtures')
    a=p.parse_args()
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    scan=HW/'atlas_854_scanout.sv';slot=HW/'atlas_854_line_slot.sv';pool=HW/'atlas_854_line_pool.sv'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'video.vvp'
        def run(top,rtl,expect_pass,extra=()):
            c=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,'-o',str(out),str(rtl),*map(str,extra),str(HW/(top+'.sv'))],capture_output=True,text=True)
            if c.returncode:raise RuntimeError('elaboration failed: '+c.stderr)
            # CPU-independent wall timeout permits a longer full raster run.
            v=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],capture_output=True,text=True,timeout=600)
            if expect_pass:
                assert v.returncode==0 and 'PASS 854' in v.stdout,v.stdout+v.stderr
                print(v.stdout,end='',flush=True)
            else:
                assert v.returncode!=0 and 'FATAL:' in v.stdout,v.stdout+v.stderr
                print(v.stdout.splitlines()[0],flush=True)
        if a.only!='pool':run('tb_atlas_854_scanout',scan,True)
        if a.only!='scanout':run('tb_atlas_854_line_pool',scan,True,[slot,pool])
        if a.mutants:
            text=scan.read_text()
            for name,before,after in (
                ('wrong_x',"11'd427","11'd426"),
                ('wrong_y',"3'd2;","3'd1;"),
                ('wrong_stride',"source_row_base+26'd427","source_row_base+26'd428"),
                ('early_retire',"vcount<10'd720&&y_step;","vcount<10'd720;"),
            ):
                assert text.count(before)==1,(name,before)
                mutated=Path(d)/(name+'.sv');mutated.write_text(text.replace(before,after))
                print('reject',name,end=': ',flush=True)
                run('tb_atlas_854_scanout',mutated,False)
            if a.only!='scanout':
                pool_text=pool.read_text()
                before="if(pixel_rst||frame_start)";assert pool_text.count(before)==1
                mutated=Path(d)/'blank_unlock.sv';mutated.write_text(pool_text.replace(before,"if(pixel_rst||frame_start||!look_needed)"))
                print('reject blank_unlock',end=': ',flush=True)
                run('tb_atlas_854_line_pool',scan,False,[slot,mutated])
        if a.yosys:
            def yosys(script):
                subprocess.run([str(a.yosys.resolve()),'-Q','-T','-p',script],check=True)
            synth_common='; proc; opt; check -assert; scc -expect 0; select -assert-none t:$mul t:$div t:$mod t:$dlatch'
            yosys(f'read_verilog -sv {scan}; hierarchy -check -top atlas_854_scanout'+synth_common)
            shape=Path(d)/'pool.json'
            yosys(f'read_verilog -sv {slot} {pool}; hierarchy -check -top atlas_854_line_pool; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; select -assert-none t:$mul t:$div t:$mod t:$dlatch; write_json {shape}')
            cells=json.loads(shape.read_text())['modules']['atlas_854_line_pool']['cells']
            mem=[{k:int(c['parameters'][k],2) for k in ('WIDTH','SIZE','WR_PORTS','RD_PORTS','WR_CLK_ENABLE','RD_CLK_ENABLE')} for c in cells.values() if c['type']=='$mem_v2']
            assert len(mem)==3 and all(m==dict(WIDTH=16,SIZE=427,WR_PORTS=1,RD_PORTS=1,WR_CLK_ENABLE=1,RD_CLK_ENABLE=1) for m in mem),mem
            print('PASS 3 independent 427x16 dual-clock RAMs; no multiply/divide/latch/SCC')
if __name__=='__main__':main()
