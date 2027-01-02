#!/usr/bin/env python3
"""Link R12 passive, fixture or unqualified supervised candidate profiles."""
import argparse,copy,json,os,re,shutil,subprocess
from pathlib import Path
from prepare_atlas_r11_kernel_config import audit,sha,require,COMPILER,RBF,CPIO
from atlas_r11_etr_build_pins import CONFIG
from stage_atlas_r10_kernel import OBS
PINS={'atlas16-r11-etr-manifest.json':'2bd78d8bcd8d5654ca096f7e068b062bc823824347b0b6f70c6b45ff79d3aa3e',
 'atlas16-r12-aperture-manifest.json':'6cb7e2d9b1b56234fc935a213a225117d6ccf63fe37b20eb2f38241e92e7e85e',
 'atlas16-r12-aperture-walk-manifest.json':'afa8eee546c8a71edf99f752b53042a2668b56d44fd56e50ea68d082e7966405'}
FIXTURE_MANIFEST='atlas16-r12-lw-control-manifest.json'
FIXTURE_SHA='63deb4258e239b9452591f4c33a976355d23b4790864c6485cc780226dd890a8'
TOKEN_PATH='drivers/fpga/atlas16/atlas_r12_test_token.h'
SUPERVISED_PROFILE='R12-LW-CONTROL-SUPERVISED-CANDIDATE-NOT-AUTHORIZED'
def validate_supervised_source(src,fixture):
    require(src.resolve()!=fixture.resolve(),'fixture cannot be supervised candidate')
    require(sha(fixture/FIXTURE_MANIFEST)==FIXTURE_SHA,'wrong canonical fixture manifest')
    canonical=json.loads((fixture/FIXTURE_MANIFEST).read_text())
    m=json.loads((src/FIXTURE_MANIFEST).read_text())
    token=(src/TOKEN_PATH).read_bytes()
    match=re.fullmatch(rb'#define ATLAS_R12_TEST_TOKEN "([A-F0-9]{16})"\n',token)
    require(match is not None and match[1] not in (b'0'*16,b'278A4E6C98B1DF30'),'not a distinct per-image challenge')
    expected=copy.deepcopy(canonical)
    expected['outputs'][TOKEN_PATH]=sha(src/TOKEN_PATH)
    require(m==expected,'non-challenge source delta')
    for n,h in m['outputs'].items():require(sha(src/n)==h,'candidate source drift '+n)
    return expected['outputs'][TOKEN_PATH]
def verify_kernel_payload(out,header,lz4):
    match=re.fullmatch(rb'#define ATLAS_R12_TEST_TOKEN "([A-F0-9]{16})"\n',header)
    require(match is not None,'invalid challenge header')
    token=match[1]+b'\0'
    require(sha(lz4)=='7dae18ceaff6814a75c5d7cc25a9b396e8b71943b521f3e9227769ffb051c0af','wrong pinned LZ4')
    boot=out/'arch/arm/boot'
    z=(boot/'zImage').read_bytes();raw=(boot/'Image').read_bytes()
    pig=(boot/'compressed/piggy_data').read_bytes();elf=(out/'vmlinux').read_bytes()
    require(0<len(raw)<=0x1f00000 and pig.startswith(bytes.fromhex('02214c18')) and
            int.from_bytes(pig[-4:],'little')==len(raw) and z.count(pig)==1,'kernel payload extent')
    r=subprocess.run([str(lz4),'-d','-c'],input=pig[:-4],capture_output=True,check=True,timeout=30)
    require(r.stdout==raw and raw.count(token)==1 and elf.count(token)==1,'challenge not linked into exact compressed kernel')
    if token!=b'278A4E6C98B1DF30\0':
        require(b'278A4E6C98B1DF30\0' not in raw and b'278A4E6C98B1DF30\0' not in elf,'fixture token present')
    return {'raw_image_sha256':sha(boot/'Image'),'piggy_sha256':sha(boot/'compressed/piggy_data')}
