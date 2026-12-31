"""Actual Hack+ synchronous CPU and banked VM; bounded text accept model."""
import argparse,hashlib,struct,subprocess,tempfile,json,re,os,sys,importlib.util
from pathlib import Path
from test_atlas_atx3_file_begin import builds,app,cases,envelope
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');p.add_argument('--app-dispatch',action='store_true');a=p.parse_args()
 if os.environ.get('ATLAS_APP_BEGIN_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_atx3_file_begin',os.environ['ATLAS_APP_BEGIN_SOURCE']);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 if a.app_dispatch:
  from test_atlas_atx3_file_begin_dispatch import candidate
  raw,l,b=candidate(a.font)
 else:raw,l,b=builds(a.font)
 rows=[(n,d,k,w,0) for n,d,k,w in cases()]+[(n,envelope(),None,0,i) for i,n in enumerate(('owner','mode','no-grant','armed','wrong-marker','stale-descriptor','busy-render'),1)]
 rows += [('duplicate',envelope(),None,0,8),('failed-event',envelope(),None,0,9),('publish-owner',envelope(),None,0,10)]
 if a.case:rows=[r for r in rows if r[0]==a.case]
 assert rows
 iv=a.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  with (d/'vectors').open('w') as f:
   f.write(str(len(rows))+'\n')
   for name,data,count,want,fault in rows:
    exe=app(data,count=count,after='duplicate' if fault==8 else 'fail' if fault==9 else '');length=len(data) if count is None else count
    status=6 if fault==8 else 3 if fault==9 else 1
    f.write(' '.join(map(str,[len(exe),256,status,2 if status==1 else 0,0,length,fault,1,want]))+'\n')
    f.write(' '.join(f'{w:04x}' for w in struct.unpack('<2048H',exe.ljust(4096,b'\0')))+'\n')
    f.write(' '.join(f'{w:04x}' for w in struct.unpack('<256H',(data[:length] if status==1 else b'').ljust(512,b'\0')))+'\n')
    op,flags,size,n,digest=struct.unpack('<HHI16s32s',data)
    f.write(' '.join(f'{w:04x}' for w in [op,flags,32,0,0,size&65535,size>>16,*struct.unpack('<8H',n)])+'\n')
    f.write(' '.join(f'{w:04x}' for w in struct.unpack('<16H',digest))+'\n')
  files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_app_begin.sv']
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_app_begin','-o',str(d/'tb'),*[str(ROOT/'Hardware'/f) for f in files]],check=True)
  args=dict(first='SHELL_APP_BEGIN',load='ATX3_LOAD',body='DOS2R_LOADER_BODY',page='DOS2R_LOADER_PAGE',restore='DOS2R_LOADER_RESTORE_WRITE',
    loaded='SHELL_APP_LOADED',started='SHELL_APP_STARTED',trap='DOS2R_LOADER_TRAP',fail='FAIL',timer='TIMER_ISR',owner_stop='DOS_OWNER_STOP',
    error='SHELL_APP_ERROR',gate='OVERLAY_GATE_DOS2R_LOADER_PAGE',return_='DOS2R_LOADER_RETURN',commit='A3B_RESTORED_COMMIT',stage_irq='DOS2S_COPY',
    key='SHELL_APP_KEY',key_done='SHELL_APP_KEY_DONE',render='SHELL_APP_RENDER',key_poll='KEY_POLL',
    scrub_lo='DOS2S_SCRUB',scrub_hi='DOS2S_SCRUB_META',restore_app='SHELL_APP_RESTORE',restore_owner='DOS_OWNER_AFTER_RESTORE',
    typed_trap='DOS2U_TRAP',prep='DOS2U_PREPARE',publish='DOS2U_PUBLISH',bad_lo='DOS2U_BAD_DATA',bad_hi='DOS2U_BAD_META')
  q=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(d/'tb'),f'+rom={d/"rom"}',f'+vectors={d/"vectors"}',*[f'+{k.rstrip("_")}={l[v][1]}' for k,v in args.items()]],capture_output=True,text=True,timeout=500)
  print(q.stdout,end='');print(q.stderr,end='');q.check_returncode()
  m=re.search(r'PASS DOS2u (\d+) actual CPU typed rows, (\d+) prepared, (\d+) trapped, (\d+) checks, (\d+) retires, (\d+) IRQs',q.stdout);assert m
  if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=b,results=dict(zip('rows prepared trapped checks retires irqs'.split(),map(int,m.groups()))),cases=[x for x in q.stdout.splitlines() if x.startswith('PASS DOS2u row')]),indent=2)+'\n')
if __name__=='__main__':main()
