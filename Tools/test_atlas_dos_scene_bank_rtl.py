"""Actual synchronous Hack+ CPU, IR2 and source IRQ; compare exact DOS2s stage."""
import argparse,hashlib,json,struct,subprocess,tempfile,os,importlib.util,sys
from pathlib import Path
from test_atlas_dos_scene_bank import build_candidates,trace
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--kind',type=int);p.add_argument('--app-begin',action='store_true');p.add_argument('--app-dispatch',action='store_true');a=p.parse_args()
 if os.environ.get('ATLAS_DOS_SCENE_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_dos_scene_bank',os.environ['ATLAS_DOS_SCENE_SOURCE']);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 old,new=build_candidates(a.font,app_begin=a.app_begin,app_dispatch=a.app_dispatch);raw,labels,budget=new;writes,n=trace(old)
 rows=[(s,i,0) for s in range(8) for i in (0,1)]+[(3,0,k) for k in range(1,28)]
 if a.kind is not None:rows=[r for r in rows if r[2]==a.kind]
 assert rows
 tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  (d/'trace').write_text(''.join(f'{addr:04x}{v:04x}\n' for addr,v in writes))
  (d/'cases').write_text(str(len(rows))+'\n'+'\n'.join(' '.join(map(str,row)) for row in rows)+'\n')
  subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_dos_scene_bank','-o',str(d/'tb'),*[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_dos_scene_bank.sv')]],check=True)
  args={'entry':'GFX_DEMO_DRAW','target':'GFX_RUN_NEXT','deny':'DOS2T_SCENE_DENIED','trap':'DOS2T_SCENE_TRAP','timer':'TIMER_ISR','pageentry':'DOS2T_SCENE_PAGE','returnwrite':'DOS2T_SCENE_RESTORE_WRITE','gate':'OVERLAY_GATE_DOS2T_SCENE_PAGE','returnpc':'DOS2T_SCENE_RETURN','caller':'GFX_DESKTOP_DREW'}
  r=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(d/'tb'),f'+rom={d/"rom"}',f'+trace={d/"trace"}',f'+fixture={d/"cases"}',*[f'+{k}={labels[v][1]}' for k,v in args.items()]],capture_output=True,text=True,timeout=240)
  print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
  found=[dict(zip(('row','selector','kind','retires','logical_clocks','stage_writes','selector_writes','irq_returns'),map(int,line.split()[1:]))) for line in r.stdout.splitlines() if line.startswith('SCENE_ROW ')]
  assert len(found)==len(rows)
  checks=int(next(line.split()[-2] for line in r.stdout.splitlines() if line.startswith('PASS DOS2t scene RTL ')))
  result={'rom_sha':hashlib.sha256(raw).hexdigest(),'budget':budget,'old_stage_retires':n,'old_stage_trace_sha256':hashlib.sha256(b''.join(struct.pack('<HH',addr,v) for addr,v in writes)).hexdigest(),'checks':checks,'rows':found}
  if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
