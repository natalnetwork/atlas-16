"""Linux trusted-ledger candidate, isolated durability fault injection."""
import argparse,os,subprocess,tempfile
from pathlib import Path
from ne2000_host_test_target import add_target_options,target_flags,test_command
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'Software/tools'
SOURCE=TOOLS/'atlas_ne2000_lifetime.c'
TEST=ROOT/'Tools/test_atlas_ne2000_lifetime.c'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sanitize',action='store_true');p.add_argument('--mutations',action='store_true');add_target_options(p);a=p.parse_args();flags=target_flags(p,a)
    with tempfile.TemporaryDirectory(prefix='atlas-ne-lifetime-unit-') as td:
        d=Path(td);exe=d/'test'
        base=[a.cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(TOOLS),*flags]
        def run(src,negative=False):
            subprocess.run([*base,str(TEST),str(src),'-Wl,--wrap=fsync','-Wl,--wrap=renameat','-o',str(exe)],check=True)
            r=subprocess.run(test_command(a,exe),capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0','ATLAS_LIFE_TEST_ROOT':str(d)},cwd=d,timeout=30 if a.qemu_arm else 10)
            if negative:assert r.returncode!=0 and 'Assertion' in r.stderr,(src,r.stdout,r.stderr)
            else:print(r.stdout,end='');r.check_returncode()
        run(SOURCE)
        if a.mutations:
            text=SOURCE.read_text()
            for name,before,after in (
                ('allow world-accessible directory','&&(s.st_mode&07777)==0700',''),
                ('ignore complement','if(get64(record+16)!=~v)return false;','if(false&&get64(record+16)!=~v)return false;'),
                ('skip file durability','return fsync(fd)==0;','return true;'),
                ('skip directory durability','if(fsync(d)<0)return ATLAS_NE_LIFE_UNCERTAIN;','if(false&&fsync(d)<0)return ATLAS_NE_LIFE_UNCERTAIN;'),
                ('skip exclusive lock','if(flock(*fd,LOCK_EX|LOCK_NB)<0){','if(false&&flock(*fd,LOCK_EX|LOCK_NB)<0){'),
                ('allow hardlink','&&s->st_nlink==1',''),
                ('permit wrap','if(last==UINT64_MAX){r=ATLAS_NE_LIFE_EXHAUSTED;goto done;}','if(false&&last==UINT64_MAX){r=ATLAS_NE_LIFE_EXHAUSTED;goto done;}'),
                ('ignore final durable readback','if(close(verify)<0||!exact)return ATLAS_NE_LIFE_UNCERTAIN;','if(close(verify)<0||(false&&!exact))return ATLAS_NE_LIFE_UNCERTAIN;'),
                ('publish candidate after rename failure','if(renameat(d,NEXT,d,STATE)<0)return ATLAS_NE_LIFE_UNCERTAIN;','if(renameat(d,NEXT,d,STATE)<0)return ATLAS_NE_LIFE_OK;'),
            ):
                assert text.count(before)==1,(name,before)
                mutant=d/'mutant.c';mutant.write_text(text.replace(before,after));run(mutant,True);print('Rejected:',name)
if __name__=='__main__':main()
