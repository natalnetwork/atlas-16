#!/usr/bin/env python3
"""Test source-only composite guard against synthetic callbacks on x86/A9."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cross',type=Path,default=ROOT.parent/'toolchain/arm-cross');p.add_argument('--qemu',type=Path,default=ROOT.parent/'toolchain/qemu-arm-offline/runtime/usr/bin/qemu-arm');a=p.parse_args()
 c=a.cross.resolve();q=a.qemu.resolve()
 for path,digest in {q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',
    c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'}.items():
  assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 base=ROOT/'Software/tools';src=base/'atlas_sd_internal_journal.c'
 args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-I'+str(ROOT/'Software/boot'),str(ROOT/'Software/boot/atlas_sd_boot_receipt.c'),str(ROOT/'Tools/atlas_sd_internal_journal_fixture.c'),'-Wl,--wrap=ioctl','-Wl,--wrap=__ioctl_time64']
 arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=[]
  for arch,cc,extra,runner in [('x86','gcc',['-fsanitize=undefined','-fno-sanitize-recover=all'],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(c/'usr/arm-linux-gnueabihf/lib')])]:
   exe=d/arch;subprocess.run([cc,*args,*extra,str(src),'-o',str(exe)],check=True,env=env)
   r=subprocess.run([*runner,str(exe)],capture_output=True,env=env);assert r.returncode==0,(arch,r.returncode,r.stdout,r.stderr);out.append(r.stdout);print(arch,r.stdout.decode().strip())
  assert out[0]==out[1];print('Paired SHA256',hashlib.sha256(out[0]).hexdigest())
  original=src.read_text()
  for label,old,new in (
   ('capacity pin','bytes==s->bytes&&','1&&'),
   ('internal partition pin','same_device(now.internal,s->pinned.internal)&&','1&&'),
   ('exchange partition pin','same_device(now.exchange,s->pinned.exchange);','1;'),
   ('post-status guard','rc==AVI_INTENT_LOST||atlas_sd_internal_journal_check(s)!=AVI_INTENT_OK','rc==AVI_INTENT_LOST'),
   ('sticky loss','if(s->lost)return AVI_INTENT_LOST;','if(0&&s->lost)return AVI_INTENT_LOST;'),
   ('mount scope guard','atlas_internal_journal_scope_check(s->journal)!=AVI_INTENT_OK||','0||'),
   ('unknown status refusal','if(rc<AVI_INTENT_OK||rc>AVI_INTENT_NOT_FOUND)return failed(out,AVI_INTENT_CORRUPT);','if(0)return failed(out,AVI_INTENT_CORRUPT);'),
   ('invalid profile refusal','(result.profile!=AVI_PROFILE_CREATE&&result.profile!=AVI_PROFILE_REPLACE)||','0||'),
   ('card CID guard','(s->card_bound&&!atlas_sd_cid_match(s->diskfd,s->disk,s->diskseq,s->cid))','0'),
   ('receipt capacity pin','(s->required_bytes&&a!=s->required_bytes)||','0||')):
   assert original.count(old)==(2 if label=='card CID guard' else 1),label
   mutant=d/'mutant.c';mutant.write_text(original.replace(old,new));exe=d/'mutant'
   subprocess.run(['gcc',*args,str(mutant),'-o',str(exe)],check=True,env=env)
   r=subprocess.run([str(exe)],capture_output=True,env=env);assert r.returncode!=0,label
   print('PASS compiling mutation rejected:',label)
if __name__=='__main__':main()
