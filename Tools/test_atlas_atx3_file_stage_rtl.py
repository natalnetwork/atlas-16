"""DOS2s actual synchronous CPU/IR2/DDR prototype, no public SYS or I/O."""
import struct,tempfile,subprocess,argparse,os,sys,importlib.util,hashlib,json,re
from pathlib import Path
from test_atlas_atx3_file_stage import build_candidates,app
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',action='store_true');p.add_argument('--dos-scene',action='store_true');p.add_argument('--app-begin',action='store_true');p.add_argument('--app-dispatch',action='store_true');p.add_argument('--case');p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 if os.environ.get('ATLAS_STAGE_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_atx3_file_stage',os.environ['ATLAS_STAGE_SOURCE']);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 old,new=build_candidates(a.font,dos_scene=a.dos_scene,app_begin=a.app_begin,app_dispatch=a.app_dispatch);raw,labels,budget=old if a.baseline else new
 rows=[('even',0,4,'',256,1,2,0,1),('odd',0,3,'',256,1,2,0,1),('maximum',0,512,'',256,1,2,0,1),
 ('zero',0,0,'',256,6,0,0,0),('oversize',0,513,'',512,6,0,0,0),('negindex',65535,1,'',256,6,0,0,0),
 ('overrun',255,3,'',256,6,0,0,0),('edge',255,2,'',256,1,2,0,1),('duplicate',0,4,'duplicate',256,6,0,0,1),
 ('failed-event',0,4,'fail',256,3,0,0,1),('stale-launch',0,4,'',256,1,2,5,1),('commit-owner',0,4,'',256,0,1,6,1)]
 rows += [(name,0,4,'',256,0,0,k,0) for k,name in enumerate(('owner','mode','lease','file'),1)]
 if a.case:rows=[r for r in rows if r[0]==a.case]
 if a.baseline:rows=rows[:1]
 assert rows
 iv=a.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  with (d/'vectors').open('w') as f:
   f.write(str(len(rows))+'\n')
   for name,index,length,after,heap,status,marker,fault,irq in rows:
    rawapp=app(index,length,after,heap)
    f.write(' '.join(map(str,[len(rawapp),heap,status,marker,index,length,fault,irq]))+'\n')
    f.write(' '.join(f'{w:04x}' for w in struct.unpack('<2048H',rawapp.ljust(4096,b'\0')))+'\n')
    if marker==2:
     data=[0]*heap;data[0]=0x1234;data[1]=0xabcd;expected=data[index:index+(length+1)//2]
     if length%2:expected[-1]&=255
     expected +=[0]*(256-len(expected))
    else:expected=[0 if after else 0xface]*256
    f.write(' '.join(f'{w:04x}' for w in expected)+'\n')
  files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv']
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_app_stage','-o',str(d/'tb'),*[str(ROOT/'Hardware'/f) for f in files],str(ROOT/'Hardware/tb_atlas_app_stage.sv')],check=True)
  args=dict(first='SHELL_APP_BEGIN',load='ATX3_LOAD',body='DOS2R_LOADER_BODY',page='DOS2R_LOADER_PAGE',restore='DOS2R_LOADER_RESTORE_WRITE',
    loaded='SHELL_APP_LOADED',started='SHELL_APP_STARTED',trap='DOS2R_LOADER_TRAP',fail='FAIL',timer='TIMER_ISR',owner_stop='DOS_OWNER_STOP',
    error='SHELL_APP_ERROR',gate='OVERLAY_GATE_DOS2R_LOADER_PAGE',return_='DOS2R_LOADER_RETURN',commit='A3B_RESTORED_COMMIT',stage_irq='DOS2S_COPY',
    key='SHELL_APP_KEY',key_done='SHELL_APP_KEY_DONE',render='SHELL_APP_RENDER_OK',key_poll='KEY_POLL',
    scrub_lo='DOS2S_SCRUB_DATA',scrub_hi='DOS2S_SCRUB_META',restore_app='SHELL_APP_RESTORE',restore_owner='DOS_OWNER_AFTER_RESTORE')
  vals={k:labels[v][1] if v in labels else 32767 for k,v in args.items()}
  q=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(d/'tb'),f'+rom={d/"rom"}',f'+vectors={d/"vectors"}',*[f'+{k.rstrip("_")}={v}' for k,v in vals.items()]],capture_output=True,text=True,timeout=400)
  print(q.stdout,end='');print(q.stderr,end='');q.check_returncode()
  m=re.search(r'PASS DOS2s (\d+) actual CPU stage rows, (\d+) committed, (\d+) denied, (\d+) checks, (\d+) retires, (\d+) IRQs',q.stdout);assert m
  if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=budget,results=dict(zip('rows committed denied checks retires irqs'.split(),map(int,m.groups()))),cases=[x for x in q.stdout.splitlines() if x.startswith('PASS DOS2s stage')]),indent=2)+'\n')
if __name__=='__main__':main()