def build(src,old,cross,out,lw_fixture=False,supervised_fixture_source=None):
 src,old,cross,out=map(Path.resolve,(src,old,cross,out));require(not out.exists(),'new output required')
 supervised=supervised_fixture_source is not None
 require(not supervised or lw_fixture,'supervised build requires explicit LW fixture integration')
 require(sha(old/'.config')==CONFIG,'wrong R11 parent config')
 prev=audit((old/'.config').read_text())
 pins={}
 for n,h in PINS.items():
  require(sha(src/n)==h,'source manifest drift '+n);m=json.loads((src/n).read_text())
  require(m['physical_access_allowed'] is False,'wrong source profile')
  pins.update(m['outputs'])
 if lw_fixture:
  n=FIXTURE_MANIFEST
  if supervised:challenge_sha=validate_supervised_source(src,supervised_fixture_source)
  else:require(sha(src/n)==FIXTURE_SHA,'fixture source manifest mismatch')
  m=json.loads((src/n).read_text())
  require(m['source_only'] is True and m['operator_setup_qualified'] is False and m['physical_access_allowed'] is False,'not source-only fixture')
  pins.update(m['outputs'])
 for n,h in pins.items():require(sha(src/n)==h,'source drift '+n)
 require(sha(old/'pinned-firmware/atlas16-r9-gp.rbf')==RBF,'firmware drift')
 require(sha(old/'isolated-rootfs/atlas-isolated.cpio')==CPIO,'initramfs drift')
 cc=cross/'usr/bin/arm-linux-gnueabihf-gcc-14';require(sha(cc)==COMPILER,'compiler drift')
 host=old.parent/'hosttools/usr'
 env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+str(host/'bin')+':'+os.environ['PATH'],
    LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu')+':'+str(host/'lib/x86_64-linux-gnu'),
    BISON_PKGDATADIR=str(host/'share/bison'),M4=str(host/'bin/m4'),
    KBUILD_BUILD_USER='atlas16',KBUILD_BUILD_HOST='atlas16-build')
 out.mkdir();shutil.copyfile(old/'.config',out/'.config')
 for n in ('pinned-firmware/atlas16-r9-gp.rbf','isolated-rootfs/atlas-isolated.cpio'):
  p=out/n;p.parent.mkdir();shutil.copyfile(old/n,p)
 sc=[str(src/'scripts/config'),'--file',str(out/'.config'),'--enable','ATLAS16_R12_APERTURE_GUARD',
  '--set-str','EXTRA_FIRMWARE_DIR',str(out/'pinned-firmware')]
 if lw_fixture:sc+=['--enable','ATLAS16_R12_LW_ONE_SHOT']
 subprocess.run(sc,check=True)
 mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+str(cross/'usr/bin/arm-linux-gnueabihf-'),
      'CC='+str(cc)+' -mfloat-abi=soft','HOSTCC=gcc','LOCALVERSION=']
 subprocess.run([*mk,'olddefconfig'],check=True,env=env)
 cfg=audit((out/'.config').read_text())
 require(cfg.get('ATLAS16_R12_APERTURE_GUARD')=='y','guard option not resolved')
 for key in ('ARM_LPAE','HIGHMEM','PCI','VFIO','XEN','HUGETLBFS','TRANSPARENT_HUGEPAGE','DEBUG_LL','XIP_KERNEL'):
  require(cfg.get(key,'n')=='n','unreviewed mapping path '+key)
 allowed={'EXTRA_FIRMWARE_DIR','ATLAS16_R12_APERTURE_GUARD'}
 if lw_fixture:
  require(cfg.get('ATLAS16_R12_LW_ONE_SHOT')=='y','fixture option not resolved')
  allowed.add('ATLAS16_R12_LW_ONE_SHOT')
 require({k for k in set(prev)|set(cfg) if cfg.get(k)!=prev.get(k)}==allowed,'unreviewed config change')
 print('PASS R12 guard Kconfig resolved',sha(out/'.config'),flush=True)
 subprocess.run([*mk,'-j4','zImage'],check=True,env=env)
 elf=out/'vmlinux';img=out/'arch/arm/boot/zImage';nm=cross/'usr/bin/arm-linux-gnueabihf-nm'
 require(img.read_bytes()[0x24:0x28]==bytes.fromhex('18286f01'),'not ARM zImage')
 syms=subprocess.check_output([str(nm),str(elf)],env=env,text=True)
 for s in ('atlas_r12_map_guard_clean','atlas_r12_map_span','atlas_r12_map_pfn','atlas_r12_aperture_walk','atlas_r11_etr_observe'):
  require(any(l.endswith(' '+s) for l in syms.splitlines()),'missing '+s)
 obj=out/'drivers/fpga/atlas16/atlas_hps_isolation_boot_observer.o'
 und=subprocess.check_output([str(nm),'-u',str(obj)],env=env,text=True)
 require('atlas_r12_aperture_walk' in und and 'atlas_lw_diag_kernel_once' not in und,'observer scope')
 require(('atlas_r12_lw_control_once' in und)==lw_fixture,'wrong LW caller boundary')
 if lw_fixture:
  require('atlas_gp_kernel_observe' not in und and 'schedule_timeout_uninterruptible' in und,'wrong fresh GP or fault hold path')
  control=out/'drivers/fpga/atlas16/atlas_r12_lw_control_kernel.o'
  cu=subprocess.check_output([str(nm),'-u',str(control)],env=env,text=True)
  require('atlas_lw_diag_kernel_once' in cu and not any(x in cu for x in ('fpga_bridge_enable','fpga_bridge_disable','ioremap')),'unexpected direct effect')
 rec={'profile':(SUPERVISED_PROFILE if supervised else 'R12-LW-CONTROL-FIXTURE-NOT-FOR-BOOT' if lw_fixture else 'R12-APERTURE-WALK-PREFLIGHT'),'source_manifests':PINS,'config_sha256':sha(out/'.config'),
   'zimage_sha256':sha(img),'zimage_size':img.stat().st_size,'vmlinux_sha256':sha(elf),
   'physical_access_allowed':False,'runtime_no_aperture_qualified':False,'lw_effect_caller_present':lw_fixture,'operator_setup_qualified':False}
 if supervised:rec.update(candidate_source_manifest_sha256=sha(src/FIXTURE_MANIFEST),challenge_header_sha256=challenge_sha)
 (out/'atlas16-r12-aperture-build.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
 print(json.dumps(rec,indent=2,sort_keys=True))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','parent','cross','out'):p.add_argument(n,type=Path)
 p.add_argument('--lw-fixture',action='store_true');p.add_argument('--supervised-fixture-source',type=Path);a=p.parse_args();build(*vars(a).values())
