#!/usr/bin/env python3
"""R10 preflight kernel stage: one read-only reset witness; no LW caller."""
import argparse,hashlib,json,os
from pathlib import Path
from build_atlas_protected_kernel_candidate import validate_stage
from prepare_atlas_protected_kernel import ROOT
D='drivers/fpga/atlas16/'
RESET='drivers/reset/reset-socfpga.c'
OBS=D+'atlas_hps_isolation_boot_observer.c'
BASE_PINS={
 RESET:'7da5cbb331937e7647fad02e80af6f6f11bb0df497af9362f9f487a1e241530d',
 OBS:'6dd3593dfaf3c66ca1b09e304e36a3a6ad07ce44a2c3d2e93eb058e74c006b10',
 D+'Kconfig':'f918fcdd0119a0fce8f7edf674ff15361c62ca210d7ff3415cf8eb5076e56529',
 D+'Makefile':'87de36e44a377f0921d70239593866b16f1647aa53b851d4942b480d8afc3886',
 D+'atlas_hps_bridge_owner.c':'2fbda995d9d076705340cce50f364f85a58e3b5143e9244503b7ce78b1946f90',
 D+'atlas_hps_bridge_owner.h':'a667c9c500a0bbce2687193b35ba7c8b82ac3fe791cc7b48849dca936f32d21b',
 D+'atlas_hps_socfpga_image.c':'62c8e515ede7c5d8af7a091e4c16a5defa130a10037fb2f216aee54690b6c4c4',
 D+'atlas_hps_socfpga_image.h':'f965d6611267950d0b1cbc8a5c9c46799fecb762e4dd8adee72c37367da3b386'}
