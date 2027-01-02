#!/usr/bin/env python3
"""Source-pinned diagnostic-only guard on ARM mapping paths, no bridge effects."""
import argparse,hashlib,json,os,re,shutil,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PINS={
 'arch/arm/mm/ioremap.c':'0f6c44d7ff841bb06a5a790c51547cfc6309cc03de8bc19b9586cce1106b1182',
 'arch/arm/mm/mmu.c':'5d8a955254900206f4f8a8c493863383959a1626fa49e90923fbed15582dc409',
 'mm/vmalloc.c':'4f3378a386f5f61932752a6a49b2934ad61fdfc3a54168dad4ff1070ae2aa925',
 'mm/memory.c':'7a7b1226748b53f3d4c6be68542e95fb5626e00048d2826f774baf773b2b5268',
 'mm/early_ioremap.c':'cbc65c9f0b31110ebb48f0d6c46782ae6209c6652dfe922cceff0b6ee2503c0f',
 'drivers/fpga/atlas16/Kconfig':'e5107787b0f5c52d39449abce65e475d681524c491a88f9e17f6b1e697b7c7f5'}
BASE_MANIFEST='2bd78d8bcd8d5654ca096f7e068b062bc823824347b0b6f70c6b45ff79d3aa3e'
HDR='include/linux/atlas_r12_map_guard.h'
SPAN='include/linux/atlas_r12_aperture_guard.h'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def replace(s,old,new):
 require(s.count(old)==1,'ambiguous source anchor '+old[:70]);return s.replace(old,new,1)
def header(s):
 m=re.search(r'^#include <linux/[^>]+>\n',s,re.M)
 require(m is not None,'missing Linux include')
 return s[:m.end()]+'#include <linux/atlas_r12_map_guard.h>\n'+s[m.end():]
