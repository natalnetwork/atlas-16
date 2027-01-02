#!/usr/bin/env python3
"""Stage a read-only R11 CPU1 reset witness on exact R10 source."""
import argparse,hashlib,json,os,shutil,tempfile
from pathlib import Path
from prepare_atlas_r11_kernel_config import MANIFEST
from stage_atlas_r10_kernel import OBS
BASE='9366c4a829169e8bd773cb220f37ac8d71dfa675080865246a5cc5f152ed5479'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def replace(s,old,new):
 require(s.count(old)==1,'ambiguous source patch');return s.replace(old,new,1)
def plan(src):
 raw=(src/'atlas16-r10-preflight-manifest.json').read_bytes()
 require(sha(raw)==MANIFEST,'R10 source manifest drift')
 for path,h in json.loads(raw)['outputs'].items():require(sha((src/path).read_bytes())==h,'source drift '+path)
 old=(src/OBS).read_bytes();require(sha(old)==BASE,'wrong R10 observer')
 s=old.decode()
 s=replace(s,'#include <linux/completion.h>','#include <linux/completion.h>\n#include <linux/cpumask.h>')
 s=replace(s,'static int r10_reset_check(const char *phase)','static int r11_reset_check(const char *phase)')
 s=replace(s,'!strcmp(marker,"r10-lw-control-only-v1");','!strcmp(marker,"r11-lw-control-only-v1");')
 s=replace(s,'IS_ENABLED(CONFIG_OF_OVERLAY) || IS_ENABLED(CONFIG_DEBUG_FS))return -EPERM;',
 '''IS_ENABLED(CONFIG_OF_OVERLAY) || IS_ENABLED(CONFIG_DEBUG_FS) ||
	   IS_ENABLED(CONFIG_SMP) || IS_ENABLED(CONFIG_PERF_EVENTS) ||
	   IS_ENABLED(CONFIG_HW_PERF_EVENTS) || IS_ENABLED(CONFIG_ARM_PMU) ||
	   IS_ENABLED(CONFIG_HAVE_HW_BREAKPOINT) || IS_ENABLED(CONFIG_FTRACE) ||
	   IS_ENABLED(CONFIG_UPROBES) || num_online_cpus()!=1)return -EPERM;
	n=of_find_node_by_path("/cpus/cpu@1");
	if(!n)return -ENODEV;
	ok=!of_device_is_available(n);of_node_put(n);if(!ok)return -EPERM;
	n=of_find_node_by_path("/pmu@ff111000");
	if(!n)return -ENODEV;
	ok=!of_device_is_available(n);of_node_put(n);if(!ok)return -EPERM;''')
 s=replace(s,'Atlas16 R10 read-only reset','Atlas16 R11 read-only reset')
 s=replace(s,'''/* This reports only raw HPS peripheral-reset evidence; bridge and
	 * FPGA DDR scope is independently checked by the existing observer.
	 * MPU/debug bits are logged, not inferred as no-alternate-master. */''',
 '''/* CPU1 must still be in its documented power-on reset state;
	 * never reassert an unexpectedly released CPU. These observations
	 * alone do not establish cold-empty LW or ETR/DAP exclusion. */''')
 s=replace(s,'if((a[2]&0x1040001f)', 'if(a[1]!=2u || (a[2]&0x1040001f)')
 for phase in ('before-config','after-config'):
  s=replace(s,'r10_reset_check("'+phase+'")','r11_reset_check("'+phase+'")')
 result=s.encode()
 return result,{'profile':'R11-CPU1-RESET-PREFLIGHT','r10_manifest':MANIFEST,'parent_observer':BASE,
                'observer_sha256':sha(result),'lw_effect_caller_present':False,
                'physical_access_allowed':False,'alternate_master_proven':False}
def stage(src,clone):
 src,clone=src.resolve(),clone.resolve()
 require(not clone.exists() and not clone.is_symlink(),'new source clone required')
 data,rec=plan(src)
 # Sources remain immutable; output objects go to a separate O= directory.
 # Replace the sole patched file atomically, never truncate shared inodes.
 shutil.copytree(src,clone,copy_function=os.link,symlinks=True)
 dest=clone/OBS
 fd,tmp=tempfile.mkstemp(dir=dest.parent)
 with os.fdopen(fd,'wb') as f:f.write(data)
 os.chmod(tmp,dest.stat().st_mode & 0o777);os.replace(tmp,dest)
 require(sha((src/OBS).read_bytes())==BASE and not os.path.samefile(src/OBS,dest),'parent source changed')
 (clone/'atlas16-r11-reset-observer-manifest.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 return rec
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('source',type=Path);p.add_argument('clone',type=Path)
 a=p.parse_args();print(json.dumps(stage(a.source,a.clone),sort_keys=True,indent=2))
