#!/usr/bin/env python3
"""Build linked read-only R10 preflight kernel; no media or board access."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
from stage_atlas_r10_kernel import BASE_MANIFEST,BASE_PINS
BASE_CONFIG='ad68ea43a7cec0dc684845e3c7707f842ae4801a45b6fac29fc39c7901ec1b8e'
RBF='49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d'
CPIO='7c2c6af6198f2a252a484c698851a2fc516353c2067c9d87898132b1340ce64e'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source','parent_build','cross','new_build'):p.add_argument(key,type=Path)
    p.add_argument('--jobs',type=int,default=4);a=p.parse_args()
    src,old,cross,out=(getattr(a,k).resolve() for k in ('source','parent_build','cross','new_build'))
    require(1<=a.jobs<=4,'bounded job count')
    require(not out.exists() and not out.is_symlink(),'new build directory required')
    m=json.loads((src/'atlas16-r10-preflight-manifest.json').read_text())
    require(m['source_parent_manifest_sha256']==BASE_MANIFEST and m['base_pins']==BASE_PINS and m['lw_effect_caller_present'] is False and m['physical_access_allowed'] is False,'wrong stage')
    require(sha(src/'atlas16-source-manifest.json')==BASE_MANIFEST,'original R9 stage lineage changed')
    for path,h in m['outputs'].items():require(sha(src/path)==h,'changed R10 source '+path)
    require(sha(old/'.config')==BASE_CONFIG,'parent config changed')
    require(sha(old/'pinned-firmware/atlas16-r9-gp.rbf')==RBF,'R9 firmware drift')
    require(sha(old/'isolated-rootfs/atlas-isolated.cpio')==CPIO,'initramfs drift')
    compiler=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
    require(sha(compiler)=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8','cross compiler changed')
    out.mkdir()
    shutil.copyfile(old/'.config',out/'.config')
    for path in ('pinned-firmware/atlas16-r9-gp.rbf','isolated-rootfs/atlas-isolated.cpio'):
        dest=out/path;dest.parent.mkdir(exist_ok=True);shutil.copyfile(old/path,dest)
    hosttools=old.parent/'hosttools/usr'
    require((hosttools/'bin/flex').is_file() and (hosttools/'bin/bison').is_file(),'missing prepared host tools')
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+str(hosttools/'bin')+':'+os.environ['PATH'],
        LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu')+':'+str(hosttools/'lib/x86_64-linux-gnu'),
        BISON_PKGDATADIR=str(hosttools/'share/bison'),M4=str(hosttools/'bin/m4'),KBUILD_BUILD_USER='atlas16',KBUILD_BUILD_HOST='atlas16-build')
    mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+str(cross/'usr/bin/arm-linux-gnueabihf-'),'CC='+str(compiler)+' -mfloat-abi=soft','HOSTCC=gcc','LOCALVERSION=']
    sc=[str(src/'scripts/config'),'--file',str(out/'.config')]
    subprocess.run([*sc,'--enable','ATLAS16_R10_RESET_OBSERVER','--enable','ATLAS16_R10_LW_CONTROL_DIAG','--set-str','EXTRA_FIRMWARE_DIR',str(out/'pinned-firmware')],check=True)
    subprocess.run([*mk,'olddefconfig'],check=True,env=env)
    cfg=(out/'.config').read_text().splitlines()
    required=['ATLAS16_R10_RESET_OBSERVER','ATLAS16_R10_LW_CONTROL_DIAG','ATLAS16_ISOLATED_GP_OBSERVER','ATLAS16_ISOLATED_FIRST_CONFIG']
    forbidden=['DEVMEM','DEVKMEM','UIO','MODULES','OF_OVERLAY','FPGA_REGION','KEXEC','DEBUG_FS','BPF_SYSCALL','CORESIGHT']
    for k in required:require('CONFIG_'+k+'=y' in cfg,'missing '+k)
    for k in forbidden:require(not any(ln.startswith('CONFIG_'+k+'=') and ln not in ('CONFIG_'+k+'=n',) for ln in cfg),'forbidden config '+k)
    print('PASS restricted R10 resolved config',sha(out/'.config'),flush=True)
    subprocess.run([*mk,f'-j{a.jobs}','zImage'],check=True,env=env)
    img=out/'arch/arm/boot/zImage';elf=out/'vmlinux'
    require(img.read_bytes()[0x24:0x28]==bytes.fromhex('18286f01'),'not ARM zImage')
    nm=cross/'usr/bin/arm-linux-gnueabihf-nm'
    syms=subprocess.run([str(nm),str(elf)],check=True,env=env,capture_output=True,text=True).stdout
    for sym in ('atlas_r10_reset_readback','atlas_lw_diag_kernel_once','atlas_gp_kernel_observe','atlas_isolation_boot_observer'):
        require(any(ln.endswith(' '+sym) for ln in syms.splitlines()),'missing linked symbol '+sym)
    # The actual observer is linked but has no LW effect call reference.
    o=out/'drivers/fpga/atlas16/atlas_hps_isolation_boot_observer.o'
    undef=subprocess.run([str(nm),'-u',str(o)],check=True,env=env,capture_output=True,text=True).stdout
    require('atlas_r10_reset_readback' in undef and 'atlas_lw_diag_kernel_once' not in undef,'observer call boundary')
    record={'profile':'R10-RESET-PREFLIGHT','source_manifest_sha256':sha(src/'atlas16-r10-preflight-manifest.json'),
        'config_sha256':sha(out/'.config'),'zimage_sha256':sha(img),'zimage_size':img.stat().st_size,
        'vmlinux_sha256':sha(elf),'rbf_sha256':RBF,'initramfs_sha256':CPIO,
        'lw_effect_caller_present':False,'physical_access_allowed':False,'boot_qualified':False}
    (out/'atlas16-r10-preflight-build.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
    print(json.dumps(record,sort_keys=True,indent=2))
if __name__=='__main__':main()
