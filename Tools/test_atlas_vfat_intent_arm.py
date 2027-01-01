#!/usr/bin/env python3
"""Execute real ATVFI1/2 intent C on host and emulated Cortex-A9.
Synthetic ordinary directories and synthetic identity only; no physical media.
"""
import argparse,hashlib,json,os,re,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange_faults import WRAPPERS
ROOT=Path(__file__).resolve().parents[1]
SOURCES=('atlas_vfat_intent.c','atlas_vfat_intent_replace.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_recovery_digest.c')
CASES=('success','empty','max','existing-same','existing-other','receipt-drift','stage-loss','publication-loss','replace')
FAULTS={# expected exchange result, intent persisted, target present, stage present
    'fault-intent-write':(10,False,False,False),'fault-intent-file-sync':(10,False,False,False),
    'fault-intent-dir-sync':(10,False,False,False),'fault-stage-write':(11,True,False,False),
    'fault-stage-sync':(7,True,False,False),'fault-stage-read':(7,True,False,False),
    'fault-rename-unsupported':(3,True,False,False),'fault-rename-uncertain':(9,True,False,True),
    'fault-final-sync':(9,True,True,False),'fault-final-syncfs':(9,True,True,False),'fault-final-read':(9,True,True,False)}

def wire(kind,payload):
 old=b'old' if kind=='replace' else None
 blob=bytearray(152);blob[:8]=b'ATVFI1\0\0' if old is not None else b'ATVFI2\0\0';blob[8:24]=bytes(range(1,17));blob[24:56]=bytes(range(1,33));blob[56:62]=b'PC.TXT'
 if old is not None: struct.pack_into('<I',blob,69,len(old));blob[73:105]=hashlib.sha256(old).digest()
 struct.pack_into('<I',blob,105,len(payload));blob[109:141]=hashlib.sha256(payload).digest()
 return bytes(blob)+hashlib.sha256(blob).digest()

def run(one,runner,exe,base,env):
 case=base/one;case.mkdir(parents=True);ext=case/'external';ext.mkdir();j=case/'journal';j.mkdir(mode=0o700)
 n=0 if one=='empty' else 4*1024*1024 if one=='max' else 515
 payload=(bytes((i*17+3)&255 for i in range(256))*((n+255)//256))[:n]
 p=ext/'PC.TXT';(ext/'KEEP').write_bytes(b'preserved')
 if one=='existing-same':p.write_bytes(payload)
 if one in ('existing-other','replace'):p.write_bytes(b'old')
 stdout=subprocess.check_output([*runner,str(exe),one,str(ext),str(j)],env=env,text=True,timeout=120).strip()
 values={k:int(v) for k,v in (field.split('=') for field in stdout.split())}
 expected=wire(one,payload);actual=(j/'INTENT.AVI').read_bytes();assert (ext/'KEEP').read_bytes()==b'preserved'
 assert values['zero']==1 and values['wrong']!=0,(one,values)
 if one in FAULTS:
  want,persisted,published,staged=FAULTS[one]
  assert (values['code'],bool(values['persisted']),bool(values['started']),p.exists(),(ext/'ATLASNEW.TMP').exists())==(want,persisted,persisted,published,staged),(one,values)
  assert actual==(b'' if one=='fault-intent-write' else expected),(one,'record retention')
  if persisted:assert values['obs']==0 and values['state']==(3 if published else 2 if staged else 1)
  if published:assert p.read_bytes()==payload
  if staged:assert (ext/'ATLASNEW.TMP').read_bytes()==payload
 else:assert values['intent']==0 and values['persisted']==1 and values['obs']==0 and actual==expected,(one,values)
 if one in ('success','empty','max'):assert values['code']==0 and values['state']==3 and p.read_bytes()==payload
 elif one=='replace':assert values['code']==0 and values['state']==5 and p.read_bytes()==payload
 elif one=='existing-same':assert values['code']==5 and values['state']==3 and p.read_bytes()==payload
 elif one=='existing-other':assert values['code']==5 and values['state']==0 and p.read_bytes()==b'old'
 elif one=='receipt-drift':assert values['started']==0 and values['state']==1 and not p.exists()
 elif one=='stage-loss':assert values['code'] in (2,9,10) and values['state'] in (0,2) and not p.exists() and (ext/'ATLASNEW.TMP').exists()
 elif one=='publication-loss':assert values['code'] in (2,9,10) and values['state']==3 and p.read_bytes()==payload
 files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(ext.iterdir())}
 return {'result':values,'intent_sha256':hashlib.sha256(actual).hexdigest(),'external_sha256':files}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sysroot',required=True,type=Path);p.add_argument('--qemu-arm',required=True,type=Path);p.add_argument('--cc',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 s=a.sysroot.resolve();env=dict(os.environ,PATH=str(s/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(s/'usr/lib/x86_64-linux-gnu'))
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT/'Software/tools')];files=[ROOT/'Tools/atlas_vfat_intent_arm_fixture.c',*(ROOT/'Software/tools'/n for n in SOURCES)]
 arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','--sysroot='+str(s),'-I'+str(s/'usr/include'),'-I'+str(s/'usr/include/arm-linux-gnueabihf'),'-L'+str(s/'usr/lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(s/'usr/lib/arm-linux-gnueabihf')]
 runner=[str(a.qemu_arm.resolve()),'-cpu','cortex-a9','-L',str(s/'usr/arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(s/'usr/lib/arm-linux-gnueabihf')]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);reports={}
  for arch,cc,extra,r in (('x86','gcc',[],[]),('arm',str(a.cc.resolve()),arm,runner)):
   exe=d/arch;subprocess.run([cc,*flags,*extra,*map(str,files),'-lcrypto','-o',str(exe)],check=True,env=env)
   root=d/(arch+'-data');root.mkdir();reports[arch]={c:run(c,r,exe,root,env) for c in CASES};print('PASS',arch,len(CASES),'actual durable-intent cases',flush=True)
   names={'openat':'openat64','pread':'pread64'} if arch=='arm' else {}
   text=WRAPPERS
   for k,v in names.items():
    for prefix in ('__real_','__wrap_'):text=re.sub(r'\b'+prefix+k+r'\b',prefix+v,text)
   w=d/(arch+'-wrapper.c');w.write_text(text);fault_exe=d/(arch+'-faults')
   wraps=['-Wl,--wrap='+names.get(k,k) for k in ('fsync','syncfs','write','pread','syscall','openat')]
   subprocess.run([cc,*flags,*extra,'-DATLAS_FAULT_FIXTURE',*map(str,files),str(w),*wraps,'-lcrypto','-o',str(fault_exe)],check=True,env=env)
   reports[arch].update({c:run(c,r,fault_exe,root,env) for c in FAULTS});print('PASS',arch,len(FAULTS),'injected syscall fault cases',flush=True)
  assert reports['x86']==reports['arm']
  if a.report:
   tool_versions={'x86':subprocess.check_output(['gcc','--version'],text=True,env=env).splitlines()[0],'arm':subprocess.check_output([str(a.cc.resolve()),'--version'],text=True,env=env).splitlines()[0],'qemu':subprocess.check_output([str(a.qemu_arm.resolve()),'--version'],text=True).splitlines()[0]}
   a.report.write_text(json.dumps({'exact_x86_arm_result':True,'normal_case_count':len(CASES),'fault_case_count':len(FAULTS),'physical_media':False,'physical_hps':False,'tool_versions':tool_versions,'results':reports},sort_keys=True,indent=2)+'\n')
  print('PASS 20 exact x86 / emulated Cortex-A9 results, canonical journal and external bytes; no physical media')
if __name__=='__main__':main()
