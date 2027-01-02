#!/usr/bin/env python3
"""Build actual restricted R10 SPL/U-Boot files, no media or board actions."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
from build_atlas_isolated_uboot_candidate import environment
from prepare_atlas_r10_uboot_boot import EXACT,CONFIG_PIN
from atlas_r8_isolated_sd_image import verify_sfp
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('source','cross','hosttools','new_build'):p.add_argument(k,type=Path)
    a=p.parse_args();src,cross,host,out=(getattr(a,k).resolve() for k in ('source','cross','hosttools','new_build'))
    require(not out.exists(),'fresh build directory required')
    m=json.loads((src/'atlas-r10-boot-stage.json').read_text())
    require(m['profile']=='R10-ISOLATED-RESET-PREFLIGHT' and m['base_pins']==EXACT and m['physical_access_allowed'] is False and m['fpga_bridge_release_allowed'] is False,'wrong source stage')
    for path,h in m['outputs'].items():require(sha(src/path)==h,'staged source changed '+path)
    for path,h in EXACT.items():
        if path not in m['outputs']:require(sha(src/path)==h,'base source changed '+path)
    env=environment(cross,host);env['SOURCE_DATE_EPOCH']='1798675200'
    settings=['CROSS_COMPILE=arm-linux-gnueabihf-','CC=arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft']
    out.mkdir()
    subprocess.run(['make',f'O={out}',*settings,'Atlas16_isolation_defconfig'],cwd=src,env=env,check=True,timeout=120)
    require(sha(out/'.config')==CONFIG_PIN,'resolved U-Boot config drift')
    subprocess.run(['make',f'O={out}',*settings,'KCFLAGS=-fcommon','HOSTCFLAGS=-O2 -fcommon','-j4','all'],cwd=src,env=env,check=True,timeout=600)
    elf=out/'u-boot';spl=out/'spl/u-boot-spl';sfp=out/'u-boot-with-spl.sfp'
    def cap(*args):return subprocess.check_output(args,env=env,text=True,timeout=30)
    for f in (elf,spl):
        header=cap('arm-linux-gnueabihf-readelf','-h',str(f))
        require('ELF32' in header and 'ARM' in header and 'soft-float ABI' in header,'wrong ELF ABI')
    names={line.split()[-1] for line in cap('arm-linux-gnueabihf-nm',str(elf)).splitlines() if line.split()}
    needed=('atlas_r10_uboot_prepare_launch','atlas_r10_final_reset','atlas_r10_mmc_uboot_quiesce','atlas_r10_mmc_quiesce','atlas_isolated_boot','atlas_launch','do_bootz','socfpga_bridges_reset')
    require(set(needed)<=names,'missing linked boot path')
    require(not any(re.match(r'^(do_(bridge|fpga|mem|go|env_import|env_export|saveenv|source|load[bs]|unzip)|cli_loop|autoboot_command|run_command_list)',n) for n in names),'forbidden alternate command linked')
    launch=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=atlas_launch',str(elf))
    require(all(x in launch for x in ('<atlas_r10_uboot_prepare_launch>','<atlas_observe>','<do_bootz>')),'final launch ordering missing')
    require(launch.index('<atlas_r10_uboot_prepare_launch>')<launch.index('<atlas_observe>')<launch.index('<do_bootz>'),'unexpected launch order')
    (out/'atlas-r10-launch.disasm').write_text(launch)
    for file in (elf,spl):
        bridge=cap('arm-linux-gnueabihf-objdump','-d','--disassemble=socfpga_bridges_reset',str(file))
        require(re.search(r'\borr\.w\s+r\d+,\s*r\d+,\s*#7\b',bridge) and '<hang>' in bridge and 'fpgamgr_test_fpga_ready' not in bridge,'unexpected compiled bridge reset')
    structure=verify_sfp(sfp.read_bytes(),(sfp.stat().st_size,sha(sfp)))
    rec={'profile':'R10-ISOLATED-RESET-PREFLIGHT','source_stage_sha256':sha(src/'atlas-r10-boot-stage.json'),
         'config_sha256':CONFIG_PIN,'kernel_sha256':m['kernel_sha256'],'kernel_size':m['kernel_size'],
         'dtb_sha256':m['dtb_sha256'],'dtb_size':m['dtb_size'],
         'sfp_sha256':sha(sfp),'sfp_size':sfp.stat().st_size,'spl_sha256':sha(spl),'uboot_sha256':sha(elf),
         'linked_symbols':list(needed),'sfp_structure':structure,'physical_access_allowed':False,
         'fpga_bridge_release_allowed':False,'boot_qualified':False}
    (out/'atlas-r10-boot-build.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
    print(json.dumps(rec,indent=2,sort_keys=True))
if __name__=='__main__':main()
