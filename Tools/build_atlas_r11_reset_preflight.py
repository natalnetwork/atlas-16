#!/usr/bin/env python3
"""Build a file-only R11 CPU1-reset observer; no bridge effect or board I/O."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
from prepare_atlas_r11_kernel_config import audit,sha,require,MANIFEST,COMPILER,RBF,CPIO
from stage_atlas_r11_reset_observer import OBS,BASE
REVIEW='980f6eabb3d7fe7c25a9ed7639adb625fa40f21afe358d21467573a53dbff50d'
OBSERVER='5dbc52a918a3419df6d1b0a433dce59cd5dcd32d3441ece941371fe89a812620'
def build(src,old,review,cross,out,jobs,etr=False):
 src,old,review,cross,out=map(Path.resolve,(src,old,review,cross,out))
 require(1<=jobs<=4,'bounded job count')
 require(not out.exists() and not out.is_symlink(),'new output required')
 require(sha(review/'.config')==REVIEW,'review config mismatch')
 original=audit((review/'.config').read_text())
 stage=json.loads((src/'atlas16-r11-reset-observer-manifest.json').read_text())
 require(stage['r10_manifest']==MANIFEST and stage['parent_observer']==BASE and
     stage['observer_sha256']==OBSERVER and stage['lw_effect_caller_present'] is False and
     stage['physical_access_allowed'] is False,'wrong source stage')
 require(sha(src/'atlas16-r10-preflight-manifest.json')==MANIFEST,'source lineage mismatch')
 parent=json.loads((src/'atlas16-r10-preflight-manifest.json').read_text())
 pins={path:(OBSERVER if path==OBS else h) for path,h in parent['outputs'].items()}
 if etr:
  from stage_atlas_r11_etr import PINS
  require(sha(src/'atlas16-r11-etr-manifest.json')=='2bd78d8bcd8d5654ca096f7e068b062bc823824347b0b6f70c6b45ff79d3aa3e','ETR manifest drift')
  require(sha(src/'drivers/clk/socfpga/clk-pll.c')=='e7758cc9f302f51278b2b942c9dc75a570c5a2d680993cc2af8152bf1cc4dc6c' and
      sha(src/'drivers/clk/socfpga/clk-gate.c')=='7a05c4c3f13886b9682a653a1920edc698a70a594b58fb7ec8e23de2092fe20b','clock source drift')
  extra=json.loads((src/'atlas16-r11-etr-manifest.json').read_text())
  require(extra['profile']=='R11-CPU1-ETR-PREFLIGHT' and extra['base_pins']==PINS and
      extra['lw_effect_caller_present'] is False and extra['physical_access_allowed'] is False,'wrong ETR stage')
  require(extra['outputs'][OBS]=='518579e799f07e2851d5aa2bc8356f75369a179e66d4ced25e05fc75ed047143','wrong ETR observer')
  pins.update(extra['outputs'])
 for path,h in pins.items():require(sha(src/path)==h,'source drift '+path)
 require(sha(old/'pinned-firmware/atlas16-r9-gp.rbf')==RBF,'firmware drift')
 require(sha(old/'isolated-rootfs/atlas-isolated.cpio')==CPIO,'initramfs drift')
 compiler=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
 require(sha(compiler)==COMPILER,'compiler drift')
 host=old.parent/'hosttools/usr'
 env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+str(host/'bin')+':'+os.environ['PATH'],
    LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu')+':'+str(host/'lib/x86_64-linux-gnu'),
    BISON_PKGDATADIR=str(host/'share/bison'),M4=str(host/'bin/m4'),
    KBUILD_BUILD_USER='atlas16',KBUILD_BUILD_HOST='atlas16-build')
 out.mkdir();shutil.copyfile(review/'.config',out/'.config')
 for path in ('pinned-firmware/atlas16-r9-gp.rbf','isolated-rootfs/atlas-isolated.cpio'):
  dest=out/path;dest.parent.mkdir();shutil.copyfile(old/path,dest)
 subprocess.run([str(src/'scripts/config'),'--file',str(out/'.config'),
     '--set-str','EXTRA_FIRMWARE_DIR',str(out/'pinned-firmware')],check=True)
 mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+str(cross/'usr/bin/arm-linux-gnueabihf-'),
      'CC='+str(compiler)+' -mfloat-abi=soft','HOSTCC=gcc','LOCALVERSION=']
 subprocess.run([*mk,'olddefconfig'],check=True,env=env)
 cfg=audit((out/'.config').read_text())
 require({k for k in set(cfg)|set(original) if cfg.get(k)!=original.get(k)}=={'EXTRA_FIRMWARE_DIR'},'unreviewed config delta')
 print('PASS resolved R11 single-CPU configuration',sha(out/'.config'),flush=True)
 subprocess.run([*mk,f'-j{jobs}','zImage'],check=True,env=env)
 elf=out/'vmlinux';img=out/'arch/arm/boot/zImage'
 require(img.read_bytes()[0x24:0x28]==bytes.fromhex('18286f01'),'not ARM zImage')
 nm=cross/'usr/bin/arm-linux-gnueabihf-nm'
 syms=subprocess.run([str(nm),str(elf)],check=True,env=env,capture_output=True,text=True).stdout
 for s in ('atlas_r10_reset_readback','atlas_isolation_boot_observer','atlas_gp_kernel_observe','atlas_lw_diag_kernel_once'):
  require(any(ln.endswith(' '+s) for ln in syms.splitlines()),'missing '+s)
 for s in ('socfpga_boot_secondary','armv7pmu_init','register_hw_breakpoint'):
  require(not any(ln.endswith(' '+s) for ln in syms.splitlines()),'unexpected '+s)
 obj=out/('drivers/fpga/atlas16/atlas_hps_isolation_boot_observer.o')
 undef=subprocess.run([str(nm),'-u',str(obj)],check=True,env=env,capture_output=True,text=True).stdout
 require('atlas_r10_reset_readback' in undef and 'atlas_lw_diag_kernel_once' not in undef,'wrong observer call boundary')
 require(('atlas_r11_etr_observe' in undef)==etr,'ETR call boundary')
 if etr:
  for sym in ('atlas_r11_etr_observe','atlas_r11_etr_idle','atlas_r11_debug_reset_readback'):
   require(any(ln.endswith(' '+sym) for ln in syms.splitlines()),'missing '+sym)
  eo=out/'drivers/fpga/atlas16/atlas_r11_etr_kernel.o'
  eundef=subprocess.run([str(nm),'-u',str(eo)],check=True,env=env,capture_output=True,text=True).stdout
  require('ioremap' in eundef and 'iounmap' in eundef and 'atlas_bridge_owner_snapshot' in eundef and
      not any(x in eundef for x in ('fpga_bridge_enable','fpga_bridge_disable','atlas_lw_diag_kernel_once')),'unexpected ETR effect')
 rec={'profile':('R11-CPU1-ETR-PREFLIGHT' if etr else 'R11-CPU1-RESET-PREFLIGHT'),'config_sha256':sha(out/'.config'),
      'zimage_sha256':sha(img),'zimage_size':img.stat().st_size,'vmlinux_sha256':sha(elf),
      'observer_sha256':pins[OBS],'rbf_sha256':RBF,'initramfs_sha256':CPIO,
      'lw_effect_caller_present':False,'physical_access_allowed':False,'boot_qualified':False}
 (out/'atlas16-r11-preflight-build.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 print(json.dumps(rec,sort_keys=True,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','parent','review','cross','out'):p.add_argument(n,type=Path)
 p.add_argument('--jobs',type=int,default=4);p.add_argument('--etr',action='store_true');a=p.parse_args()
 build(*vars(a).values())
