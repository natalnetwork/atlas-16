"""Generate a separate Linux init/main.c with no root/init fallback."""
import argparse,hashlib,re,subprocess
from pathlib import Path
PIN='1fc925f8232a49e5c1fcbd8d5e1bbb44317985d5db61f8547aead706a30ed5f0'
PATCHED_PIN='7ab5fc6a6f86d47314234fcfeb7b03c6a781e3df79f1e7b6ee5b764f06c16a11'
def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def patch(data):
 require(sha(data)==PIN,'wrong pinned upstream init/main.c')
 s=data.decode()
 a=s.index('static int try_to_run_init_process(');b=s.index('static noinline void __init kernel_init_freeable(void);',a)
 s=s[:a]+s[b:]
 a=s.index('\tif (ramdisk_execute_command) {',s.index('static int __ref kernel_init(void *unused)'))
 b=s.index('\n}\n',a)
 s=s[:a]+'''	/* Atlas16 isolated diagnostic: no alternative init or shell. */
	if (!ramdisk_execute_command ||
	    strcmp(ramdisk_execute_command, "/init") != 0 ||
	    execute_command)
		panic("Atlas16 isolated init command differs");
	ret = run_init_process("/init");
	if (ret == 0)
		return 0;
	panic("Atlas16 isolated /init execution failed (error %d)", ret);'''+s[b:]
 a=s.index('\t/*\n\t * check if there is an early userspace init.')
 b=s.index('\n\n',s.index('\t\tprepare_namespace();',a))
 s=s[:a]+'''	/* Do not mount another root device if the embedded init is absent. */
	if (!ramdisk_execute_command ||
	    strcmp(ramdisk_execute_command, "/init") != 0 ||
	    execute_command ||
	    init_eaccess("/init") != 0)
		panic("Atlas16 isolated /init missing or inaccessible");'''+s[b:]
 out=s.encode();return out
def validate(data):
 require(sha(data)==PATCHED_PIN,'not exact isolated fallback patch')
 s=data.decode()
 require('prepare_namespace();' not in s and 'try_to_run_init_process(' not in s,'alternate root or init')
 require(s.count('run_init_process("/init")')==1 and
   s.count('strcmp(ramdisk_execute_command, "/init") != 0')==2 and
   'panic("Atlas16 isolated /init execution failed (error %d)", ret);' in s and
   'panic("Atlas16 isolated /init missing or inaccessible");' in s,'missing exact guards')
def review_object(obj):
 raw=obj.read_bytes()
 require(raw[:7]==b'\x7fELF\x01\x01\x01' and raw[18:20]==b'\x28\x00','not ARM ELF32')
 symbols=subprocess.check_output(['readelf','-Ws',str(obj)],text=True)
 reloc=subprocess.check_output(['readelf','-r',str(obj)],text=True)
 rodata=subprocess.check_output(['readelf','-p','.rodata.str1.4',str(obj)])
 require(not re.search(r'\bprepare_namespace\b|\btry_to_run_init_process\b',symbols+reloc),'alternate root/init call')
 for name in ('kernel_execve','init_eaccess'):
  require(len(re.findall(r'R_ARM_CALL\s+\w+\s+'+name+r'\s*$',reloc,re.M))==1,'wrong exact call count: '+name)
 for msg in (b'Atlas16 isolated init command differs',b'Atlas16 isolated /init execution failed (error %d)',b'Atlas16 isolated /init missing or inaccessible'):
  require(msg in rodata,'missing compiled panic diagnostic')
 require(b'/sbin/init\0' not in raw and b'/bin/sh\0' not in raw,'alternative init string')
 return {'main_object_sha256':sha(raw),'kernel_execve_calls':1,'init_eaccess_calls':1,'alternate_root_calls':0}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 require(not a.output.exists() and not a.output.is_symlink(),'output exists')
 result=patch(a.source.read_bytes());validate(result);a.output.write_bytes(result);print(sha(result))
