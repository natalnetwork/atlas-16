"""Compile a separately staged, pinned Atlas16 Linux 5.15.1 candidate.

Requires prepared host build tools and ARM Linux cross compiler on the
user's chosen build host. Only creates regular files in a new build
directory. Never installs, boots or flashes a kernel.
"""
import argparse,json,os,re,subprocess
from pathlib import Path
from prepare_atlas_protected_kernel import (ARCHIVE_SHA,COMMIT,DRIVER_FILES,
    REQUIRED,FORBIDDEN,sha,regular,require,verify_config)

def run(cmd,**kwargs):
    return subprocess.run(list(map(str,cmd)),check=True,**kwargs)
def validate_stage(src):
    m=json.loads(regular(src/'atlas16-source-manifest.json').read_text())
    require(m.get('commit')==COMMIT and m.get('archive_sha256')==ARCHIVE_SHA and
            m.get('physical_access_allowed') is False and m.get('boot_qualified') is False,'unexpected source stage')
    gp=m.get('gp_observer')
    extra=set()
    if gp:
        from stage_atlas_r9_gp_kernel import GP_FILES
        extra=set(GP_FILES)
    require(set(m['files'])==set(DRIVER_FILES)|extra,'unexpected driver inventory')
    d=src/'drivers/fpga/atlas16'
    for name,digest in m['files'].items():require(sha(d/name)==digest,'staged driver changed: '+name)
    require(sha(src/'drivers/fpga/Kconfig')==m['integrated_kconfig_sha256'],'integrated Kconfig changed')
    require(sha(src/'drivers/fpga/Makefile')==m['integrated_makefile_sha256'],'integrated Makefile changed')
    require(sha(src/'atlas16-protected.config')==m['profile_fragment_sha256'],'profile fragment changed')
    patch=m.get('bridge_patch')
    if patch:
        from patch_atlas_target_bridge_readback import PINS
        require(patch.get('source_pins')==PINS and patch.get('physical_access_allowed') is False,'unexpected bridge source patch')
        require(set(patch['patched_files'])==set(PINS)-{'drivers/reset/reset-socfpga.c','drivers/reset/reset-simple.c'},'unexpected patched locations')
        for name,digest in patch['patched_files'].items():require(sha(src/name)==digest,'patched target source changed: '+name)
        for name in set(PINS)-set(patch['patched_files']):require(sha(src/name)==PINS[name],'unmodified target reset source changed: '+name)
        require(sha(src/'include/linux/fpga/atlas16-bridge-witness.h')==patch['header_sha256'],'bridge witness header changed')
    raw=m.get('raw_bridge_reset')
    if raw:
        from patch_atlas_raw_bridge_reset import PINS as RAW_PINS,CORE,HEADER,HPS
        require(m.get('isolation_observer') is True and raw.get('source_pins')==RAW_PINS and raw.get('physical_access_allowed') is False,'unexpected raw bridge profile')
        require(set(raw['patched_files'])=={CORE,HEADER,HPS},'unexpected raw witness locations')
        for name,h in raw['patched_files'].items():require(sha(src/name)==h,'raw witness source changed: '+name)
        for name in set(RAW_PINS)-set(raw['patched_files']):require(sha(src/name)==RAW_PINS[name],'raw witness dependency changed: '+name)
    manager=m.get('manager_readback')
    if manager:
        from patch_atlas_manager_readback import SOURCE,HEADER,PIN
        require(raw and manager['source_pin']==PIN and manager['physical_access_allowed'] is False,'unexpected manager witness stage')
        require(sha(src/SOURCE)==manager['patched_sha256'] and sha(src/HEADER)==manager['header_sha256'],'manager witness source drift')
    strict_wait=m.get('first_config_state_wait')
    if strict_wait:
        from patch_atlas_first_config_state_wait import SOURCE,PIN
        require(manager and strict_wait['source_pin']==PIN and strict_wait['physical_access_allowed'] is False and sha(src/SOURCE)==strict_wait['patched_sha256'],'unexpected first-config phase wait source')
    poll=m.get('config_done_poll')
    if poll:
        from patch_atlas_r8_config_done_poll import SOURCE,PIN
        require(strict_wait and poll['source_pin']==PIN and poll['physical_access_allowed'] is False and sha(src/SOURCE)==poll['patched_sha256'],'unexpected config-done polling source')
    if gp:
        from stage_atlas_r9_gp_kernel import verify_gp_stage
        verify_gp_stage(src,m)
    return m
