#!/usr/bin/env python3
"""Create only a regular-file R12 fixture, never a qualified boot image."""
import argparse,json
from pathlib import Path
from atlas_r8_isolated_sd_image import create,verify_structure,A2_LBA,SECTOR,sha
from atlas_r12_fixture_pins import KERNEL,KERNEL_SIZE,CONFIG
PROFILE='R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT'
SFP=(463661,'969a2e29023082d359142415c7fb951f93bcfadaee141e8cd891b7573337295d')
DTB=(21109,'e925fbb56228fc824607f29cba5727538b6d45cc17d66a0cddfba1194c1dbbc6')
STAGE='8d2e6bfeaf10f545080361560ebe22cd163c70982d8081d2fd655d6458b4acc0'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def check_receipts(kr,ur):
    for r in (kr,ur):
        require(r.get('profile')==PROFILE,'wrong fixture profile')
        require(r.get('operator_setup_qualified') is False and
                r.get('physical_access_allowed') is False,'fixture must remain unqualified')
    require(kr.get('runtime_no_aperture_qualified') is False and
            kr.get('lw_effect_caller_present') is True,'wrong runtime scope')
    require(kr.get('zimage_sha256')==ur.get('kernel_sha256')==KERNEL and
            kr.get('zimage_size')==KERNEL_SIZE,'kernel identity')
    require(kr.get('config_sha256')==CONFIG and ur.get('stage_sha256')==STAGE,'source identity')
    require((ur.get('sfp_size'),ur.get('sfp_sha256'))==SFP and
            ur.get('dtb_sha256')==DTB[1],'boot artifact identity')
def make_image(kbuild,ubuild,dtb,host,out):
    require(out.name.endswith('-NOT-FOR-BOOT.img'),'explicit fixture filename required')
    kr=json.loads((kbuild/'atlas16-r12-aperture-build.json').read_text())
    ur=json.loads((ubuild/'atlas-r12-fixture-boot-build.json').read_text())
    check_receipts(kr,ur)
    kernel=kbuild/'arch/arm/boot/zImage';sfp=ubuild/'u-boot-with-spl.sfp'
    r=create(sfp,kernel,dtb,host,out,sfp_pin=SFP,kernel_pin=(KERNEL_SIZE,KERNEL),dtb_pin=DTB)
    raw=out.read_bytes();b=sfp.read_bytes()
    require(verify_structure(raw,b,SFP)['spl_copies']==4,'SPL structure')
    for at in (510,446+4,462+4,462+8,A2_LBA*SECTOR,A2_LBA*SECTOR+0x40000+64):
        changed=bytearray(raw);changed[at]^=1
        try:verify_structure(bytes(changed),b,SFP)
        except ValueError:pass
        else:raise AssertionError('changed image admitted')
    r.update(profile=PROFILE,operator_setup_qualified=False,
             runtime_no_aperture_qualified=False,six_mutations_refused=True,
             physical_access_allowed=False,programming_allowed=False,boot_qualified=False,
             lw_effect_caller_present=True)
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('kbuild','ubuild','dtb','host','out'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(make_image(*vars(a).values()),indent=2,sort_keys=True))
