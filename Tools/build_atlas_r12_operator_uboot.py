#!/usr/bin/env python3
"""Link R12 operator fixture, not a hardware image."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
from build_atlas_isolated_uboot_candidate import environment
from atlas_r8_isolated_sd_image import verify_sfp
from prepare_atlas_r10_uboot_boot import EXACT,CONFIG_PIN
from prepare_atlas_r12_operator_uboot import BASE,DTB
from atlas_r12_fixture_pins import KERNEL,KERNEL_SIZE
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def build(src,cross,host,out):
 src,cross,host,out=map(Path.resolve,(src,cross,host,out))
 require(not out.exists(),'fresh output required')
 mf=src/'atlas-r12-fixture-boot-stage.json'
 require(sha(mf)=='8d2e6bfeaf10f545080361560ebe22cd163c70982d8081d2fd655d6458b4acc0','exact fixture source manifest')
 m=json.loads(mf.read_text());require(m['profile']=='R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT' and m['parent_sha256']==BASE and
  m['kernel_sha256']==KERNEL and m['kernel_size']==KERNEL_SIZE and m['dtb_sha256']==DTB and not m['physical_access_allowed'] and not m['operator_setup_qualified'],'fixture profile')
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
 structure=verify_sfp(sfp.read_bytes(),(sfp.stat().st_size,sha(sfp)))
 r={'profile':'R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT','stage_sha256':sha(mf),'kernel_sha256':KERNEL,'dtb_sha256':DTB,
    'sfp_sha256':sha(sfp),'sfp_size':sfp.stat().st_size,'sfp_structure':structure,'operator_setup_qualified':False,'physical_access_allowed':False}
 (out/'atlas-r12-fixture-boot-build.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','cross','host','out'):p.add_argument(n,type=Path)
 a=p.parse_args();build(*vars(a).values())
