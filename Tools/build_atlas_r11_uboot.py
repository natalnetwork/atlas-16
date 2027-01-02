#!/usr/bin/env python3
"""Link the R11 read-only SPL/U-Boot CPU1 gate, regular files only."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
from build_atlas_isolated_uboot_candidate import environment
from prepare_atlas_r11_uboot import MANIFEST,KERNEL,DTB,variant
from prepare_atlas_r10_uboot_boot import EXACT,CONFIG_PIN
from atlas_r8_isolated_sd_image import verify_sfp
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def build(src,cross,host,out,verify_existing=False,etr=False):
 profile,kpin,ksize,_,_=variant(etr)
 src,cross,host,out=map(Path.resolve,(src,cross,host,out))
 require(out.is_dir() if verify_existing else not out.exists(),'wrong build mode')
 require(sha(src/'atlas-r10-boot-stage.json')==MANIFEST,'parent drift')
 m=json.loads((src/'atlas-r11-boot-stage.json').read_text())
 require(m['profile']==profile and m['parent_stage_sha256']==MANIFEST and
  m['kernel_sha256']==kpin and m['kernel_size']==ksize and m['dtb_sha256']==DTB and
  all(m[n] is False for n in ('physical_access_allowed','fpga_bridge_release_allowed','boot_qualified')),'stage mismatch')
 parent=json.loads((src/'atlas-r10-boot-stage.json').read_text())
 pins=EXACT|parent['outputs']|m['outputs']
 for path,h in pins.items():require(sha(src/path)==h,'staged source drift '+path)
 env=environment(cross,host);env['SOURCE_DATE_EPOCH']='1798675200'
 settings=['CROSS_COMPILE=arm-linux-gnueabihf-','CC=arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft']
 if not verify_existing:
  out.mkdir()
  subprocess.run(['make',f'O={out}',*settings,'Atlas16_isolation_defconfig'],cwd=src,env=env,check=True,timeout=120)
 require(sha(out/'.config')==CONFIG_PIN,'U-Boot config drift')
 if not verify_existing:
  subprocess.run(['make',f'O={out}',*settings,'KCFLAGS=-fcommon','HOSTCFLAGS=-O2 -fcommon','-j4','all'],cwd=src,env=env,check=True,timeout=600)
 elf=out/'u-boot';spl=out/'spl/u-boot-spl';sfp=out/'u-boot-with-spl.sfp'
 def cap(*args):return subprocess.check_output(args,env=env,text=True,timeout=30)
 for file in (elf,spl):
  header=cap('arm-linux-gnueabihf-readelf','-h',str(file))
  require('ELF32' in header and 'ARM' in header and 'soft-float ABI' in header,'wrong ELF ABI')
  br=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=socfpga_bridges_reset',str(file))
  require(re.search(r'\borr\.w\s+r\d+,\s*r\d+,\s*#7\b',br) and '<hang>' in br and 'fpgamgr_test_fpga_ready' not in br,'bridge reset drift')
 names={ln.split()[-1] for ln in cap('arm-linux-gnueabihf-nm',str(elf)).splitlines() if ln.split()}
 need=('atlas_r10_uboot_prepare_launch','atlas_r10_final_reset','atlas_r10_mmc_uboot_quiesce',
       'atlas_r10_mmc_quiesce','atlas_isolated_boot','atlas_launch','atlas_observe','do_bootz','socfpga_bridges_reset')
 require(set(need)<=names,'missing boot path')
 require(not any(re.match(r'^(do_(bridge|fpga|mem|go|env_import|env_export|saveenv|source|load[bs]|unzip)|cli_loop|autoboot_command|run_command_list)',n) for n in names),'alternate shell command')
 launch=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=atlas_launch',str(elf))
 require(all(x in launch for x in ('<atlas_r10_uboot_prepare_launch>','<atlas_observe>','<do_bootz>')),'launch ordering')
 require(launch.index('<atlas_r10_uboot_prepare_launch>')<launch.index('<atlas_observe>')<launch.index('<do_bootz>'),'unexpected launch order')
 for file,func in ((spl,'board_init_f'),(elf,'atlas_observe')):
  dis=cap('arm-linux-gnueabihf-objdump','-d','--disassemble='+func,str(file))
  # GCC Thumb emits a conditional compare after comparing both samples.
  require(len(re.findall(r'\bldr(?:\.w)?\s+\w+,\s*\[r3, #16\]',dis))>=2 and
      re.search(r'\bcmpeq(?:\.w)?\s+r\d+,\s*#2\b',dis) and
      re.search(r'\bbne(?:\.w|\.n)?\s+',dis),'missing CPU1 paired bit check')
  (out/('r11-'+func+'.disasm')).write_text(dis)
 (out/'r11-atlas-launch.disasm').write_text(launch)
 structure=verify_sfp(sfp.read_bytes(),(sfp.stat().st_size,sha(sfp)))
 rec={'profile':profile,'stage_sha256':sha(src/'atlas-r11-boot-stage.json'),
      'config_sha256':CONFIG_PIN,'kernel_sha256':kpin,'kernel_size':m['kernel_size'],
      'dtb_sha256':DTB,'dtb_size':m['dtb_size'],'sfp_size':sfp.stat().st_size,'sfp_sha256':sha(sfp),
      'spl_sha256':sha(spl),'uboot_sha256':sha(elf),'sfp_structure':structure,
      'physical_access_allowed':False,'fpga_bridge_release_allowed':False,'boot_qualified':False}
 (out/'atlas-r11-boot-build.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 print(json.dumps(rec,sort_keys=True,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','cross','hosttools','out'):p.add_argument(n,type=Path)
 p.add_argument('--verify-existing',action='store_true');p.add_argument('--etr',action='store_true');a=p.parse_args();build(*vars(a).values())
