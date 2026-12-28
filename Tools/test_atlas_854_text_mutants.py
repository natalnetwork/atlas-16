#!/usr/bin/env python3
"""Verify the raster/ownership oracle actually rejects injected faults."""
from pathlib import Path
import shutil,subprocess,argparse,concurrent.futures
ROOT=Path(__file__).resolve().parents[1];EXP=ROOT/'Hardware/experimental'
MUTANTS={'partial_publish':("filling&&!pending&&stage_count==12'd3604","filling&&!pending"),
         'unframed_publish':('if(frame_start&&req_sync[1]!=front_bank)','if(req_sync[1]!=front_bank)'),
         'reversed_glyph':("font_q[3'd7-x1]","font_q[x1]"),
         'short_row':("glyph_y==4'd13","glyph_y==4'd12")}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('fixture',type=Path);p.add_argument('outdir',type=Path);a=p.parse_args();d=a.outdir.resolve();d.mkdir(parents=True,exist_ok=False)
 tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
 src=(EXP/'atlas_854_text_mode.sv').read_text()
 def run(item):
  name,(old,new)=item;assert src.count(old)==1;work=d/name;work.mkdir()
  for n in ('atlas_text8x14.hex','independent-font.hex','cells-a.hex','cells-b.hex'):shutil.copyfile(a.fixture/n,work/n)
  f=work/'mutant.sv';f.write_text(src.replace(old,new,1));exe=work/'test.vvp'
  subprocess.run([*cc,'-g2012','-s','tb_atlas_854_text_mode','-o',str(exe),str(EXP/'atlas_854_scanout.sv'),str(f),str(EXP/'tb_atlas_854_text_mode.sv')],check=True,cwd=work,capture_output=True,text=True)
  r=subprocess.run([*vm,str(exe)],cwd=work,capture_output=True,text=True,timeout=180);(work/'out.log').write_text(r.stdout+r.stderr)
  assert r.returncode!=0 and 'FATAL:' in r.stdout,(name,r.returncode,r.stdout[-500:]);return f'PASS {name} rejected: {r.stdout.splitlines()[0]}'
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for result in pool.map(run,MUTANTS.items()):print(result,flush=True)
if __name__=='__main__':main()
