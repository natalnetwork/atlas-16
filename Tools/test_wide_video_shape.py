#!/usr/bin/env python3
"""Generic inferred line RAM/logic checks; not a Cyclone V timing report."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--yosys',default='yosys');a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'shape.json'
        for wide,depth in ((0,256),(1,360)):
            cmd=f'read_verilog -sv "{HW/"atlas_vga_line_slot.sv"}" "{HW/"atlas_vga_line_pool.sv"}"; '
            cmd+=f'chparam -set WIDE_720 {wide} -set ROW_BITS {8+wide} -set INDEX_BITS {8+wide} atlas_vga_line_pool; '
            cmd+='hierarchy -check -top atlas_vga_line_pool; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; '
            cmd+=f'write_json "{out}"'
            subprocess.run([a.yosys,'-Q','-T','-q','-p',cmd],check=True)
            cells=json.loads(out.read_text())['modules']['atlas_vga_line_pool']['cells']
            mem=[]
            for cell in cells.values():
                assert cell['type'] not in ('$mul','$dlatch'),cell['type']
                if cell['type']=='$mem_v2':
                    props=cell['parameters']
                    mem.append({k:int(props[k],2) for k in ('WIDTH','SIZE','RD_PORTS','WR_PORTS','RD_CLK_ENABLE','WR_CLK_ENABLE')})
            expected=dict(WIDTH=16,SIZE=depth,RD_PORTS=1,WR_PORTS=1,RD_CLK_ENABLE=1,WR_CLK_ENABLE=1)
            assert len(mem)==2 and all(m==expected for m in mem),mem
            print(f'PASS profile wide={wide}: two {depth}x16 dual-clock line RAMs, no multiplier/latch/SCC')
if __name__=='__main__':main()