def build(src,out,cross,cc,hostcc,jobs,full):
    manifest=validate_stage(src)
    require(not out.exists() and not out.is_symlink(),'refusing to overwrite build directory')
    require(out.parent.is_dir(),'build parent missing')
    out.mkdir()
    # GCC cross distributions may default to hard float even in the
    # compiler option probe before ARM Kbuild appends -msoft-float.
    # The kernel uses soft-float ABI, not userspace FP state.
    env=dict(os.environ,KBUILD_BUILD_USER='atlas16',KBUILD_BUILD_HOST='atlas16-build')
    mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+cross,
        'CC='+cc+' -mfloat-abi=soft','HOSTCC='+hostcc,'LOCALVERSION=']
    run(mk+['MiSTer_defconfig'],env=env)
    sc=[str(src/'scripts/config'),'--file',str(out/'.config')]
    for k in REQUIRED:run(sc+['--enable',k],env=env)
    if manifest.get('bridge_patch'):run(sc+['--enable','ATLAS16_SOCFPGA_BRIDGE_READBACK'],env=env)
    if manifest.get('isolation_observer'):run(sc+['--enable','ATLAS16_ISOLATION_BOOT_OBSERVER'],env=env)
    for k in FORBIDDEN:run(sc+['--disable',k],env=env)
    run(sc+['--set-str','LOCALVERSION','-Atlas16-protected'],env=env)
    run(mk+['olddefconfig'],env=env)
    result=verify_config(regular(out/'.config').read_text(),bool(manifest.get('bridge_patch')),bool(manifest.get('isolation_observer')))
    run(mk+[f'-j{jobs}','prepare','scripts'],env=env)
    release=run(mk+['-s','kernelrelease'],stdout=subprocess.PIPE,text=True,env=env).stdout.strip()
    require(release=='5.15.1-Atlas16-protected','unexpected kernel release: '+release)
    run(mk+[f'-j{jobs}','drivers/fpga/'],env=env)
    d=out/'drivers/fpga/atlas16'
    obj=d/'atlas_hps_lifetime_kernel.o'
    objdata=run(['readelf','-h',str(obj)],stdout=subprocess.PIPE,text=True).stdout
    require('ELF32' in objdata and re.search(r'Machine:\s+ARM\b',objdata),'not an ARM target driver object')
    continuity=run(['readelf','-Ws',str(d/'atlas_hps_continuity_policy.o')],stdout=subprocess.PIPE,text=True).stdout
    for name in ('atlas_continuity_bind','atlas_continuity_probe','atlas_continuity_arm_for_manager'):
        require(re.search(r'\b'+name+r'\b',continuity) is not None,'missing private v4 policy symbol: '+name)
    symbols=run(['readelf','-Ws',str(d/'atlas_hps_socfpga_image.o')],stdout=subprocess.PIPE,text=True).stdout
    for name in ('fpga_mgr_load','fpga_mgr_lock','fpga_mgr_unlock','of_fpga_mgr_get'):
        require(re.search(r'\b'+name+r'\b',symbols) is not None,'missing actual manager API: '+name)
    if manifest.get('bridge_patch'):
        bridge_symbols=run(['readelf','-Ws',str(d/'atlas_hps_bridge_owner.o')],stdout=subprocess.PIPE,text=True).stdout
        for name in ('of_fpga_bridge_get','fpga_bridge_put','atlas_target_hps_bridge_readback','atlas_target_f2s_bridge_readback'):
            require(re.search(r'\b'+name+r'\b',bridge_symbols) is not None,'missing actual target bridge API: '+name)
        for objname,symbol in (('altera-hps2fpga.o','atlas_target_hps_bridge_readback'),('altera-fpga2sdram.o','atlas_target_f2s_bridge_readback')):
            target_symbols=run(['readelf','-Ws',str(out/'drivers/fpga'/objname)],stdout=subprocess.PIPE,text=True).stdout
            require(re.search(r'\b'+symbol+r'\b',target_symbols) is not None,'missing patched target bridge symbol: '+symbol)
    result.update({'status':'target_objects_compiled_only' ,'commit':manifest['commit'],
        'kernel_release':release,'config_sha256':sha(out/'.config'),
        'driver_object_sha256':sha(obj),'physical_access_allowed':False,'boot_qualified':False})
    p=out/'atlas16-build-review.json';p.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2),flush=True)
    if full:finish_image(mk,env,jobs,out,result)

