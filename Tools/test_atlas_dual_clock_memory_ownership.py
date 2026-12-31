"""Logical collision guard stress for actual Sprite/scanline BRAM RTL.

Quartus cannot guarantee mixed-port read-during-write. The testbench
observes both ownership states and physical RAM enables on every clock
edge. Physical metastability/placement/STA are deliberately not inferred.
"""
import argparse,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    tool=a.iverilog_root.resolve();cc=[str(tool/"bin/iverilog"),"-B",str(tool/"lib/x86_64-linux-gnu/ivl")];vv=[str(tool/"bin/vvp")]
    results=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(module,tb,source,sys,pix,negative=False):
            exe=d/"tb.vvp"
            subprocess.run(cc+["-g2005-sv","-s",tb,f"-P{tb}.SYS_HALF={sys}",f"-P{tb}.PIX_HALF={pix}","-o",str(exe),str(source),str(HW/(tb+".sv"))],check=True,capture_output=True,text=True)
            r=subprocess.run(vv+[str(exe)],capture_output=True,text=True,timeout=30)
            if negative:
                assert r.returncode and ("ownership overlap" in r.stdout+r.stderr or "RAM read/write collision" in r.stdout+r.stderr),r.stdout+r.stderr
                print("REJECTED real RTL mutant",module,r.stdout.splitlines()[0])
            else:
                assert r.returncode==0,r.stdout+r.stderr
                assert "PASS" in r.stdout and re.search(r"ownership=[1-9]\d*",r.stdout)
                if module=="atlas_sprite_cache":assert re.search(r"independent bank overlap=[1-9]\d*",r.stdout)
                print(r.stdout.splitlines()[0]);results.append(r.stdout.splitlines()[0])
        for module,tb in (("atlas_sprite_cache","tb_atlas_sprite_cache"),("atlas_vga_line_slot","tb_vga_line_slot")):
            for sys,pix in ((5,13),(13,5),(10,10),(7,19),(34,14)):
                run(module,tb,HW/(module+".sv"),sys,pix)
        for module,tb,old,new in (
             ("atlas_sprite_cache","tb_atlas_sprite_cache","fill_bank<=!free0","fill_bank<=active_valid?active_bank:!free0"),
             ("atlas_vga_line_slot","tb_vga_line_slot","&& req==ack_sync[1]","&& (req==ack_sync[1]||(pixel_owned&&start))")):
            text=(HW/(module+".sv")).read_text();assert text.count(old)==1
            source=d/(module+".sv");source.write_text(text.replace(old,new))
            run(module,tb,source,5,13,negative=True)
        print("PASS",len(results),"independent clock cases, two compiling mutants rejected")
if __name__=="__main__":main()
