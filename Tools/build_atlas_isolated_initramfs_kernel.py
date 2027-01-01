"""Build separate pinned embedded diagnostic userspace kernel; never boot."""
import argparse,hashlib,json,os,re,struct,subprocess
from pathlib import Path
from atlas_isolated_initramfs import build as build_init,validate,CMDLINE,verify_config as verify_isolated
from build_atlas_protected_kernel_candidate import run,validate_stage,finish_image
from prepare_atlas_protected_kernel import verify_config,REQUIRED,FORBIDDEN,regular,require,sha

# These upstream files define the actual ARM boot argument and initrd paths.
BOOT_SOURCE_PINS={
 'init/initramfs.c':'9b99eee088e15719afd5b3e38561697f219c191b74dd3c4c77f61f60410ba133',
 'init/main.c':'1fc925f8232a49e5c1fcbd8d5e1bbb44317985d5db61f8547aead706a30ed5f0',
 'drivers/of/fdt.c':'6443fcfeeb23b301d4a83b9e9cd63ca9c79fd87209d9889673846e23d2455d63',
 'arch/arm/kernel/atags_parse.c':'4052fef10e087c387ddbbde026c0adfaf225597d95f588300c63032dfb016b08',
 'usr/Makefile':'25aab6bb5022f3dff685d41347334c4ef860b60f6db1648434e8a50258f1dc4e',
 'usr/initramfs_data.S':'a084b18f567d6535d0160a1fe6604b1b113e5c905f462cf15fae810a2a736cbd',
 'usr/Kconfig':'9d909d6016372f444016de5647660e4bc93488a401355b8237e74a8729eadbd7',
 'include/asm-generic/vmlinux.lds.h':'1ba06c7ea21ff1aed0b8be94d0919979c738638c3f75129b5a785ef4a9d6b9e1',
}
def verify_boot_sources(src,no_fallback=False):
    pins=dict(BOOT_SOURCE_PINS)
    if no_fallback:
        from patch_atlas_isolated_init_fallback import PATCHED_PIN,validate
        pins['init/main.c']=PATCHED_PIN
        validate(regular(src/'init/main.c').read_bytes())
    for name,pin in pins.items():
        require(sha(regular(src/name))==pin,'upstream isolated boot source differs: '+name)
    return pins

def read_window(elf,addr,count):
    require(elf[:7]==b'\x7fELF\x01\x01\x01' and len(elf)>=52,'bad kernel ELF')
    ty,machine,version,entry,po,so,flags,eh,pe,pn,se,sn,si=struct.unpack_from('<HHIIIIIHHHHHH',elf,16)
    require(machine==40 and ty==2 and eh==52 and pe==32 and 0<pn<256 and po+pn*pe<=len(elf),'not linked ARM kernel')
    data=[]
    for i in range(pn):
        t,off,va,pa,fs,ms,fl,align=struct.unpack_from('<8I',elf,po+i*pe)
        if t==1 and va<=addr and addr+count<=va+fs and off+fs<=len(elf):
            data.append(elf[off+addr-va:off+addr-va+count])
    require(len(data)==1,'initramfs symbol not uniquely file-backed')
    return data[0]

def linked_review(elf,archive):
    info=run(['readelf','-Ws',str(elf)],stdout=subprocess.PIPE,text=True).stdout
    def sym(name):
        matches=re.findall(r'^\s*\d+:\s+([0-9a-fA-F]+)\s+\d+\s+\S+\s+\S+\s+\S+\s+\S+\s+'+re.escape(name)+r'\s*$',info,re.M)
        require(len(set(matches))==1,'missing or ambiguous '+name)
        return int(matches[0],16)
    data=elf.read_bytes()
    size=struct.unpack('<I',read_window(data,sym('__initramfs_size'),4))[0]
    require(size==len(archive),'embedded archive size mismatch')
    require(read_window(data,sym('__initramfs_start'),size)==archive,'linked rootfs differs')
    return hashlib.sha256(archive).hexdigest()

