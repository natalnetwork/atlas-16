"""Exact pinned-source no-fallback transformation; never boot."""
import argparse,hashlib,re,subprocess,tempfile
from pathlib import Path
from patch_atlas_isolated_init_fallback import patch,validate,PIN
def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('unsafe variant accepted')
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--patched-source',type=Path);p.add_argument('--build',type=Path);a=p.parse_args()
 data=(a.source/'init/main.c').read_bytes();assert hashlib.sha256(data).hexdigest()==PIN
 out=patch(data);validate(out);assert patch(data)==out
 assert b'prepare_namespace();' not in out
 assert b'try_to_run_init_process(' not in out
 assert out.count(b'run_init_process("/init")')==1
 assert b'panic("Atlas16 isolated /init execution failed (error %d)", ret);' in out
 assert b'panic("Atlas16 isolated /init missing or inaccessible");' in out
 for old,new in ((b'run_init_process("/init")',b'run_init_process("/bin/sh")'),
  (b'panic("Atlas16 isolated /init missing or inaccessible");',b'prepare_namespace();'),
  (b'panic("Atlas16 isolated /init execution failed (error %d)", ret);',b'return 0;'),
  (b'if (ret == 0)',b'if (ret != 0)'),
  (b'if (!ramdisk_execute_command ||',b'if (ramdisk_execute_command ||')):
  assert old in out;reject(lambda:validate(out.replace(old,new,1)))
 reject(lambda:patch(data+b'\n'));reject(lambda:patch(out))
 if a.patched_source:
  from build_atlas_isolated_initramfs_kernel import verify_boot_sources
  assert (a.patched_source/'init/main.c').read_bytes()==out
  assert verify_boot_sources(a.source) and verify_boot_sources(a.patched_source,True)
  reject(lambda:verify_boot_sources(a.source,True));reject(lambda:verify_boot_sources(a.patched_source))
  print('PASS distinct pinned source profiles (two cross-profile rejects)')
 if a.build:
  obj=a.build/'init/main.o';info=subprocess.check_output(['readelf','-Ws',str(obj)],text=True)
  assert re.search(r'\bUND\s+kernel_execve\s*$',info,re.M)
  assert re.search(r'\bUND\s+panic\s*$',info,re.M)
  assert not re.search(r'\bprepare_namespace\b|\btry_to_run_init_process\b',info)
  raw=obj.read_bytes()
  for msg in (b'Atlas16 isolated init command differs',b'Atlas16 isolated /init execution failed (error %d)',b'Atlas16 isolated /init missing or inaccessible'):
   assert msg in raw,msg
  assert b'/bin/sh\0' not in raw and b'/sbin/init\0' not in raw
  from patch_atlas_isolated_init_fallback import review_object
  assert review_object(obj)['kernel_execve_calls']==1
  with tempfile.TemporaryDirectory() as td:
   bad=Path(td)/'main.o'
   for old,new in ((b'Atlas16 isolated init command differs',b'X'*37),(b'kernel_execve\0',b'kernel_exeXve\0')):
    assert old in raw and len(old)==len(new);bad.write_bytes(raw.replace(old,new));reject(lambda:review_object(bad))
  print('PASS actual ARM main.o has exact panic messages, no alternate init/root calls; two altered objects rejected')
 print('PASS exact isolated init fallback patch, seven negative variants')
if __name__=='__main__':main()
