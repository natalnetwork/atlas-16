"""Actual cold ATX3 loader at native shell entry; real IR2 CPU and DDR START."""
import argparse,hashlib,json,re,struct,subprocess,tempfile,os,sys,importlib.util
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atx3_native_load import cases,expect
from test_atx3_banked import BankNative,STATE_BANKS,FRAME_BANKS,assembled
from atlas_app import AppMachine,encode,TEXT,GUI,BOTH,START
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
ROOT=Path(__file__).resolve().parents[1]
BASE='66f660dd28abd4c1b40023b9a4659b42305f9195796e1bf08be69118482f7864'
def linked_expect(raw,n,s,*,app_begin=False):
 # Historical independent parser knows SYS32..39. Existing profiles
 # permit 40/41; explicit app-BEGIN profile also admits 42/43. Replace
 # only those allowed operands with structurally equivalent SYS39.
 if n!=len(raw) or s!=12 or n<24 or n%4: return expect(raw,n,s)
 data=bytearray(raw)
 for k in range(24,n,4):
  if k+4>n:break
  op,arg=struct.unpack_from('<HH',raw,k)
  if op==18 and arg in ((40,41,42,43) if app_begin else (40,41)):struct.pack_into('<H',data,k+2,39)
 return expect(bytes(data),n,s)
def vectors(path,*,short=False,faults=False,baseline=False,only=None,app_begin=False):
 rows=[];sample=next(iter(cases()))
 if not faults:
  for i,(raw,n,s) in enumerate(cases()):
   if short and i>6:break
   rows.append((0,n,s,linked_expect(raw,n,s,app_begin=app_begin),i%8,i%2,1,1,int(i%3==0),0,raw,None,None))
  # An actual native caller executes START via banked VM after loader,
  # including real old-owner teardown and new-owner publication.
  r,l=assembled()
  apps=[(editor_image(),TEXT),(editor_image(),GUI),(editor_image(writer=True),TEXT),
        (compile_app(COUNTER),TEXT),(compile_app(COUNTER),GUI)]
  code=[(13,809)]+[(1,0)]*808+[(18,35),(18,39),(21,0)]
  code += [(1,0)]*(1015-len(code))+[(18,35),(18,39),(21,0)]
  apps.extend([(encode(code,BOTH,0,1015,2048,100),TEXT),(encode(code,BOTH,0,1015,2048,100),GUI)])
  for i,(raw,mode) in enumerate(apps):
   b=BankNative(r,l,raw);oracle=AppMachine(raw,mode);b.event(START,mode,0,1,oracle)
   bank=b.m.ram[2806];assert bank==1
   rows.append((1,len(raw),12,1,(i+2)%8,1,mode,b.m.mem,1,0,raw,
       b.m.banks[STATE_BANKS[bank]][:64+b.m.mem],b.m.banks[FRAME_BANKS[bank]][:3764]))
 if faults and not baseline:
  raw,n,s=sample
  for k in range(1,15):
   if only is not None and k!=only:continue
   rows.append((2 if k in (3,4,5,6,7,8) else 0,n,s,1,3,0,TEXT,1,0,k,raw,None,None))
 with path.open('w') as f:
  f.write(f'{len(rows)}\n')
  for *meta,raw,state,frame in rows:
   f.write(' '.join(map(str,meta))+'\n')
   f.write(' '.join(f'{v:04x}' for v in struct.unpack('<2048H',raw[:4096].ljust(4096,b'\xa5')))+'\n')
   if state is not None:
    for x in (state,frame):f.write(' '.join(f'{v:04x}' for v in x)+'\n')
 return rows
def simulate(raw,labels,tool,*,expect_bank,short=False,faults=False,baseline=False,only=None,app_begin=False):
 lib=tool/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);(p/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  rows=vectors(p/'vectors',short=short,faults=faults,baseline=baseline,only=only,app_begin=app_begin)
  files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_atx3_loader_bank.sv']
  subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_atx3_loader_bank','-o',str(p/'tb'),*[str(ROOT/'Hardware'/f) for f in files]],check=True)
  args=dict(first='SHELL_APP_BEGIN',load='ATX3_LOAD',body='DOS2R_LOADER_BODY',page='DOS2R_LOADER_PAGE',
    restore='DOS2R_LOADER_RESTORE_WRITE',loaded='SHELL_APP_LOADED',started='SHELL_APP_STARTED',trap='DOS2R_LOADER_TRAP',
    fail='FAIL',timer='TIMER_ISR',owner_stop='DOS_OWNER_STOP',error='SHELL_APP_ERROR',gate='OVERLAY_GATE_DOS2R_LOADER_PAGE',return_='DOS2R_LOADER_RETURN')
  vals={k:labels[v][1] if v in labels else 32767 for k,v in args.items()}
  return subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(p/'tb'),f'+rom={p/"rom"}',f'+vectors={p/"vectors"}',f'+banked={int(expect_bank)}',
      *[f'+{k.rstrip("_")}={v}' for k,v in vals.items()]],capture_output=True,text=True,timeout=500)
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--baseline',action='store_true');p.add_argument('--red',action='store_true');p.add_argument('--short',action='store_true');p.add_argument('--faults',action='store_true');p.add_argument('--only',type=int);p.add_argument('--report',type=Path);p.add_argument('--app-stage',action='store_true');p.add_argument('--dos-scene',action='store_true');p.add_argument('--app-begin',action='store_true');p.add_argument('--app-dispatch',action='store_true');a=p.parse_args();assert not ((a.baseline or a.red) and (a.app_stage or a.dos_scene or a.app_begin or a.app_dispatch))
 if os.environ.get('ATLAS_LOADER_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_atx3_loader_bank',os.environ['ATLAS_LOADER_SOURCE']);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 source=profile_source(a.font,True);opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True,file_async_candidate=True,file_dispatch_candidate=True)
 old,*_=build_rom(source,**opts);assert hashlib.sha256(old).hexdigest()==BASE
 raw,_,labels,budget,_=build_rom(source,**opts,**({} if a.baseline or a.red else dict(file_loader_banked_candidate=True,file_app_stage_candidate=a.app_stage or a.dos_scene or a.app_begin or a.app_dispatch,file_scene_banked_candidate=a.dos_scene or a.app_begin or a.app_dispatch,file_app_begin_candidate=a.app_begin or a.app_dispatch,file_app_dispatch_candidate=a.app_dispatch)))
 r=simulate(raw,labels,a.iverilog_root.resolve(),expect_bank=not a.baseline,short=a.short,faults=a.faults,baseline=a.baseline,only=a.only,app_begin=a.app_begin or a.app_dispatch)
 print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
 m=re.search(r'PASS DOS2r (\d+) rows, (\d+) accepted loads, (\d+) START events, (\d+) traps, (\d+) checks, (\d+) retires, (\d+) loader retires, (\d+) event retires, (\d+) IRQs',r.stdout);assert m
 data=dict(zip('rows accepted start_events traps checks retires loader_retires event_retires irqs'.split(),map(int,m.groups())));data['start_rows']=[list(map(int,x.split()[1:])) for x in r.stdout.splitlines() if x.startswith('START ')]
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=budget,results=data),indent=2)+'\n')
if __name__=='__main__':main()