def compressed_review(out,archive):
    boot=out/'arch/arm/boot'
    raw=regular(boot/'Image').read_bytes()
    piggy=regular(boot/'compressed/piggy_data').read_bytes()
    z=regular(boot/'zImage').read_bytes()
    require(raw.count(archive)==1,'archive not uniquely embedded in raw Image')
    require(z.count(piggy)==1,'compressed payload not uniquely embedded in zImage')
    require(len(piggy)>8 and piggy[:4]==bytes.fromhex('02214c18') and int.from_bytes(piggy[-4:],'little')==len(raw),'kernel LZ4 size trailer mismatch')
    expanded=run(['lz4','-d','-c','-'],input=piggy[:-4],stdout=subprocess.PIPE).stdout
    require(expanded==raw,'LZ4 payload differs from raw Image')
    return {'raw_image_sha256':hashlib.sha256(raw).hexdigest(),
      'compressed_payload_sha256':hashlib.sha256(piggy).hexdigest(),
      'archive_offset_in_image':raw.index(archive),'payload_offset_in_zimage':z.index(piggy)}

def build(src,out,cross,cc,hostcc,jobs,no_fallback=False,first_config_rbf=None):
    stage=validate_stage(src);pins=verify_boot_sources(src,no_fallback);require(stage.get('bridge_patch') is not None,'missing protected target bridge source')
    require(not out.exists() and not out.is_symlink(),'output exists');out.mkdir()
    firmware=None;gp=stage.get('gp_observer');fw_name='atlas16-r9-gp.rbf' if gp else 'atlas16-r8-seed3.rbf'
    require(not gp or first_config_rbf is not None,'R9 GP stage requires exact pinned firmware')
    require(bool(stage.get('first_config_state_wait'))==(first_config_rbf is not None),'first config exact-phase wait patch/profile mismatch')
    if first_config_rbf is not None:
        require(stage.get('manager_readback') and no_fallback,'first-config trial requires the isolated manager profile and no fallback')
        rf=regular(first_config_rbf)
        size,pin=(gp['rbf_size'],gp['rbf_sha256']) if gp else (3412816,'c5508c0d4e682f50925d60dce5970b16089c92f1fb5083915196eb6d378cd330')
        require(rf.stat().st_size==size and sha(rf)==pin,'not exact fitted compressed FPP RBF for stage')
        firmware=rf.read_bytes();fd=out/'pinned-firmware';fd.mkdir();(fd/fw_name).write_bytes(firmware)
    init=build_init(out/'isolated-rootfs',cross)
    payload=regular(out/'isolated-rootfs/init').read_bytes()
    archive=regular(out/'isolated-rootfs/atlas-isolated.cpio').read_bytes()
    validate(archive,payload)
    # Relative O= pathname. Source stage is immutable, no external initrd.
    source='isolated-rootfs/atlas-isolated.cpio'
    env=dict(os.environ,KBUILD_BUILD_USER='atlas16',KBUILD_BUILD_HOST='atlas16-build')
    mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+cross,'CC='+cc+' -mfloat-abi=soft','HOSTCC='+hostcc,'LOCALVERSION=']
    run(mk+['MiSTer_defconfig'],env=env)
    sc=[str(src/'scripts/config'),'--file',str(out/'.config')]
    for k in REQUIRED+('ATLAS16_SOCFPGA_BRIDGE_READBACK','BLK_DEV_INITRD','CMDLINE_FORCE','INITRAMFS_FORCE','INITRAMFS_COMPRESSION_NONE'):
        run(sc+['--enable',k],env=env)
    if stage.get('isolation_observer'):run(sc+['--enable','ATLAS16_ISOLATION_BOOT_OBSERVER'],env=env)
    if stage.get('manager_readback'):run(sc+['--enable','ATLAS16_ISOLATION_MANAGER_OBSERVER'],env=env)
    if firmware is not None:
        run(sc+['--enable','ATLAS16_ISOLATED_FIRST_CONFIG','--enable','FW_LOADER'],env=env)
        run(sc+['--set-str','EXTRA_FIRMWARE',fw_name,'--set-str','EXTRA_FIRMWARE_DIR',str(fd)],env=env)
        if gp:run(sc+['--enable','ATLAS16_ISOLATED_GP_OBSERVER'],env=env)
    for k in FORBIDDEN+('BOOT_CONFIG','DEVTMPFS_MOUNT','BINFMT_SCRIPT','CMDLINE_EXTEND','CMDLINE_FROM_BOOTLOADER'):
        run(sc+['--disable',k],env=env)
    for k,v in (('LOCALVERSION','-Atlas16-protected'),('DEFAULT_HOSTNAME','Atlas16'),('INITRAMFS_SOURCE',source),('CMDLINE',CMDLINE)):
        run(sc+['--set-str',k,v],env=env)
    run(mk+['olddefconfig'],env=env)
    cfg=regular(out/'.config').read_text();result=verify_config(cfg,True,bool(stage.get('isolation_observer')),bool(stage.get('manager_readback')),firmware is not None,bool(gp));verify_isolated(cfg,source)
    run(mk+[f'-j{jobs}','prepare','scripts'],env=env)
    release=run(mk+['-s','kernelrelease'],stdout=subprocess.PIPE,text=True,env=env).stdout.strip()
    require(release=='5.15.1-Atlas16-protected','unexpected kernel release')
    run(mk+[f'-j{jobs}','drivers/fpga/'],env=env)
    result.update({'status':'target_objects_compiled_only','commit':stage['commit'],'kernel_release':release,
        'config_sha256':sha(out/'.config'),'driver_object_sha256':sha(out/'drivers/fpga/atlas16/atlas_hps_lifetime_kernel.o'),
        'physical_access_allowed':False,'boot_qualified':False,'raw_bridge_reset':bool(stage.get('raw_bridge_reset')),'manager_readback':bool(stage.get('manager_readback')),'first_config':firmware is not None,'gp_observer':bool(gp)})
    finish_image(mk,env,jobs,out,result)
    verify_isolated(regular(out/'.config').read_text(),source)
    require(regular(out/'usr/initramfs_inc_data').read_bytes()==archive,'Kbuild archive mismatch')
    actual=linked_review(out/'vmlinux',archive);compressed=compressed_review(out,archive)
    if firmware is not None:
        digest=hashlib.sha256(firmware).digest()
        observer=regular(out/'drivers/fpga/atlas16/atlas_hps_isolation_boot_observer.o')
        require(observer.read_bytes().count(digest)==1,'actual ARM observer has the wrong RBF pin')
        require(regular(out/'arch/arm/boot/Image').read_bytes().count(firmware)==1,'exact RBF not uniquely linked in raw kernel')
        require(regular(out/'vmlinux').read_bytes().count(firmware)==1,'exact RBF not uniquely file-backed in linked kernel')
        result['embedded_firmware']={'name':fw_name,'size':len(firmware),'sha256':hashlib.sha256(firmware).hexdigest(),'physical_programming_authorized':False}
    if no_fallback:
        from patch_atlas_isolated_init_fallback import review_object
        result['compiled_init_fallback']=review_object(out/'init/main.o')
    result.update({'status':'embedded_isolated_initramfs_kernel_built_only','initramfs':init,
        'linked_initramfs_sha256':actual,'compiled_config_sha256':sha(out/'.config'),
        'initramfs_source':source,'external_initrd_ignored':True,'forced_cmdline':CMDLINE,'boot_source_pins':pins,'compressed_image':compressed,'init_fallback_removed':no_fallback})
    (out/'atlas16-isolated-kernel-review.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--cross-prefix',required=True);p.add_argument('--cc',required=True);p.add_argument('--first-config-rbf',type=Path);p.add_argument('--no-init-fallback',action='store_true');p.add_argument('--hostcc',default='gcc');p.add_argument('--jobs',type=int,default=4);a=p.parse_args()
    require(1<=a.jobs<=32,'invalid build job count');build(a.source.absolute(),a.output.absolute(),a.cross_prefix,a.cc,a.hostcc,a.jobs,a.no_init_fallback,a.first_config_rbf)