def patch(src):
 files={}
 manifest=(src/'atlas16-r11-etr-manifest.json').read_bytes()
 require(sha(manifest)==BASE_MANIFEST,'wrong exact R11 ETR source')
 for name,h in json.loads(manifest)['outputs'].items():
  require(sha((src/name).read_bytes())==h,'R11 source drift '+name)
 raw={n:(src/n).read_bytes() for n in PINS}
 for n,h in PINS.items():require(sha(raw[n])==h,'mapping source drift '+n)
 name='arch/arm/mm/ioremap.c';s=header(raw[name].decode())
 s=replace(s,'int ioremap_page(unsigned long virt, unsigned long phys,','''#ifdef CONFIG_ATLAS16_R12_APERTURE_GUARD
/* Only an immutable diagnostic build enables this sticky admission guard.
 * It never maps an aperture, changes a bridge, or grants provider access. */
static bool atlas_r12_mapping_denied;
bool atlas_r12_map_span(u64 start, u64 size)
{
	if (atlas_r12_span_allowed(start, size))
		return true;
	WRITE_ONCE(atlas_r12_mapping_denied, true);
	return false;
}
bool atlas_r12_map_pfn(u64 pfn, u64 offset, u64 size)
{
	if (atlas_r12_pfn_allowed(pfn, offset, size))
		return true;
	WRITE_ONCE(atlas_r12_mapping_denied, true);
	return false;
}
bool atlas_r12_map_guard_clean(void)
{
	return !READ_ONCE(atlas_r12_mapping_denied);
}
#endif

int ioremap_page(unsigned long virt, unsigned long phys,''')
 s=replace(s,'phys_addr_t paddr = __pfn_to_phys(pfn);\n\n#ifndef CONFIG_ARM_LPAE',
 '''phys_addr_t paddr = __pfn_to_phys(pfn);

	if (!atlas_r12_map_pfn(pfn, offset, size))
		return NULL;
#ifndef CONFIG_ARM_LPAE''')
 files[name]=s.encode()
 name='arch/arm/mm/mmu.c';s=header(raw[name].decode())
 s=replace(s,'\tif (pgprot_val(prot))\n\t\tset_pte_at(NULL, vaddr, pte,',
 '''	if (pgprot_val(prot) && !atlas_r12_map_span(phys, PAGE_SIZE))
		return;
	if (pgprot_val(prot))
		set_pte_at(NULL, vaddr, pte,''')
 s=replace(s,'\ttype = &mem_types[md->type];\n\n#ifndef CONFIG_ARM_LPAE',
 '''	if (!atlas_r12_map_pfn(md->pfn, 0,
		(u64)md->length + (md->virtual & ~PAGE_MASK)))
		return;
	type = &mem_types[md->type];

#ifndef CONFIG_ARM_LPAE''')
 files[name]=s.encode()
 name='mm/vmalloc.c';s=header(raw[name].decode())
 s=replace(s,'\tmight_sleep();\n\tBUG_ON(addr >= end);\n\n\tstart = addr;',
 '''	might_sleep();
	BUG_ON(addr >= end);
	if (!atlas_r12_map_span(phys_addr, end - addr))
		return -EPERM;

	start = addr;''')
 files[name]=s.encode()
 name='mm/early_ioremap.c';s=header(raw[name].decode())
 s=replace(s,'\tWARN_ON(system_state >= SYSTEM_RUNNING);\n\n\tslot = -1;',
 '''	if (!atlas_r12_map_span(phys_addr, size))
		return NULL;
	WARN_ON(system_state >= SYSTEM_RUNNING);

	slot = -1;''')
 files[name]=s.encode()
 name='mm/memory.c';s=header(raw[name].decode())
 s=replace(s,'\tspinlock_t *ptl;\n\n\tpte = get_locked_pte(mm, addr, &ptl);\n\tif (!pte)\n\t\treturn VM_FAULT_OOM;',
 '''	spinlock_t *ptl;

	if (!atlas_r12_map_pfn(pfn_t_to_pfn(pfn), 0, PAGE_SIZE))
		return VM_FAULT_SIGBUS;
	pte = get_locked_pte(mm, addr, &ptl);
	if (!pte)
		return VM_FAULT_OOM;''')
 s=replace(s,'\tif (WARN_ON_ONCE(!PAGE_ALIGNED(addr)))\n\t\treturn -EINVAL;',
 '''	if (!atlas_r12_map_pfn(pfn, 0, size))
		return -EPERM;
	if (WARN_ON_ONCE(!PAGE_ALIGNED(addr)))
		return -EINVAL;''')
 files[name]=s.encode()
 name='drivers/fpga/atlas16/Kconfig'
 files[name]=raw[name]+b'''
config ATLAS16_R12_APERTURE_GUARD
	bool "Atlas16 R12 prohibit FPGA aperture mappings"
	depends on ATLAS16_R10_RESET_OBSERVER && ARM && MMU && !SMP
	depends on !DEVMEM && !MODULES && !UIO && !VFIO && !PCI
	default n
	help
	  Diagnostic-only sticky denial of HPS-to-FPGA aperture mappings.
	  No bridge release or provider authority follows from this option.
'''
 files[SPAN]=(ROOT/'Software/driver/experimental/atlas_r12_aperture_guard.h').read_bytes()
 files[HDR]=b'''/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ATLAS_R12_MAP_GUARD_H
#define ATLAS_R12_MAP_GUARD_H
#include <linux/types.h>
#ifdef CONFIG_ATLAS16_R12_APERTURE_GUARD
#include <linux/atlas_r12_aperture_guard.h>
bool atlas_r12_map_span(u64 start, u64 size);
bool atlas_r12_map_pfn(u64 pfn, u64 offset, u64 size);
bool atlas_r12_map_guard_clean(void);
#else
static inline bool atlas_r12_map_span(u64 start, u64 size) { return true; }
static inline bool atlas_r12_map_pfn(u64 pfn, u64 offset, u64 size) { return true; }
static inline bool atlas_r12_map_guard_clean(void) { return false; }
#endif
#endif
'''
 for n in (SPAN,HDR):require(not (src/n).exists(),'unexpected guard header')
 return files
def plan(src):
 files=patch(src)
 return files,{'profile':'R12-APERTURE-GUARD-SOURCE','parent_manifest_sha256':BASE_MANIFEST,'base_pins':PINS,
    'outputs':{n:sha(b) for n,b in files.items()},'physical_access_allowed':False,
    'runtime_no_aperture_qualified':False,'lw_effect_caller_present':False}
def stage(src,dst):
 require(not dst.exists() and not dst.is_symlink(),'fresh source clone required')
 files,r=plan(src);shutil.copytree(src,dst,copy_function=os.link,symlinks=True)
 for n,b in files.items():
  p=dst/n;fd,tmp=tempfile.mkstemp(dir=p.parent)
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,(p.stat().st_mode&0o777) if p.exists() else 0o644);os.replace(tmp,p)
  if (src/n).exists():require(not os.path.samefile(src/n,p),'shared patched inode')
 (dst/'atlas16-r12-aperture-manifest.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('dst',type=Path)
 a=p.parse_args();print(json.dumps(stage(*vars(a).values()),sort_keys=True,indent=2))
