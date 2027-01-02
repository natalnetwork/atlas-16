#!/usr/bin/env python3
"""Create a regular-file R12 supervised candidate. Never authorizes boot."""
import argparse,json,re
from pathlib import Path
from atlas_r8_isolated_sd_image import create,verify_structure,A2_LBA,A2_COUNT,SECTOR,sha
from atlas_r12_fixture_sd_image import DTB
from build_atlas_r12_aperture_preflight import SUPERVISED_PROFILE as PROFILE
FIXTURE_CHALLENGE='874586c60fda3ca498132d8febabdc07747f1222dc2990386054271d8dc126f6'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def ishash(v):return isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) is not None and v!='0'*64
def check_receipts(kr,ur,record_sha):
 for r in (kr,ur):
  require(r.get('profile')==PROFILE and r.get('operator_setup_qualified') is False and
          r.get('physical_access_allowed') is False,'candidate cannot be preauthorized')
 require(kr.get('runtime_no_aperture_qualified') is False and kr.get('lw_effect_caller_present') is True,'candidate scope')
 for n in ('zimage_sha256','vmlinux_sha256','config_sha256','challenge_header_sha256','candidate_source_manifest_sha256'):
  require(ishash(kr.get(n)),'kernel metadata '+n)
 for n in ('sfp_sha256','stage_sha256'):
  require(ishash(ur.get(n)),'boot metadata '+n)
 require(kr['challenge_header_sha256']!=FIXTURE_CHALLENGE and
  ur.get('challenge_header_sha256')==kr['challenge_header_sha256'] and
  ur.get('candidate_kernel_source_manifest_sha256')==kr['candidate_source_manifest_sha256'],'challenge binding')
 require(ur.get('kernel_build_record_sha256')==record_sha and ishash(record_sha) and
  ur.get('kernel_sha256')==kr['zimage_sha256'] and ur.get('dtb_sha256')==DTB[1],'boot/kernel receipt binding')
 require(type(kr.get('zimage_size')) is int and 0<kr['zimage_size']<0x1f00000 and
  type(ur.get('sfp_size')) is int and 262208<ur['sfp_size']<=A2_COUNT*SECTOR,'artifact size')
def make_image(kbuild,ubuild,dtb,host,out):
 require(out.name.endswith('-NOT-AUTHORIZED.img'),'candidate filename must declare no authorization')
 kb=kbuild/'atlas16-r12-aperture-build.json';ub=ubuild/'atlas-r12-fixture-boot-build.json'
 kr=json.loads(kb.read_text());ur=json.loads(ub.read_text())
 check_receipts(kr,ur,sha(kb.read_bytes()))
 kernel=kbuild/'arch/arm/boot/zImage';sfp=ubuild/'u-boot-with-spl.sfp'
 require(sha((kbuild/'.config').read_bytes())==kr['config_sha256'] and
         sha((kbuild/'vmlinux').read_bytes())==kr['vmlinux_sha256'],'linked kernel evidence drift')
 kp=(kr['zimage_size'],kr['zimage_sha256']);sp=(ur['sfp_size'],ur['sfp_sha256'])
 r=create(sfp,kernel,dtb,host,out,sfp_pin=sp,kernel_pin=kp,dtb_pin=DTB)
 raw=out.read_bytes();b=sfp.read_bytes()
 require(verify_structure(raw,b,sp)['spl_copies']==4,'SPL structure')
 for at in (510,446+4,462+4,462+8,A2_LBA*SECTOR,A2_LBA*SECTOR+0x40000+64):
  changed=bytearray(raw);changed[at]^=1
  try:verify_structure(bytes(changed),b,sp)
  except ValueError:pass
  else:raise AssertionError('changed image admitted')
 r.update(profile=PROFILE,operator_setup_qualified=False,runtime_no_aperture_qualified=False,
          six_mutations_refused=True,physical_access_allowed=False,programming_allowed=False,
          boot_qualified=False,lw_effect_caller_present=True,
          challenge_header_sha256=kr['challenge_header_sha256'],
          kernel_build_record_sha256=sha(kb.read_bytes()),uboot_build_record_sha256=sha(ub.read_bytes()))
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('kbuild','ubuild','dtb','host','out'):p.add_argument(n,type=Path)
 a=p.parse_args();print(json.dumps(make_image(*vars(a).values()),indent=2,sort_keys=True))
