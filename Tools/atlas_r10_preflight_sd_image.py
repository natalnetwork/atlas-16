#!/usr/bin/env python3
"""Make an offline R10 preflight image, never touch physical media."""
import argparse,hashlib,json
from pathlib import Path
from atlas_r8_isolated_sd_image import create,verify_structure,FAT_LBA,A2_LBA,SECTOR,verify_sfp
from prepare_atlas_r10_uboot_boot import DTB,RBF,CPIO
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def make_image(kbuild,ubuild,dtb,host,out):
    kr=json.loads((kbuild/'atlas16-r10-preflight-build.json').read_text())
    ur=json.loads((ubuild/'atlas-r10-boot-build.json').read_text())
    require(kr['profile']=='R10-RESET-PREFLIGHT' and ur['profile']=='R10-ISOLATED-RESET-PREFLIGHT','wrong preflight profiles')
    for r in (kr,ur):require(r['physical_access_allowed'] is False and r['boot_qualified'] is False,'unexpected authorization')
    require(kr['lw_effect_caller_present'] is False and ur['fpga_bridge_release_allowed'] is False,'bridge effect not authorized')
    require(kr['rbf_sha256']==RBF and kr['initramfs_sha256']==CPIO,'embedded file identity mismatch')
    require(kr['zimage_sha256']==ur['kernel_sha256'] and kr['zimage_size']==ur['kernel_size'],'mismatched linked SPL/Linux pins')
    require(ur['dtb_sha256']==DTB and ur['dtb_size']==dtb.stat().st_size and sha(dtb)==DTB,'restricted DTB mismatch')
    kernel=kbuild/'arch/arm/boot/zImage';sfp=ubuild/'u-boot-with-spl.sfp'
    kp=(kr['zimage_size'],kr['zimage_sha256']);sp=(ur['sfp_size'],ur['sfp_sha256']);dp=(ur['dtb_size'],DTB)
    require((kernel.stat().st_size,sha(kernel))==kp and (sfp.stat().st_size,sha(sfp))==sp,'build file drift')
    r=create(sfp,kernel,dtb,host,out,sfp_pin=sp,kernel_pin=kp,dtb_pin=dp)
    raw=out.read_bytes();b=sfp.read_bytes()
    require(verify_structure(raw,b,sp)['spl_copies']==4,'SPL structure')
    for at in (510,446+4,462+4,462+8,A2_LBA*SECTOR,A2_LBA*SECTOR+0x40000+64):
        changed=bytearray(raw);changed[at]^=1
        try:verify_structure(bytes(changed),b,sp)
        except ValueError:pass
        else:raise AssertionError('changed image admitted')
    r.update(profile='R10-ISOLATED-RESET-PREFLIGHT',six_mutations_refused=True,
        diagnostic_scope='final SD shutdown and read-only reset/GP observations; all bridges stay reset',
        lw_effect_caller_present=False,fpga_bridge_release_allowed=False)
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('kbuild','ubuild','dtb','host','out'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(make_image(*vars(a).values()),indent=2,sort_keys=True))
