#!/usr/bin/env python3
"""Packed decoder + existing masked-word helper on actual synchronous CPU/bank RTL.
No native ROM integration or physical authority; planning/present excluded.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
from atlas_writer_damage_packet import CODES
from atlas_writer_dirty import NWORDS
ROOT=Path(__file__).resolve().parents[1]

def run(root,out):
 src=ROOT/'Software/os/graphics_dirty_packet_replay.asm';wrapper=src.read_text()
 assert not out.exists() and not out.is_symlink();out.mkdir()
 env=dict(os.environ,VERILATOR_ROOT=str(root/'share/verilator'),PATH=str(root/'bin')+':'+os.environ['PATH'])
 with (out/'native.log').open('x') as log:
  subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_writer_append_damage_native.py'),'--fixture',str(out)],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
 groups=json.loads((out/'groups.json').read_text());raw=(out/'cases').read_text().splitlines();count=int(raw[0]);cases=[list(map(int,l.split())) for l in raw[1:]];assert count==len(cases)==593
 records=[]
 for g in groups:
  prev=None
  for i in range(g['start'],g['end']):
   row=cases[i];a=row[2]*4096+row[3];assert prev is None or prev<a
   low,hi=a&65535,a>>16;flags=hi|(CODES[row[4]]<<2)
   records.append([*row,low,flags,int(prev is not None),0 if prev is None else prev&65535,0 if prev is None else prev>>16,0]);prev=a
 assert len(records)==count
 def negative(row,low,flags,pvalid=0,plow=0,phi=0,value=None):
  row=row[:];row[14]=1;row[16]=row[15];row[18]=0
  if value is not None:row[5]=value
  records.append([*row,low,flags,pvalid,plow,phi,1])
 # All malformed records must fail before any selector transaction.
 r=cases[0];a=r[2]*4096+r[3];low=a&65535;hi=a>>16;flags=hi|(CODES[r[4]]<<2)
 negative(r,low,flags|16);negative(r,NWORDS&65535,(NWORDS>>16)|4);negative(r,low,flags,1,low,hi);negative(r,low,flags,2);negative(r,low,flags,1,0,4);negative(r,low,flags,0,1,0);negative(r,low,4|hi,value=0x100)
 fixture=out/'packet-cases';fixture.write_text(str(len(records))+'\n'+''.join(' '.join(map(str,row))+'\n' for row in records))
 asm=out/'word.asm';asm.write_text('@DIRTY_PACKET_WORD\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+wrapper+'\n'+(ROOT/'Software/os/graphics_dirty_packet_decode.asm').read_text()+'\n'+(ROOT/'Software/os/graphics_dirty_word.asm').read_text())
 hack=out/'word.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(hack)],check=True)
 rom=out/'word.hex';rom.write_text(''.join(f'{int(x,2):04x}\n' for x in hack.read_text().splitlines()))
 exe=out/'obj';cmd=[str(root/'bin/verilator'),'--binary','--timing','-Wno-fatal','--top-module','tb_atlas_writer_dirty_word','-GPACKET=1','--Mdir',str(exe),'-j','2',*[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_writer_dirty_word.sv')]]
 with (out/'build.log').open('x') as log:subprocess.run(cmd,check=True,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240)
 with (out/'rtl.log').open('x') as log:subprocess.run([str(exe/'Vtb_atlas_writer_dirty_word'),f'+rom={rom}',f'+fixture={fixture}','+stop=2'],check=True,stdout=log,stderr=subprocess.STDOUT,timeout=240)
 text=(out/'rtl.log').read_text();rows=[list(map(int,l.split()[1:])) for l in text.splitlines() if l.startswith('WORD ')];assert len(rows)==len(records)
 assert all(r[0]==i and r[1]<=950 and r[2]<=450 and r[5]==1 and r[6]==2 for i,r in enumerate(rows[:count]))
 assert all(r[0]==i and r[4:]==[0,0,0] for i,r in enumerate(rows[count:],count)),rows[count:]
 old=json.loads((ROOT/'Spec/atlas_writer_append_word_rtl_v1.json').read_text());result=[]
 for g,before in zip(groups,old):
  rs=rows[g['start']:g['end']];entry=dict(event=g['event'],operations=len(rs),clocks=sum(r[1] for r in rs),retired=sum(r[2] for r in rs),reads=sum(r[4] for r in rs),writes=sum(r[5] for r in rs),selector_writes=sum(r[6] for r in rs))
  assert all(entry[k]==before[k] for k in ('operations','reads','writes','selector_writes'))
  entry['extra_clocks']=entry['clocks']-before['clocks'];result.append(entry)
 assert result==json.loads((ROOT/'Spec/atlas_writer_packet_replay_rtl_v1.json').read_text()),'packed native replay cycle ledger drift'
 (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));print(f'PASS {count} packed native replay operations plus {len(records)-count} rejected before selector; max helper clocks {max(x["clocks"] for x in result)}; no planner/receipt/present or physical authority')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.verilator_root.resolve(),a.output.resolve())
