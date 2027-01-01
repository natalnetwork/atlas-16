#!/usr/bin/env python3
"""Fix the observed empty driver-info table iteration in pinned U-Boot.
Old ll_entry_start/end zero-sized objects are distinct C objects but can
share a linked address. GCC14 removes the original loop's precheck.
Use opaque integer section boundaries and check before any dereference.
"""
import argparse,json,hashlib
from pathlib import Path
from prepare_atlas_isolated_uboot import replace_once
from review_atlas_uboot_source import require
P='drivers/core/lists.c';PIN='ace2ecfe13ddb3ad794bbf05dc4ce1cfecd865e7ad40ab2f1089970ee8301e87'
OLD='''\tstruct driver_info *info =
		ll_entry_start(struct driver_info, driver_info);
	const int n_ents = ll_entry_count(struct driver_info, driver_info);
	struct driver_info *entry;
	struct udevice *dev;
	int result = 0;
	int ret;

	for (entry = info; entry != info + n_ents; entry++) {
		ret = device_bind_by_name(parent, pre_reloc_only, entry, &dev);'''
NEW='''	uintptr_t pos = (uintptr_t)ll_entry_start(struct driver_info, driver_info);
	uintptr_t end = (uintptr_t)ll_entry_end(struct driver_info, driver_info);
	struct udevice *dev;
	int result = 0;
	int ret;

	/* Linker section sentinels may have the same address: the static
	 * driver_info list is then empty. Hide their C object identity from
	 * the optimizer, and compare integer addresses before dereferencing.
	 * This also rejects reversed or mis-sized sections. */
	asm volatile ("" : "+r"(pos), "+r"(end));
	if (end < pos || (end - pos) % sizeof(struct driver_info))
		return -EINVAL;
	for (; pos < end; pos += sizeof(struct driver_info)) {
		struct driver_info *entry = (struct driver_info *)pos;
		ret = device_bind_by_name(parent, pre_reloc_only, entry, &dev);'''
def sha(b):return hashlib.sha256(b).hexdigest()
def fix(source):
    source=source.resolve(strict=True);mfile=source/'atlas-pinned-boot-source.json';m=json.loads(mfile.read_text());require(m['status']=='pinned_r8_spl_init_trace_diagnostic_only','exact R4 staged source required')
    require(all(sha((source/p).read_bytes())==h for p,h in {**m['source_sha256'],P:PIN}.items()),'source drift')
    f=source/P;s=f.read_text();n=replace_once(s,OLD,NEW);require(replace_once(n,NEW,OLD)==s,'unrelated source drift');f.write_text(n)
    m['source_sha256'][P]=sha(f.read_bytes());m['status']='pinned_r8_empty_linker_list_fix_candidate';mfile.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(fix(a.source),indent=2,sort_keys=True))
