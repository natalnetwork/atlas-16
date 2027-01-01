"""Prepare a NEW source-only Atlas16 target kernel candidate.

Source archive is pinned to official MiSTer-v5.15 branch commit. This
does NOT reproduce the old booted binary, build/boot/flash a device or
grant access. No arbitrary source tree, write to block device or sudo.
"""
import argparse,hashlib,json,re,tarfile,tempfile,shutil
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
UPSTREAM='https://github.com/MiSTer-devel/Linux-Kernel_MiSTer'
COMMIT='5fcfae36975b217f6ab82b501065f3b13173ae15'
ARCHIVE_URL='https://codeload.github.com/MiSTer-devel/Linux-Kernel_MiSTer/tar.gz/'+COMMIT
ARCHIVE_SHA='fda82daa065b08bd0e43b472f4e14cb833e0e1ed54065d86dd25eaf72e107f83'
ARCHIVE_SIZE=217259590
ARCHIVE_ROOT='Linux-Kernel_MiSTer-'+COMMIT
DRIVER_FILES=(
    'Kconfig','Makefile','atlas_hps_isolation_boot_observer.c',
    'atlas_hps_bridge_readback.c','atlas_hps_bridge_readback.h',
    'atlas_hps_manager_readback.c','atlas_hps_manager_readback.h',
    'atlas_hps_bridge_owner.c','atlas_hps_bridge_owner.h',
    'atlas_hps_r8_bridge_transition.c','atlas_hps_r8_bridge_transition.h','atlas_hps_r8_window_lease.c','atlas_hps_r8_window_lease.h','atlas_hps_r8_window_kernel.c','atlas_hps_r8_window_kernel.h',
    'atlas_hps_image_core.c','atlas_hps_image_core.h',
    'atlas_hps_lifetime_core.c','atlas_hps_lifetime_core.h',
    'atlas_hps_lifetime_kernel.c','atlas_hps_lifetime_kernel.h',
    'atlas_hps_resource_kernel.c','atlas_hps_resource_map.c','atlas_hps_resource_map.h',
    'atlas_hps_socfpga_image.c','atlas_hps_socfpga_image.h',
    'atlas_hps_transport_chrdev.c','atlas_hps_transport_chrdev.h',
    'atlas_hps_transport_core.c','atlas_hps_transport_core.h','atlas_hps_transport_uapi.h',
    'atlas_hps_continuity_policy.c','atlas_hps_continuity_policy.h',
)
# Deliberately unlinked source-only sector companion; not part of the five-window provider.
UNLINKED_COMPANION={'atlas_boot_sector_resource.c':'5c4e5eb786cd76c19eb8acc2d6551628bdc1e5b5c3a0aba90d2ce83bae037f23','atlas_boot_sector_resource.h':'d8bcf4a00264948dcb53cafa63263657e04deda0bdf8a7a0b858361e862876a2'}
REQUIRED=(
    'ARM','ARCH_INTEL_SOCFPGA','OF','FPGA','FPGA_MGR_SOCFPGA','FPGA_BRIDGE',
    'SOCFPGA_FPGA_BRIDGE','ATLAS16_HPS_TRANSPORT','CRYPTO_SHA256',
    'BLK_DEV_LOOP','EXT4_FS','FAT_FS','VFAT_FS','MMC','MMC_BLOCK','MMC_DW','MMC_DW_PLTFM',
    'USB','USB_DWC2','USB_DWC2_HOST','USB_STORAGE','SCSI','BLK_DEV_SD',
    'HID','HID_GENERIC','USB_HID','NET','UNIX','INET','STMMAC_ETH','STMMAC_PLATFORM','DWMAC_SOCFPGA',
)
EXPLICIT_DISABLED=('DEVMEM','MODULES','OF_OVERLAY','FPGA_REGION','DEBUG_FS','UIO','FB_MISTER','SND_MISTER_AUDIO','SPI_SPIDEV','LOCALVERSION_AUTO','WIRELESS')
FORBIDDEN=(
    'DEVMEM','DEVKMEM','UIO','MODULES','OF_OVERLAY','FPGA_REGION','OF_FPGA_REGION',
    'KEXEC','KEXEC_FILE','DEBUG_FS','BPF_SYSCALL','KPROBES','PROC_KCORE',
    'FB_MISTER','SND_MISTER_AUDIO','SPI_SPIDEV','LOCALVERSION_AUTO',
    'WIRELESS','WLAN','CFG80211','MAC80211','JOYSTICK_XONE',
)
def require(ok,msg):
    if not ok:raise ValueError(msg)
