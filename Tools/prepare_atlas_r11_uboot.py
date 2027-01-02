#!/usr/bin/env python3
"""Source-only R11 boot stage. Read CPU1 reset, never reassert it."""
import argparse,hashlib,json,os,re,shutil,tempfile
from pathlib import Path
from prepare_atlas_r10_uboot_boot import EXACT
from build_atlas_r11_reset_preflight import OBSERVER
MANIFEST='49e5208e3fce8479ba4f8d54d77760ab4ea92b0c38e53967f7bfc60bc3b0718e'
KERNEL='b740056724369cde08d9711ca1309ed53dd2d3f2cc61099439684b09dda7ecad'
DTB='9e88c658767bf8c6e831c3425ec8fcd0d3ccb9a2f5af8389b7c34b5ce425c2f8'
CONFIG='f0019cacb156d33132eee02cefd72ea79a4da9538f09d03f9f8c2f16fc71dca0'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def replace(s,old,new):
 require(s.count(old)==1,'ambiguous source anchor');return s.replace(old,new,1)
def variant(etr):
 if etr:
  from atlas_r11_etr_build_pins import KERNEL as k, KERNEL_SIZE as n, CONFIG as c, OBSERVER as o
  return 'R11-CPU1-ETR-PREFLIGHT',k,n,c,o
 return 'R11-CPU1-RESET-PREFLIGHT',KERNEL,7371736,CONFIG,OBSERVER
def plan(src,kbuild,dtb,etr=False):
 profile,kpin,ksize,config,observer=variant(etr)
 raw=(src/'atlas-r10-boot-stage.json').read_bytes();require(sha(raw)==MANIFEST,'wrong R10 boot stage')
 m=json.loads(raw)
 for name,h in m['outputs'].items():require(sha((src/name).read_bytes())==h,'R10 boot source drift '+name)
 for name,h in EXACT.items():
  if name not in m['outputs']:require(sha((src/name).read_bytes())==h,'base drift '+name)
 r=json.loads((kbuild/'atlas16-r11-preflight-build.json').read_text())
 k=(kbuild/'arch/arm/boot/zImage').read_bytes();d=dtb.read_bytes()
 require(r['profile']==profile and r['observer_sha256']==observer and
   r['config_sha256']==config and r['zimage_sha256']==sha(k)==kpin and len(k)==r['zimage_size']==ksize
   and all(r[n] is False for n in ('lw_effect_caller_present','physical_access_allowed','boot_qualified')),
   'wrong isolated R11 kernel')
 require(sha(d)==DTB and len(d)==21040,'wrong exact R11 DTB')
 files={}
 name='common/atlas_isolated_boot_gate.c';gate=(src/name).read_text()
 for fname,addr,data in [('ISOLINUX.BIN','0x02000000',k),('ISOLINUX.DTB','0x03f00000',d)]:
  rows=re.findall(r'^    \{"ATLAS16/'+re.escape(fname)+r'".*$',gate,re.M);require(len(rows)==1,'pin row')
  pin='    {"ATLAS16/'+fname+'",'+addr+'UL,'+str(len(data))+'UL,{'+','.join('0x'+sha(data)[i:i+2] for i in range(0,64,2))+'}},'
  gate=replace(gate,rows[0],pin)
 files[name]=gate.encode()
 name='common/main.c';main=(src/name).read_text()
 main=replace(main,'u32 h0=readl(&sys->iswgrp_handoff[0])',
 '''u32 mpu_a=readl(&reset->mpu_mod_reset),mpu_b=readl(&reset->mpu_mod_reset);
    u32 stat=readl(&reset->status);
    u32 h0=readl(&sys->iswgrp_handoff[0])''')
 main=replace(main,'    (void)context;\n    printf("Atlas16 isolation readback:',
 '''    (void)context;
    printf("Atlas16 R11 U-Boot CPU1 reset=%08x/%08x status=%08x\\n",mpu_a,mpu_b,stat);
    if(mpu_a!=2u||mpu_b!=mpu_a)return -1;
    printf("Atlas16 isolation readback:''')
 main=replace(main,'len>8687568UL','len>'+str(len(k))+'UL')
 main=replace(main,'Atlas16 R10: pinned Linux/DTB','Atlas16 R11: pinned Linux/DTB')
 main=replace(main,'Atlas16 R10 isolated reset preflight','Atlas16 R11 isolated CPU1-reset preflight')
 files[name]=main.encode()
 name='arch/arm/mach-socfpga/spl.c';spl=(src/name).read_text()
 spl=replace(spl,'\tunsigned long reg;','''	unsigned long reg;
	const struct socfpga_reset_manager *r11_reset = (const void *)SOCFPGA_RSTMGR_ADDRESS;
	u32 cpu1_first = readl(&r11_reset->mpu_mod_reset);
	u32 cpu1_second = readl(&r11_reset->mpu_mod_reset);
	u32 reset_status_first = readl(&r11_reset->status);

	/* Cold CPU1 is already held. Do not attempt to reset an active CPU. */
	if (cpu1_first != 2u || cpu1_second != cpu1_first)
		hang();''')
 spl=replace(spl,'puts("Atlas16 SPL TRACE 01 CONSOLE READY\\n");','''puts("Atlas16 SPL TRACE 01 CONSOLE READY\\n");
	printf("Atlas16 R11 SPL CPU1 reset=%08x/%08x status=%08x\\n",
	       cpu1_first,cpu1_second,reset_status_first);
	if (readl(&r11_reset->mpu_mod_reset) != cpu1_first)
		hang();''')
 files[name]=spl.encode()
 rec={'profile':profile,'parent_stage_sha256':MANIFEST,'kernel_sha256':kpin,
 'kernel_size':len(k),'dtb_sha256':DTB,'dtb_size':len(d),
 'outputs':{n:sha(b) for n,b in files.items()},'physical_access_allowed':False,
 'fpga_bridge_release_allowed':False,'boot_qualified':False}
 return files,rec
def stage(src,kbuild,dtb,dst,etr=False):
 require(not dst.exists() and not dst.is_symlink(),'fresh clone required')
 files,r=plan(src,kbuild,dtb,etr)
 shutil.copytree(src,dst,copy_function=os.link,symlinks=True)
 for n,b in files.items():
  p=dst/n;fd,tmp=tempfile.mkstemp(dir=p.parent)
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,p.stat().st_mode & 0o777);os.replace(tmp,p)
  require(not os.path.samefile(src/n,p),'shared patched inode')
 (dst/'atlas-r11-boot-stage.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','kernel_build','dtb','dst'):p.add_argument(n,type=Path)
 p.add_argument("--etr",action="store_true");a=p.parse_args();print(json.dumps(stage(*vars(a).values()),indent=2,sort_keys=True))
