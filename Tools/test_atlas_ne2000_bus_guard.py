#!/usr/bin/env python3
"""Portable per-word guard exact tests and deliberate ownership mutations."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'Software/tools/atlas_ne2000_bus_guard.c';DRIVER=ROOT/'Software/tools/atlas_ne2000_host_driver.c';TEST=ROOT/'Tools/test_atlas_ne2000_bus_guard.c'
MUTANTS=[
 ('ignore-exact-lease','a.lifetime==b.lifetime&&a.lease==b.lease&&a.session==b.session','a.lifetime==b.lifetime&&a.session==b.session'),
 ('ignore-exact-lifetime','a.lifetime==b.lifetime&&a.lease==b.lease&&a.session==b.session','a.lease==b.lease&&a.session==b.session'),
 ('ignore-exact-session','a.lifetime==b.lifetime&&a.lease==b.lease&&a.session==b.session','a.lifetime==b.lifetime&&a.lease==b.lease'),
 ('skip-post-observe','if(g->active&&!matches(g)&&g->active)stop(g,ATLAS_NE_GUARD_AUTHORITY);','if(false&&g->active&&!matches(g)&&g->active)stop(g,ATLAS_NE_GUARD_AUTHORITY);'),
 ('ignore-provider-reentry','if(g->busy){stop(g,ATLAS_NE_GUARD_REENTRANT);return ATLAS_NE_BUS_REFUSED;}','if(g->busy){return ATLAS_NE_BUS_REFUSED;}'),
 ('leak-after-loss','if(!g->active)return result==ATLAS_NE_BUS_REFUSED?ATLAS_NE_BUS_REFUSED:ATLAS_NE_BUS_UNCERTAIN;','if(!g->active){if(!write)*read_data=word;return result==ATLAS_NE_BUS_REFUSED?ATLAS_NE_BUS_REFUSED:ATLAS_NE_BUS_UNCERTAIN;}'),
 ('invent-success-after-loss','if(!g->active)return result==ATLAS_NE_BUS_REFUSED?ATLAS_NE_BUS_REFUSED:ATLAS_NE_BUS_UNCERTAIN;','if(!g->active)return ATLAS_NE_BUS_OK;'),
 ('skip-sticky-close','g->active=false;if(g->reason==ATLAS_NE_GUARD_NONE)g->reason=reason;','if(g->reason==ATLAS_NE_GUARD_NONE)g->reason=reason;'),
]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cc',default='gcc');p.add_argument('--sanitize',action='store_true');p.add_argument('--mutations',action='store_true');a=p.parse_args()
 flags=['-std=c11','-Wall','-Wextra','-Werror']+(['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if a.sanitize else ['-O2'])
 env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
 with tempfile.TemporaryDirectory(prefix='atlas-ne-busguard-') as d:
  work=Path(d);out=work/'test';mutated=work/SRC.name
  def compile_run(src,positive):
   subprocess.run([a.cc,*flags,'-I',str(SRC.parent),str(TEST),str(DRIVER),str(src),'-o',str(out)],check=True)
   result=subprocess.run([str(out)],capture_output=True,text=True,cwd=work,env=env,timeout=10)
   if positive:assert result.returncode==0 and 'PASS' in result.stdout,(result.stdout,result.stderr);print(result.stdout.strip())
   else:assert result.returncode!=0 and 'Assertion' in result.stderr and 'failed' in result.stderr,(result.returncode,result.stdout,result.stderr)
  compile_run(SRC,True)
  if a.mutations:
   text=SRC.read_text()
   for name,before,after in MUTANTS:
    assert text.count(before)==1,(name,before);mutated.write_text(text.replace(before,after,1));compile_run(mutated,False);print('REJECT',name)
   print('PASS',len(MUTANTS),'per-word guard mutants rejected')
if __name__=='__main__':main()
