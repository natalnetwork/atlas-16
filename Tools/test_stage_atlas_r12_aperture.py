#!/usr/bin/env python3
import argparse
from pathlib import Path
from stage_atlas_r12_aperture import plan
def main():
 p=argparse.ArgumentParser();p.add_argument('parent',type=Path);a=p.parse_args()
 files,r=plan(a.parent)
 checks={'arch/arm/mm/ioremap.c':'atlas_r12_map_pfn(pfn, offset, size)',
 'arch/arm/mm/mmu.c':'atlas_r12_map_pfn(md->pfn, 0,',
 'mm/vmalloc.c':'atlas_r12_map_span(phys_addr, end - addr)',
 'mm/early_ioremap.c':'atlas_r12_map_span(phys_addr, size)',
 'mm/memory.c':'atlas_r12_map_pfn(pfn, 0, size)'}
 for n,x in checks.items():assert files[n].decode().count(x)==1,n
 assert b'atlas_r12_map_span(phys, PAGE_SIZE)' in files['arch/arm/mm/mmu.c']
 assert b'atlas_r12_map_pfn(pfn_t_to_pfn(pfn), 0, PAGE_SIZE)' in files['mm/memory.c']
 assert b'WRITE_ONCE(atlas_r12_mapping_denied, true)' in files['arch/arm/mm/ioremap.c']
 assert r['physical_access_allowed'] is False and not r['runtime_no_aperture_qualified']
 print('PASS seven source-pinned ARM mapping guard insertion sites')
if __name__=='__main__':main()
