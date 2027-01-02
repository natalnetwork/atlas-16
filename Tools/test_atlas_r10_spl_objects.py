#!/usr/bin/env python3
"""Compile exact R10 staged SPL and U-Boot reset objects without linking."""
import argparse,hashlib,json,os,shlex,subprocess
from pathlib import Path
from prepare_atlas_r10_spl_isolation import SOURCE_PINS,CONFIG_PIN
CMD_PINS={
 'spl/arch/arm/mach-socfpga/.spl.o.cmd':'b26e5e5bfdfcd7dbac2c88faea7b9a2c568d99de22cc54ff29c2d5f8cd794d55',
 'spl/arch/arm/mach-socfpga/.reset_manager.o.cmd':'5fdbd6e17fa68c5f7dd052d8c46785bb5a25832d85017327bd3d25006f3a3722',
 'arch/arm/mach-socfpga/.reset_manager.o.cmd':'ea5942ee070421c26021c6d70f84565f3f99d9aff32d47e883e17ccbd58df8b4'}
STAGE_PINS={'spl.c':'32e373e889016a6a191b01da25895a56ea7187af2690f2cbb5399f5f68fed60d',
 'reset_manager.c':'cc831410414f7e153d50f889ed673d059cfee0c81ebe5b52861a002060542579'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','build','staged','cross','output'):p.add_argument(n,type=Path)
    a=p.parse_args();source,build,staged,cross,out=(getattr(a,n).resolve() for n in ('source','build','staged','cross','output'))
    assert not out.exists()
    assert sha(build/'.config')==CONFIG_PIN
    for path,pin in SOURCE_PINS.items():assert sha(source/path)==pin,path
    for path,pin in STAGE_PINS.items():assert sha(staged/path)==pin,path
    compiler=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
    assert sha(compiler)=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    out.mkdir();result={}
    objdump=cross/'usr/bin/arm-linux-gnueabihf-objdump';readelf=cross/'usr/bin/arm-linux-gnueabihf-readelf'
    for label,(path,pin) in zip(('spl','spl-reset','uboot-reset'),CMD_PINS.items()):
        file=build/path;assert sha(file)==pin,path
        cmd=shlex.split(file.read_text().splitlines()[0].split(' := ',1)[1])
        expected_name='spl.c' if label=='spl' else 'reset_manager.c'
        assert cmd[0]=='arm-linux-gnueabihf-gcc-14' and cmd[-4:-2]==['-c','-o'] and Path(cmd[-1])==source/'arch/arm/mach-socfpga'/expected_name
        assert sum(x.startswith('-Wp,-MD,') for x in cmd)==1
        assert ('-DCONFIG_SPL_BUILD' in cmd)==(label!='uboot-reset')
        object_path=out/(label+'.o')
        # Replay only the exact pinned compiler argument vector. The
        # dependency, object and input paths are explicitly isolated.
        cmd=[str(compiler),*(x for x in cmd[1:-2] if not x.startswith('-Wp,-MD,')),str(object_path),str(staged/expected_name)]
        subprocess.run(cmd,cwd=build,env=env,check=True,capture_output=True,timeout=60)
        elf=subprocess.run([str(readelf),'-h',str(object_path)],env=env,check=True,capture_output=True,text=True).stdout
        assert 'ARM' in elf and 'REL (Relocatable file)' in elf
        sym='spl_boot_device' if label=='spl' else 'reset_deassert_peripherals_handoff'
        dis=subprocess.run([str(objdump),'-dr','--disassemble='+sym,str(object_path)],env=env,check=True,capture_output=True,text=True).stdout
        # Only one boot-device peripheral release call; no PL330 reset
        # release or other boot device can exist in the source-pinned body.
        if label=='spl':
            assert dis.count('R_ARM_THM_CALL\tsocfpga_per_reset')==1 and '#278' in dis and '0x116' in dis and 'R_ARM_THM_CALL\thang' in dis,dis
        else:
            assert 'R_ARM_THM_CALL\thang' in dis and '#31' in dis and '#4096' in dis and '#255' in dis,dis
            assert sum('\tstr\t' in ln for ln in dis.splitlines())==1 and '[r3, #20]' in dis,dis
        (out/(label+'.disasm')).write_text(dis)
        result[label]={'object_sha256':sha(object_path),'disassembly_sha256':sha(out/(label+'.disasm')),'scope':sym}
        print('PASS ARM object',label,result[label]['object_sha256'])
    (out/'objects.json').write_text(json.dumps({'objects':result,'physical_access_allowed':False,'linked':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
