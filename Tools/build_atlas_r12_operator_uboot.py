#!/usr/bin/env python3
"""Link R12 operator fixture, not a hardware image."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
from build_atlas_isolated_uboot_candidate import environment
from atlas_r8_isolated_sd_image import verify_sfp
from prepare_atlas_r10_uboot_boot import EXACT,CONFIG_PIN
from prepare_atlas_r12_operator_uboot import BASE,DTB,plan
from build_atlas_r12_aperture_preflight import SUPERVISED_PROFILE
from atlas_r12_fixture_pins import KERNEL,KERNEL_SIZE
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def build(src,cross,host,out,supervised_kernel_build=None,supervised_kernel_source=None,fixture_kernel_source=None,parent_uboot_source=None,dtb=None):
 src,cross,host,out=map(Path.resolve,(src,cross,host,out))
 require(not out.exists(),'fresh output required')
 mf=src/'atlas-r12-fixture-boot-stage.json'
 supplied=(supervised_kernel_build,supervised_kernel_source,fixture_kernel_source,parent_uboot_source,dtb)
 supervised=any(v is not None for v in supplied)
 require(not supervised or all(v is not None for v in supplied),'incomplete supervised source evidence')
 m=json.loads(mf.read_text())
 profile='R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT';kernel=KERNEL;ksize=KERNEL_SIZE
 if supervised:
  _,expected=plan(parent_uboot_source,supervised_kernel_build,dtb,supervised_kernel_source,fixture_kernel_source)
  require(m==expected,'candidate U-Boot source stage mismatch')
  profile=SUPERVISED_PROFILE;kernel=m['kernel_sha256'];ksize=m['kernel_size']
 else:require(sha(mf)=='8d2e6bfeaf10f545080361560ebe22cd163c70982d8081d2fd655d6458b4acc0','exact fixture source manifest')
 require(m['profile']==profile and m['parent_sha256']==BASE and m['kernel_sha256']==kernel and
   m['kernel_size']==ksize and m['dtb_sha256']==DTB and m['physical_access_allowed'] is False and
   m['operator_setup_qualified'] is False,'fixture/candidate profile')
 require(sha(src/'atlas-r11-boot-stage.json')==BASE,'R11 boot stage mismatch')
 prior=json.loads((src/'atlas-r11-boot-stage.json').read_text())
 older=json.loads((src/'atlas-r10-boot-stage.json').read_text())
 for n,h in (EXACT|older['outputs']|prior['outputs']|m['outputs']).items():require(sha(src/n)==h,'source drift '+n)
 env=environment(cross,host);env['SOURCE_DATE_EPOCH']='1798675200'
 settings=['CROSS_COMPILE=arm-linux-gnueabihf-','CC=arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft']
 out.mkdir()
 subprocess.run(['make',f'O={out}',*settings,'Atlas16_isolation_defconfig'],cwd=src,env=env,check=True,timeout=120)
 require(sha(out/'.config')==CONFIG_PIN,'config drift')
 subprocess.run(['make',f'O={out}',*settings,'KCFLAGS=-fcommon','HOSTCFLAGS=-O2 -fcommon','-j4','all'],cwd=src,env=env,check=True,timeout=600)
 elf=out/'u-boot';spl=out/'spl/u-boot-spl';sfp=out/'u-boot-with-spl.sfp'
 def cap(*args):return subprocess.check_output(args,env=env,text=True,timeout=30)
 for f in (elf,spl):
  h=cap('arm-linux-gnueabihf-readelf','-h',str(f));require('ELF32' in h and 'ARM' in h and 'soft-float ABI' in h,'wrong ELF ABI')
  br=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=socfpga_bridges_reset',str(f))
  require(re.search(r'\borr\.w\s+r\d+,\s*r\d+,\s*#7\b',br) and '<hang>' in br and 'fpgamgr_test_fpga_ready' not in br,'bridge reset drift')
 names={ln.split()[-1] for ln in cap('arm-linux-gnueabihf-nm',str(elf)).splitlines() if ln.split()}
 require({'atlas_r12_operator_gate','atlas_r12_boot_receipt_make','atlas_r12_token_byte','atlas_r10_uboot_prepare_launch','atlas_isolated_boot','atlas_launch','do_bootz'}<=names,'missing linked gate path')
 require(not any(re.match(r'^(do_(bridge|fpga|mem|go|env_import|env_export|saveenv|source|load[bs]|unzip)|cli_loop|autoboot_command|run_command_list)',n) for n in names),'alternate shell command')
 dis=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=atlas_launch',str(elf))
 seq=('<atlas_r10_uboot_prepare_launch>','<atlas_observe>','<atlas_r12_operator_gate>','<do_bootz>')
 require(all(x in dis for x in seq) and sorted(dis.index(x) for x in seq)==[dis.index(x) for x in seq],'launch order')
 gate=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=atlas_r12_operator_gate',str(elf))
 require(all(x in gate for x in ('<atlas_r12_token_byte>','<atlas_r12_boot_receipt_make>','<getc>')),'missing bounded token path')
 require(not any(x in gate for x in ('<fpga_load>','<socfpga_bridges_reset>','<fs_write>','<run_command>')),'operator gate contains alternate effect')
 (out/'r12-fixture-launch.disasm').write_text(dis);(out/'r12-fixture-operator.disasm').write_text(gate)
 if supervised:
  mh=re.fullmatch(rb'#define ATLAS_R12_TEST_TOKEN "([A-F0-9]{16})"\n',(src/'common/atlas_r12_test_token.h').read_bytes())
  require(mh is not None,'invalid candidate U-Boot challenge')
  token=mh[1]+b'\0'
  require(token!=b'278A4E6C98B1DF30\0' and elf.read_bytes().count(token)==1 and
   sfp.read_bytes().count(token)==1 and b'278A4E6C98B1DF30\0' not in sfp.read_bytes(),'U-Boot challenge payload mismatch')
 structure=verify_sfp(sfp.read_bytes(),(sfp.stat().st_size,sha(sfp)))
 r={'profile':profile,'stage_sha256':sha(mf),'kernel_sha256':kernel,'dtb_sha256':DTB,
    'sfp_sha256':sha(sfp),'sfp_size':sfp.stat().st_size,'sfp_structure':structure,'operator_setup_qualified':False,'physical_access_allowed':False}
 if supervised:r.update(challenge_header_sha256=m['challenge_header_sha256'],candidate_kernel_source_manifest_sha256=m['candidate_kernel_source_manifest_sha256'],kernel_build_record_sha256=sha(supervised_kernel_build/'atlas16-r12-aperture-build.json'))
 (out/'atlas-r12-fixture-boot-build.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','cross','host','out'):p.add_argument(n,type=Path)
 for n in ('supervised-kernel-build','supervised-kernel-source','fixture-kernel-source','parent-uboot-source','dtb'):p.add_argument('--'+n,type=Path)
 a=p.parse_args();build(*vars(a).values())