def finish_image(mk,env,jobs,out,result):
    run(mk+[f'-j{jobs}','zImage'],env=env)
    image=regular(out/'arch/arm/boot/zImage')
    require(image.read_bytes()[0x24:0x28]==bytes.fromhex('18286f01'),'not ARM zImage magic')
    elf=regular(out/'vmlinux')
    elfinfo=run(['readelf','-h',str(elf)],stdout=subprocess.PIPE,text=True).stdout
    require('ELF32' in elfinfo and re.search(r'Machine:\s+ARM\b',elfinfo),'not linked ARM kernel')
    syms=run(['readelf','-Ws',str(elf)],stdout=subprocess.PIPE,text=True).stdout
    mandatory=['atlas_kio_kernel_program','atlas_kio_chrdev_register','atlas_kio_core_init_profile','atlas_kio_platform_resources_validate_profile','atlas_continuity_arm_for_manager']
    if 'ATLAS16_SOCFPGA_BRIDGE_READBACK' in result['required_builtins']:
        mandatory+=['atlas_target_hps_bridge_readback','atlas_target_f2s_bridge_readback','atlas_bridge_owner_snapshot']
    if 'ATLAS16_ISOLATION_BOOT_OBSERVER' in result['required_builtins']:mandatory+=['atlas_isolation_boot_observer']
    if result.get('raw_bridge_reset'):mandatory+=['atlas_socfpga_bridge_reset_readback']
    if result.get('manager_readback'):mandatory+=['atlas_target_socfpga_manager_readback','atlas_manager_classify']
    if result.get('first_config'):mandatory+=['atlas_manager_first_config_cold','atlas_manager_first_config_operating','atlas_socfpga_program','first_config_safe']
    if result.get('gp_observer'):mandatory+=['atlas_gp_observe','atlas_gp_kernel_observe','atlas_target_gp_read_gpo','atlas_target_gp_read_gpi','atlas_target_gp_write_gpo']
    for name in mandatory:require(re.search(r'\b'+name+r'\b',syms) is not None,'missing linked Atlas function: '+name)
    result.update(status='target_zimage_built_only',zimage_sha256=sha(image),zimage_size=image.stat().st_size,
                  vmlinux_sha256=sha(elf),linked_symbols=mandatory)
    (out/'atlas16-build-review.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2),flush=True)

def resume_zimage(src,out,cross,cc,hostcc,jobs):
    m=validate_stage(src);p=regular(out/'atlas16-build-review.json')
    result=json.loads(p.read_text())
    require(result.get('commit')==m['commit'] and result.get('status')=='target_objects_compiled_only' and
            result.get('boot_qualified') is False and result.get('physical_access_allowed') is False,'not a verified incomplete target build')
    require(sha(out/'.config')==result['config_sha256'],'resolved target config changed')
    require(sha(out/'drivers/fpga/atlas16/atlas_hps_lifetime_kernel.o')==result['driver_object_sha256'],'verified driver object changed')
    check=verify_config(regular(out/'.config').read_text(),bool(m.get('bridge_patch')),bool(m.get('isolation_observer')))
    require(check['required_builtins']==result['required_builtins'],'changed target build policy')
    env=dict(os.environ,KBUILD_BUILD_USER='atlas16',KBUILD_BUILD_HOST='atlas16-build')
    mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+cross,
        'CC='+cc+' -mfloat-abi=soft','HOSTCC='+hostcc,'LOCALVERSION=']
    release=run(mk+['-s','kernelrelease'],stdout=subprocess.PIPE,text=True,env=env).stdout.strip()
    require(release==result['kernel_release'],'kernel release changed')
    finish_image(mk,env,jobs,out,result)

def main():
    q=argparse.ArgumentParser(description=__doc__)
    q.add_argument('source',type=Path);q.add_argument('new_output',type=Path)
    q.add_argument('--cross-prefix',required=True);q.add_argument('--cc',required=True)
    q.add_argument('--hostcc',default='gcc');q.add_argument('--jobs',type=int,default=4)
    q.add_argument('--full',action='store_true');q.add_argument('--resume-zimage',action='store_true')
    a=q.parse_args();require(1<=a.jobs<=32,'invalid build job count')
    if a.resume_zimage:resume_zimage(a.source.absolute(),a.new_output.absolute(),a.cross_prefix,a.cc,a.hostcc,a.jobs)
    else:build(a.source.absolute(),a.new_output.absolute(),a.cross_prefix,a.cc,a.hostcc,a.jobs,a.full)
if __name__=='__main__':main()
