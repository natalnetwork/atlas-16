#!/usr/bin/env python3
"""Build/verify the deliberately nonbootable ARM isolation-only SPL/U-Boot.

No FPGA, SD, USB, device or boot access. Outputs are local build evidence,
not a distributable boot image. Explicit cross/host toolroots; exact upstream
archive is required for a fresh build. Do not execute the ARM binaries.
"""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
from prepare_atlas_isolated_uboot import prepare,validate,DISABLE,PATCHED,ARCHIVE_SHA256,REVISION


def need(ok,msg):
 if not ok:raise ValueError(msg)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def environment(arm_root,host_root=None):
 a=arm_root.resolve(strict=True);paths=[a/'usr/bin'];libs=[a/'usr/lib/x86_64-linux-gnu'];e=dict(os.environ)
 if host_root:
  h=host_root.resolve(strict=True);paths.append(h/'usr/bin');libs.append(h/'usr/lib/x86_64-linux-gnu');e['BISON_PKGDATADIR']=str(h/'usr/share/bison');e['M4']=str(h/'usr/bin/m4')
 e['PATH']=':'.join(map(str,paths))+':'+e.get('PATH','');e['LD_LIBRARY_PATH']=':'.join(map(str,libs))+((':'+e['LD_LIBRARY_PATH']) if e.get('LD_LIBRARY_PATH') else '')
 return e


def capture(args,env):return subprocess.check_output(args,env=env,text=True,timeout=30)


def verify(source,build,arm_root):
 source=source.resolve(strict=True);build=build.resolve(strict=True);validate(source)
 manifest=json.loads((source/'atlas-isolation-source.json').read_text())
 need(manifest['upstream_revision']==REVISION and manifest['archive_sha256']==ARCHIVE_SHA256 and
      manifest['patched_sha256']=={p:sha(source/p) for p in PATCHED},'source manifest mismatch')
 cfg=(build/'.config').read_text();pre=(build/'u-boot.cfg').read_text()
 for n in DISABLE:
  need(f'# CONFIG_{n} is not set' in cfg and f'#define CONFIG_{n} ' not in pre,'resolved unsafe command '+n)
 need('#define CONFIG_ENV_IS_NOWHERE ' in pre and '#define CONFIG_ENV_IS_IN_MMC ' not in pre and
      '#define CONFIG_BOOTCOMMAND "echo Atlas16 isolation-only"' in pre,'resolved boot environment mismatch')
 e=environment(arm_root);prefix='arm-linux-gnueabihf-';results={}
 for rel in ('u-boot','spl/u-boot-spl'):
  p=build/rel;need(p.is_file() and p.stat().st_size>10000,'missing linked ELF '+rel)
  elf=capture([prefix+'readelf','-h',str(p)],e)
  need(re.search(r'Class:\s+ELF32',elf) and re.search(r'Machine:\s+ARM\b',elf) and 'Version5 EABI, soft-float ABI' in elf,'wrong ARM ABI '+rel)
  nm=capture([prefix+'nm',str(p)],e);names={line.split()[-1] for line in nm.splitlines() if line.split()}
  need('socfpga_bridges_reset' in names,'missing actual reset function '+rel)
  dis=capture([prefix+'objdump','-d','--disassemble=socfpga_bridges_reset',str(p)],e)
  need(re.search(r'\borr\.w\s+r\d+,\s*r\d+,\s*#7\b',dis) and '<hang>' in dis and 'fpgamgr_test_fpga_ready' not in dis,'unexpected compiled reset path')
  if rel=='u-boot':
   need('main_loop' in names,'missing actual main loop')
   need(not any(re.match(r'^(do_(bridge|fpga|mem|go|env_import|env_export|saveenv|source|load[bs]|unzip)|cli_loop|autoboot_command|run_command_list)',n) for n in names),'forbidden command/loop linked')
   dis=capture([prefix+'objdump','-d','--disassemble=main_loop',str(p)],e)
   calls=re.findall(r'\bblx?\s+[0-9a-f]+\s+<([^>]+)>',dis)
   need(calls==['puts','hang'],'main loop is not a terminal isolation-only path')
  else:
   need({'board_init_f','sdram_mmr_init_full'}<=names,'missing actual SPL SDRAM path')
   dis=capture([prefix+'objdump','-d','--disassemble=sdram_mmr_init_full',str(p)],e)
   need('0x1ff' in dis and 'fpgamgr_test_fpga_ready' not in dis,'compiled SDRAM handoff/potential release mismatch')
  results[rel]={'sha256':sha(p),'bytes':p.stat().st_size,'arm_eabi5_soft_float':True}
 sfp=build/'u-boot-with-spl.sfp';need(sfp.is_file(),'missing combined build output')
 results['u-boot-with-spl.sfp']={'sha256':sha(sfp),'bytes':sfp.stat().st_size,'do_not_flash':True}
 return {'status':'isolation_only_arm_linked_not_bootable','upstream_revision':REVISION,'declared_handoff_mask':511,
         'resolved_config_sha256':sha(build/'.config'),'outputs':results,'main_calls':['puts','hang'],
         'physical_access_allowed':False,'boot_allowed':False,'full_generated_qts_validated':False,'cold_boot_isolation_proven':False}


def build(archive,output,arm_root,host_root):
 output=output.absolute();need(not output.exists(),'output already exists');output.mkdir(parents=True)
 source=output/'source';dest=output/'build';prepare(archive,source)
 e=environment(arm_root,host_root);e['SOURCE_DATE_EPOCH']='1798675200'
 settings=['CROSS_COMPILE=arm-linux-gnueabihf-','CC=arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft']
 with (output/'configure.log').open('w') as log:
  subprocess.run(['make',f'O={dest}',*settings,'Atlas16_isolation_defconfig'],cwd=source,env=e,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
 with (output/'build.log').open('w') as log:
  subprocess.run(['make',f'O={dest}',*settings,'KCFLAGS=-fcommon','HOSTCFLAGS=-O2 -fcommon','-j4','all'],cwd=source,env=e,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
 result=verify(source,dest,arm_root);(output/'build-evidence.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');return result

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--arm-root',required=True,type=Path);p.add_argument('--host-root',type=Path)
 p.add_argument('--archive',type=Path);p.add_argument('--output',type=Path);p.add_argument('--source',type=Path);p.add_argument('--build',type=Path);a=p.parse_args()
 if a.archive and a.output and a.host_root and not(a.source or a.build):r=build(a.archive,a.output,a.arm_root,a.host_root)
 elif a.source and a.build and not(a.archive or a.output):r=verify(a.source,a.build,a.arm_root)
 else:p.error('choose exactly one fresh build or existing source/build verification')
 print(json.dumps(r,indent=2,sort_keys=True))