def regular(p):
    require(p.is_file() and not p.is_symlink(),'input must be a regular file: '+str(p))
    return p
def sha(p):
    h=hashlib.sha256()
    with regular(p).open('rb') as f:
        for x in iter(lambda:f.read(1024*1024),b''):h.update(x)
    return h.hexdigest()
def integrate(src,driver):
    """Integrate only into a separate staged, already verified source tree."""
    fpga=src/'drivers/fpga';dest=fpga/'atlas16'
    require(not dest.exists() and not dest.is_symlink(),'Atlas16 subtree already present')
    k=regular(fpga/'Kconfig');m=regular(fpga/'Makefile')
    kt=k.read_text();mt=m.read_text()
    require(kt.count('endif # FPGA')==1 and 'menuconfig FPGA' in kt,'unexpected source FPGA Kconfig')
    require('fpga-mgr.o' in mt and 'atlas16/' not in mt and 'ATLAS16_HPS_TRANSPORT' not in kt,'unexpected source FPGA Makefile/Kconfig')
    names=set(DRIVER_FILES)
    actual=set(p.name for p in driver.iterdir() if p.suffix in ('.h','.c') or p.name in ('Makefile','Kconfig'))
    require(actual==names or actual==names|set(UNLINKED_COMPANION),'unreviewed or missing driver sources')
    for n in actual-names:require(sha(regular(driver/n))==UNLINKED_COMPANION[n],'unexpected unlinked companion change')
    files={name:sha(driver/name) for name in DRIVER_FILES}
    dest.mkdir()
    for name in DRIVER_FILES:
        shutil.copyfile(regular(driver/name),dest/name)
        require(sha(dest/name)==files[name],'driver copy mismatch')
    k.write_text(kt.replace('endif # FPGA','source "drivers/fpga/atlas16/Kconfig"\n\nendif # FPGA'))
    m.write_text(mt.rstrip()+'\n\n# Atlas16 protected transport, no automatic provider registration.\nobj-$(CONFIG_ATLAS16_HPS_TRANSPORT) += atlas16/\n')
    return {'files':files,'integrated_kconfig_sha256':sha(k),'integrated_makefile_sha256':sha(m)}
def config_values(text):
    values={}
    for line in text.splitlines():
        p=re.fullmatch(r'CONFIG_([A-Z0-9_]+)=(.*)',line)
        n=re.fullmatch(r'# CONFIG_([A-Z0-9_]+) is not set',line)
        if p:key,val=p.groups()
        elif n:key,val=n.group(1),'n'
        else:continue
        require(key not in values,'duplicate config symbol: '+key)
        values[key]=val
    return values
def verify_config(text,bridge_readback=False,isolation_observer=False,manager_observer=False,first_config=False,gp_observer=False):
    values=config_values(text)
    require(not isolation_observer or bridge_readback,'observer requires pinned bridge readback')
    required=REQUIRED+('ATLAS16_SOCFPGA_BRIDGE_READBACK',) if bridge_readback else REQUIRED
    if isolation_observer:required+=('ATLAS16_ISOLATION_BOOT_OBSERVER',)
    else:require(values.get('ATLAS16_ISOLATION_BOOT_OBSERVER','n')=='n','observer enabled without explicit diagnostic profile')
    require(not manager_observer or isolation_observer,'manager observer requires isolation observer')
    if manager_observer:required+=('ATLAS16_ISOLATION_MANAGER_OBSERVER',)
    else:require(values.get('ATLAS16_ISOLATION_MANAGER_OBSERVER','n')=='n','manager observer enabled without explicit profile')
    require(not first_config or manager_observer,'first config requires exact manager observer')
    require(not gp_observer or first_config,'GP observation requires exact first config')
    if gp_observer:required+=('ATLAS16_ISOLATED_GP_OBSERVER',)
    else:require(values.get('ATLAS16_ISOLATED_GP_OBSERVER','n')=='n','GP observer enabled without distinct R9 profile')
    if first_config:
        required+=('ATLAS16_ISOLATED_FIRST_CONFIG','FW_LOADER')
        require(values.get('EXTRA_FIRMWARE')==('"atlas16-r9-gp.rbf"' if gp_observer else '"atlas16-r8-seed3.rbf"'),'exact embedded firmware required')
    else:
        require(values.get('ATLAS16_ISOLATED_FIRST_CONFIG','n')=='n','first config enabled without explicit pinned trial')
        require(values.get('EXTRA_FIRMWARE','""')=='""','unexpected embedded firmware in passive profile')
    for k in required:require(values.get(k)=='y','required built-in config missing: '+k)
    if not bridge_readback:require(values.get('ATLAS16_SOCFPGA_BRIDGE_READBACK','n')=='n','bridge patch option enabled without validated patch')
    for k in FORBIDDEN:require(values.get(k,'n')=='n','forbidden kernel config enabled: '+k)
    for k in EXPLICIT_DISABLED:require(values.get(k)=='n','root security switch missing from resolved config: '+k)
    require(values.get('LOCALVERSION')=='"-Atlas16-protected"','wrong separate kernel release identifier')
    return {'status':'config_verified_only','required_builtins':list(required),'forbidden_settings':list(FORBIDDEN),
            'localversion':'-Atlas16-protected','physical_access_allowed':False,'boot_qualified':False}
