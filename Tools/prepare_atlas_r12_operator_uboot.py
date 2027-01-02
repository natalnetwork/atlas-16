#!/usr/bin/env python3
"""Source-pinned R12 fixture or supervised candidate; never program or boot."""
import argparse,hashlib,json,os,re,shutil,tempfile
from pathlib import Path
from prepare_atlas_r12_control_dtb import MARK
from stage_atlas_r12_lw_control import require,replace
ROOT=Path(__file__).resolve().parents[1]
BASE='a680dda2d12109b1929b4e3c5ebb8d2ce88116c2cf0f2294e9b853c7d97cbffd'
MK='b277a6659d42c37d0f9b4196db2b97524f4e9e355ce6e0bca02f39f3282ff4c0'
DTB='e925fbb56228fc824607f29cba5727538b6d45cc17d66a0cddfba1194c1dbbc6'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan(src,kbuild,dtb,supervised_kernel_source=None,fixture_kernel_source=None):
 raw=(src/'atlas-r11-boot-stage.json').read_bytes();require(sha(raw)==BASE,'wrong R11 ETR boot source')
 parent=json.loads(raw)
 for n,h in parent['outputs'].items():require(sha((src/n).read_bytes())==h,'source drift '+n)
 require(sha((src/'common/Makefile').read_bytes())==MK,'makefile drift')
 from atlas_r12_fixture_pins import KERNEL,KERNEL_SIZE,CONFIG
 from build_atlas_r12_aperture_preflight import SUPERVISED_PROFILE,validate_supervised_source,verify_kernel_payload,FIXTURE_MANIFEST,TOKEN_PATH
 kr=json.loads((kbuild/'atlas16-r12-aperture-build.json').read_text());k=(kbuild/'arch/arm/boot/zImage').read_bytes();d=dtb.read_bytes()
 supervised=supervised_kernel_source is not None
 profile='R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT'
 token=b'#define ATLAS_R12_TEST_TOKEN "278A4E6C98B1DF30"\n'
 if supervised:
  require(fixture_kernel_source is not None,'missing canonical fixture source')
  challenge_sha=validate_supervised_source(supervised_kernel_source,fixture_kernel_source)
  require(kr.get('challenge_header_sha256')==challenge_sha and
   kr.get('candidate_source_manifest_sha256')==sha((supervised_kernel_source/FIXTURE_MANIFEST).read_bytes()),'candidate kernel source receipt drift')
  KERNEL=sha(k);KERNEL_SIZE=len(k);CONFIG=sha((kbuild/'.config').read_bytes())
  profile=SUPERVISED_PROFILE;token=(supervised_kernel_source/TOKEN_PATH).read_bytes()
  require(kr.get('vmlinux_sha256')==sha((kbuild/'vmlinux').read_bytes()),'linked kernel ELF provenance')
  verify_kernel_payload(kbuild,token,fixture_kernel_source.parent/'hosttools/usr/bin/lz4')
 require(kr['profile']==profile and kr['config_sha256']==CONFIG and
  kr['zimage_sha256']==sha(k)==KERNEL and kr['zimage_size']==len(k)==KERNEL_SIZE and
  kr['lw_effect_caller_present'] is True and kr['operator_setup_qualified'] is False and kr['physical_access_allowed'] is False and
  kr['runtime_no_aperture_qualified'] is False,'wrong R12 development fixture/candidate')
 require(sha(d)==DTB and len(d)==21109,'wrong R12 DTB placeholder')
 files={}
 name='common/atlas_isolated_boot_gate.c';s=(src/name).read_text()
 for fname,addr,data in [('ISOLINUX.BIN','0x02000000',k),('ISOLINUX.DTB','0x03f00000',d)]:
  rows=re.findall(r'^    \{"ATLAS16/'+re.escape(fname)+r'".*$',s,re.M);require(len(rows)==1,'pin row')
  pin='    {"ATLAS16/'+fname+'",'+addr+'UL,'+str(len(data))+'UL,{'+','.join('0x'+sha(data)[i:i+2] for i in range(0,64,2))+'}},'
  s=replace(s,rows[0],pin)
 files[name]=s.encode()
 name='common/main.c';s=(src/name).read_text()
 s=replace(s,'extern int atlas_r10_uboot_prepare_launch(int,int);','extern int atlas_r10_uboot_prepare_launch(int,int);\nextern int atlas_r12_operator_gate(void *,int,int,int);')
 s=replace(s,'len>7372944UL','len>'+str(KERNEL_SIZE)+'UL')
 s=replace(s,'if(atlas_r10_uboot_prepare_launch(1,1)||atlas_observe(context))return -1;',
 '''if(atlas_r10_uboot_prepare_launch(1,1)||atlas_observe(context))return -1;
    if(atlas_r12_operator_gate((void *)dtb,1,1,1)||atlas_observe(context))return -1;''')
 s=replace(s,'Atlas16 R11: pinned Linux/DTB verified; SDMMC isolated; no FPGA load','Atlas16 R12: pinned Linux/DTB verified; SDMMC isolated; operator receipt recorded; no FPGA load')
 s=replace(s,'Atlas16 R11 isolated CPU1-reset preflight; no command shell','Atlas16 R12 supervised LW '+('candidate' if supervised else 'fixture')+'; no command shell')
 files[name]=s.encode()
 files['common/Makefile']=(src/'common/Makefile').read_bytes()+b'\nobj-y += atlas_r12_operator_uboot.o atlas_r12_boot_receipt.o\n'
 for name in ('atlas_r12_boot_receipt.c','atlas_r12_boot_receipt.h'):
  files['common/'+name]=(ROOT/'Software/driver/experimental'/name).read_bytes()
 files['common/atlas_r12_operator_uboot.c']=(ROOT/'Software/boot/atlas_r12_operator_uboot.c').read_bytes()
 files['common/atlas_r12_test_token.h']=token
 r={'profile':profile,'parent_sha256':BASE,
  'outputs':{n:sha(b) for n,b in files.items()},'kernel_sha256':KERNEL,'kernel_size':KERNEL_SIZE,
  'dtb_sha256':DTB,'dtb_size':len(d),'physical_access_allowed':False,'operator_setup_qualified':False}
 if supervised:r.update(challenge_header_sha256=challenge_sha,candidate_kernel_source_manifest_sha256=kr['candidate_source_manifest_sha256'])
 return files,r
def stage(src,kbuild,dtb,dst,supervised_kernel_source=None,fixture_kernel_source=None):
 require(not dst.exists() and not dst.is_symlink(),'fresh clone required')
 files,r=plan(src,kbuild,dtb,supervised_kernel_source,fixture_kernel_source);shutil.copytree(src,dst,copy_function=os.link,symlinks=True)
 for n,b in files.items():
  p=dst/n;fd,tmp=tempfile.mkstemp(dir=p.parent)
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,(p.stat().st_mode&0o777) if p.exists() else 0o644);os.replace(tmp,p)
  if (src/n).exists():require(not os.path.samefile(src/n,p),'shared patched inode')
 (dst/'atlas-r12-fixture-boot-stage.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','kernel_build','dtb','dst'):p.add_argument(n,type=Path)
 p.add_argument('--supervised-kernel-source',type=Path);p.add_argument('--fixture-kernel-source',type=Path)
 a=p.parse_args();print(json.dumps(stage(*vars(a).values()),indent=2,sort_keys=True))
