#!/usr/bin/env python3
"""Actual isolated masked-word RTL helper on new Writer tail-damage cases.

Does not link/execute a native partial renderer; receipt, planning, and
PRESENT costs are explicitly excluded. No physical or media operations.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(root,out):
 assert not out.exists() and not out.is_symlink();out.mkdir()
 env=dict(os.environ,VERILATOR_ROOT=str(root/'share/verilator'),PATH=str(root/'bin')+':'+os.environ['PATH'])
 with (out/'native.log').open('x') as log:
  subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_writer_append_damage_native.py'),'--fixture',str(out)],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
 asm=out/'word.asm';source=(ROOT/'Software/os/graphics_dirty_word.asm').read_text();asm.write_text('@DIRTY_WORD\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source)
 hack=out/'word.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(hack)],check=True)
 rom=out/'word.hex';rom.write_text(''.join(f'{int(x,2):04x}\n' for x in hack.read_text().splitlines()))
 exe=out/'obj';cmd=[str(root/'bin/verilator'),'--binary','--timing','-Wno-fatal','--top-module','tb_atlas_writer_dirty_word','--Mdir',str(exe),'-j','2',*[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_writer_dirty_word.sv')]]
 with (out/'build.log').open('x') as log:subprocess.run(cmd,check=True,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240)
 with (out/'rtl.log').open('x') as log:subprocess.run([str(exe/'Vtb_atlas_writer_dirty_word'),f'+rom={rom}',f'+fixture={out/"cases"}','+stop=2'],check=True,stdout=log,stderr=subprocess.STDOUT,timeout=180)
 text=(out/'rtl.log').read_text();rows=[list(map(int,l.split()[1:])) for l in text.splitlines() if l.startswith('WORD ')];count=int((out/'cases').read_text().splitlines()[0]);assert count==len(rows)>0 and f'PASS native masked-word helper cases={count} checks=' in text
 assert all(r[0]==i and r[1]<=400 and r[2]<=180 and r[5]==1 and r[6]==2 for i,r in enumerate(rows))
 groups=json.loads((out/'groups.json').read_text());result=[]
 for g in groups:
  start,end=g.pop('start'),g.pop('end');rs=rows[start:end]
  g.update(operations=len(rs),clocks=sum(r[1] for r in rs),retired=sum(r[2] for r in rs),stall_clocks=sum(r[3] for r in rs),reads=sum(r[4] for r in rs),writes=sum(r[5] for r in rs),selector_writes=sum(r[6] for r in rs))
  result.append(g)
 assert sum(g['operations'] for g in result)==count
 assert result==json.loads((ROOT/'Spec/atlas_writer_append_word_rtl_v1.json').read_text()),'isolated masked-word cycle ledger drift'
 (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));print('PASS',count,'isolated RTL masked-word operations; max helper clocks per event',max(g['clocks'] for g in result),'excludes plan/receipt/present; no physical release')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--verilator-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.verilator_root.resolve(),a.output.resolve())