def fragment(bridge_readback=False,isolation_observer=False):
    required=REQUIRED+('ATLAS16_SOCFPGA_BRIDGE_READBACK',) if bridge_readback else REQUIRED
    require(not isolation_observer or bridge_readback,'observer requires pinned bridge readback')
    if isolation_observer:required+=('ATLAS16_ISOLATION_BOOT_OBSERVER',)
    return '\n'.join([*(f'CONFIG_{p}=y' for p in required),*(f'# CONFIG_{p} is not set' for p in FORBIDDEN),'CONFIG_LOCALVERSION="-Atlas16-protected"'])+'\n'
def extract(archive,dest):
    require(regular(archive).stat().st_size==ARCHIVE_SIZE and sha(archive)==ARCHIVE_SHA,'official pinned archive mismatch')
    def strict(m,d):
        a=PurePosixPath(m.name)
        require(a.parts and a.parts[0]==ARCHIVE_ROOT and '..' not in a.parts and not a.is_absolute(),'unsafe archive member')
        require(m.isdir() or m.isreg() or m.issym() or m.islnk(),'unsafe archive member type')
        return tarfile.data_filter(m,d)
    with tarfile.open(archive,mode='r:gz') as t:t.extractall(dest,filter=strict)
def stage(archive,out,bridge_readback=False,isolation_observer=False):
    require(not isolation_observer or bridge_readback,'observer requires pinned bridge readback')
    require(not out.exists() and not out.is_symlink(),'output already exists')
    require(out.parent.is_dir(),'output parent does not exist')
    with tempfile.TemporaryDirectory(prefix='atlas-protected-kernel-',dir=out.parent) as tmp:
        tmp=Path(tmp);extract(archive,tmp);src=tmp/ARCHIVE_ROOT
        integrated=integrate(src,ROOT/'Software/driver')
        (src/'atlas16-protected.config').write_text(fragment(bridge_readback,isolation_observer))
        report={'status':'source_staged_only','upstream':UPSTREAM,'commit':COMMIT,'archive_sha256':ARCHIVE_SHA,
                'profile_fragment_sha256':sha(src/'atlas16-protected.config'),**integrated,
                'physical_access_allowed':False,'boot_qualified':False,'isolation_observer':isolation_observer}
        (src/'atlas16-source-manifest.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        if bridge_readback:
            from patch_atlas_target_bridge_readback import patch
            patch(src)
            report=json.loads((src/'atlas16-source-manifest.json').read_text())
        # temp and final are on same filesystem; no preexisting output.
        require(not out.exists() and not out.is_symlink(),'output appeared during staging')
        src.rename(out)
    print(json.dumps(report,indent=2,sort_keys=True))
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('stage');s.add_argument('archive',type=Path);s.add_argument('new_output',type=Path);s.add_argument('--bridge-readback',action='store_true')
    v=sub.add_parser('verify-config');v.add_argument('config',type=Path);v.add_argument('--bridge-readback',action='store_true')
    f=sub.add_parser('fragment');f.add_argument('--bridge-readback',action='store_true')
    for parser in (s,v,f):parser.add_argument('--isolation-observer',action='store_true')
    a=p.parse_args()
    if a.command=='stage':stage(a.archive.absolute(),a.new_output.absolute(),a.bridge_readback,a.isolation_observer)
    elif a.command=='verify-config':print(json.dumps(verify_config(regular(a.config).read_text(),a.bridge_readback,a.isolation_observer),indent=2))
    else:print(fragment(a.bridge_readback,a.isolation_observer),end='')
if __name__=='__main__':main()