BASE_MANIFEST='765bae3e1f680ee9002cc93d28762151cd6cbc5421ef2877e970dd1b06e1c7ab'
EXTRA=('atlas_hps_gp_epoch.c','atlas_hps_gp_epoch.h','atlas_hps_lw_diag.c','atlas_hps_lw_diag.h','atlas_hps_lw_diag_kernel.c','atlas_hps_lw_diag_kernel.h')
def digest(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def pinned(raw,name):
    require(digest(raw)==BASE_PINS[name],'R9 source drift '+name);return raw.decode('utf-8')
def replace(s,old,new):
    require(s.count(old)==1,'ambiguous patch');return s.replace(old,new,1)
def patch_reset(raw):
    s=pinned(raw,RESET)
    s=replace(s,'static int a10_reset_init(struct device_node *np)','''#ifdef CONFIG_ATLAS16_R10_RESET_OBSERVER
/* Exact existing Cyclone V reset-controller mapping; no separate
 * mapping or new control path. Never export an address to a caller. */
static struct reset_simple_data *atlas_r10_reset_data;
static unsigned atlas_r10_reset_matches;
int atlas_r10_reset_readback(u32 out[5])
{
	struct reset_simple_data *d = atlas_r10_reset_data;
	unsigned long flags;
	if (!out || !d || atlas_r10_reset_matches != 1)
		return -ENODEV;
	spin_lock_irqsave(&d->lock, flags);
	out[0] = readl(d->membase - 0x10);
	out[1] = readl(d->membase);
	out[2] = readl(d->membase + 4);
	out[3] = readl(d->membase + 8);
	out[4] = readl(d->membase + 12);
	spin_unlock_irqrestore(&d->lock, flags);
	return 0;
}
#endif

static int a10_reset_init(struct device_node *np)''')
    s=replace(s,'\tu32 reg_offset = 0x10;\n\n\tdata =', '''	u32 reg_offset = 0x10;
#ifdef CONFIG_ATLAS16_R10_RESET_OBSERVER
	atlas_r10_reset_matches++;
#endif

	data =''')
    s=replace(s,'\tif (ret)\n\t\tpr_err("unable to register device\\n");\n\n\treturn ret;', '''	if (ret)
		pr_err("unable to register device\\n");
#ifdef CONFIG_ATLAS16_R10_RESET_OBSERVER
	else if (res.start == 0xffd05000UL && size == 0x1000 && reg_offset == 0x10)
		atlas_r10_reset_data = data;
#endif

	return ret;''')
    return s.encode()
def patch_observer(raw):
    s=pinned(raw,OBS)
    s=replace(s,'static DECLARE_COMPLETION(observer_done);','''static DECLARE_COMPLETION(observer_done);
#ifdef CONFIG_ATLAS16_R10_RESET_OBSERVER
extern int atlas_r10_reset_readback(u32 out[5]);
static int r10_reset_check(const char *phase)
{
	u32 a[5], b[5]; unsigned i;
	struct device_node *n;
	const char *marker;
	bool ok;
	n=of_find_node_by_path("/chosen");
	if (!n) return -ENODEV;
	ok=!of_property_read_string(n,"atlas16,lw-control-diagnostic",&marker)&&
	   !strcmp(marker,"r10-lw-control-only-v1");
	of_node_put(n);
	if(!ok || IS_ENABLED(CONFIG_CORESIGHT) || IS_ENABLED(CONFIG_DEVMEM) ||
	   IS_ENABLED(CONFIG_UIO) || IS_ENABLED(CONFIG_MODULES) ||
	   IS_ENABLED(CONFIG_OF_OVERLAY) || IS_ENABLED(CONFIG_DEBUG_FS))return -EPERM;
	if(atlas_r10_reset_readback(a)||atlas_r10_reset_readback(b))return -EIO;
	pr_info("Atlas16 R10 read-only reset %s a=%08x/%08x/%08x/%08x/%08x b=%08x/%08x/%08x/%08x/%08x\\n",
		phase,a[0],a[1],a[2],a[3],a[4],b[0],b[1],b[2],b[3],b[4]);
	for(i=0;i<5;i++)if(a[i]!=b[i])return -EIO;
	/* This reports only raw HPS peripheral-reset evidence; bridge and
	 * FPGA DDR scope is independently checked by the existing observer.
	 * MPU/debug bits are logged, not inferred as no-alternate-master. */
	if((a[2]&0x1040001f)!=0x1040001f || (a[2]&0x20010140) ||
	   (a[3]&0xff)!=0xff || a[4]!=7)return -EIO;
	return 0;
}
#endif''')
    s=replace(s,'#ifdef CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER\n if(!rc)rc=observe_manager(&owner);', '''#ifdef CONFIG_ATLAS16_R10_RESET_OBSERVER
 if(!rc)rc=r10_reset_check("before-config");
#endif
#ifdef CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER
 if(!rc)rc=observe_manager(&owner);''')
    s=replace(s,' /* No R8 transition session was initialized. Release references only. */','''#ifdef CONFIG_ATLAS16_R10_RESET_OBSERVER
 if(!rc)rc=r10_reset_check("after-config");
#endif
 /* No R8 transition session was initialized. Release references only. */''')
    return s.encode()
def plan(src):
    require(digest((src/'atlas16-source-manifest.json').read_bytes())==BASE_MANIFEST,'not exact R9 source manifest')
    validate_stage(src)
    raw={name:(src/name).read_bytes() for name in BASE_PINS}
    for name,data in raw.items():pinned(data,name)
    outputs={RESET:patch_reset(raw[RESET]),OBS:patch_observer(raw[OBS])}
    outputs[D+'Kconfig']=raw[D+'Kconfig']+b'''
config ATLAS16_R10_RESET_OBSERVER
	bool "Atlas16 R10 isolated peripheral reset preflight"
	depends on ATLAS16_ISOLATED_GP_OBSERVER && ARCH_INTEL_SOCFPGA && RESET_SOCFPGA=y
	default n
	help
	  Read only the already-owned reset controller. No LW transition.

config ATLAS16_R10_LW_CONTROL_DIAG
	bool "Atlas16 R10 uncalled one-shot LW policy"
	depends on ATLAS16_R10_RESET_OBSERVER
	default n
	help
	  Build the diagnostic kernel adapter, with no effect caller.
'''
    outputs[D+'Makefile']=raw[D+'Makefile']+b'''
# R10 source-only ready for a separately qualified caller, never invoked
# by the read-only reset preflight observer.
atlas16_hps_transport-$(CONFIG_ATLAS16_R10_LW_CONTROL_DIAG) += atlas_hps_gp_epoch.o atlas_hps_lw_diag.o atlas_hps_lw_diag_kernel.o
CFLAGS_atlas_hps_gp_epoch.o += -std=gnu11
CFLAGS_atlas_hps_lw_diag.o += -std=gnu11
'''
    for name in BASE_PINS:
        if name not in outputs:
            outputs[name]=(ROOT/'Software/driver'/Path(name).name).read_bytes()
    for name in EXTRA:
        require(not (src/D/name).exists(),'unexpected R10 source')
        outputs[D+name]=(ROOT/'Software/driver/experimental'/name).read_bytes()
    rec={'profile':'ATLAS16-R10-RESET-PREFLIGHT-1','source_parent_manifest_sha256':BASE_MANIFEST,
         'base_pins':BASE_PINS,'outputs':{name:digest(data) for name,data in outputs.items()},
         'lw_effect_caller_present':False,'physical_access_allowed':False,'boot_qualified':False}
    return outputs,rec
def stage(src,clone):
    require(src.resolve()!=clone.resolve(),'must preserve R9 source')
    require(not (clone/'atlas16-r10-preflight-manifest.json').exists(),'R10 stage exists')
    a,rec=plan(src);b,other=plan(clone);require(a==b and rec==other,'clone mismatch')
    for name,data in a.items():
        dst=clone/name
        if dst.exists():require(not os.path.samefile(src/name,dst),'hard-linked clone source')
        dst.write_bytes(data)
    (clone/'atlas16-r10-preflight-manifest.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
    return rec
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('clone',type=Path);a=p.parse_args()
    print(json.dumps(stage(a.source,a.clone),indent=2,sort_keys=True))
