#!/usr/bin/env python3
"""Create only a regular-file R11 CPU1-reset diagnostic image."""
import argparse,hashlib,json
from pathlib import Path
from atlas_r8_isolated_sd_image import create,verify_structure,A2_LBA,SECTOR
from prepare_atlas_r11_uboot import KERNEL,DTB
from build_atlas_r10_preflight_kernel import RBF,CPIO
SFP='b1f3d69079b5d67090b0d2101dd57e051769e72a56e2a8b65539d7dfa798d62f'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def make_image(kbuild,ubuild,dtb,host,out):
 kr=json.loads((kbuild/'atlas16-r11-preflight-build.json').read_text())
 ur=json.loads((ubuild/'atlas-r11-boot-build.json').read_text())
 for r in (kr,ur):
  require(r['profile']=='R11-CPU1-RESET-PREFLIGHT' and r['physical_access_allowed'] is False and r['boot_qualified'] is False,'wrong profile')
 require(kr['lw_effect_caller_present'] is False and ur['fpga_bridge_release_allowed'] is False,'bridge effect not authorized')
 require(kr['rbf_sha256']==RBF and kr['initramfs_sha256']==CPIO,'embedded file identity')
 require(kr['zimage_sha256']==ur['kernel_sha256']==KERNEL and kr['zimage_size']==ur['kernel_size']==7371736,'kernel pin')
 require(ur['dtb_sha256']==sha(dtb)==DTB and ur['dtb_size']==dtb.stat().st_size==21040,'DTB pin')
 kernel=kbuild/'arch/arm/boot/zImage';sfp=ubuild/'u-boot-with-spl.sfp'
 kp=(7371736,KERNEL);sp=(462173,SFP);dp=(21040,DTB)
 require(ur['sfp_sha256']==SFP and ur['sfp_size']==sp[0] and (sfp.stat().st_size,sha(sfp))==sp,'R11 SFP pin')
 require((kernel.stat().st_size,sha(kernel))==kp,'kernel drift')
 r=create(sfp,kernel,dtb,host,out,sfp_pin=sp,kernel_pin=kp,dtb_pin=dp)
 raw=out.read_bytes();b=sfp.read_bytes()
 require(verify_structure(raw,b,sp)['spl_copies']==4,'SPL structure')
 for at in (510,446+4,462+4,462+8,A2_LBA*SECTOR,A2_LBA*SECTOR+0x40000+64):
  changed=bytearray(raw);changed[at]^=1
  try:verify_structure(bytes(changed),b,sp)
  except ValueError:pass
  else:raise AssertionError('changed image admitted')
 r.update(profile='R11-CPU1-RESET-PREFLIGHT',six_mutations_refused=True,
   diagnostic_scope='isolated SD shutdown, CPU1 reset and GP observations; all bridges stay reset',
   lw_effect_caller_present=False,fpga_bridge_release_allowed=False)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('kbuild','ubuild','dtb','host','out'):p.add_argument(n,type=Path)
 a=p.parse_args();print(json.dumps(make_image(*vars(a).values()),indent=2,sort_keys=True))
