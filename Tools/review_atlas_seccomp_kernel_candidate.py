#!/usr/bin/env python3
"""Read-only proof of the separately linked protected seccomp kernel.
No boot, devices, programming, or production authorization."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from build_atlas_isolated_initramfs_kernel import verify_boot_sources,linked_review,compressed_review
from patch_atlas_isolated_init_fallback import review_object
from atlas_isolated_initramfs import verify_config as verify_isolated
from prepare_atlas_protected_kernel import verify_config,sha,regular,require
from build_atlas_protected_kernel_candidate import validate_stage
BASE_SHA='6539337fe6173f9264856ecf7cb8e31c40389d8287944e22784dc0bda4ee963e'
ARCHIVE_SHA='7c2c6af6198f2a252a484c698851a2fc516353c2067c9d87898132b1340ce64e'
DIFF={'CONFIG_SECCOMP':['n','y'],'CONFIG_SECCOMP_CACHE_DEBUG':[None,'n'],'CONFIG_SECCOMP_FILTER':[None,'y']}
SYMBOLS=('__secure_computing','sys_seccomp','atlas_kio_kernel_program','atlas_kio_chrdev_register','atlas_kio_core_init_profile','atlas_kio_platform_resources_validate_profile','atlas_continuity_arm_for_manager','atlas_target_hps_bridge_readback','atlas_target_f2s_bridge_readback','atlas_bridge_owner_snapshot')
def config_fields(s):
    out={}
    for l in s.splitlines():
        if l.startswith('CONFIG_'):
            k,v=l.split('=',1)
        elif l.startswith('# CONFIG_') and l.endswith(' is not set'):k,v=l[2:-11],'n'
        else:continue
        require(k not in out,'duplicate config option')
        out[k]=v
    return out
def exact_config_delta(base,candidate):
    require(hashlib.sha256(base.encode()).hexdigest()==BASE_SHA,'unknown prior candidate config')
    a,b=config_fields(base),config_fields(candidate)
    delta={k:[a.get(k),b.get(k)] for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}
    require(delta==DIFF and b.get('CONFIG_BPF_SYSCALL')=='n','unexpected config changes')
    return delta
def review(src,out,baseline):
    stage=validate_stage(src);pins=verify_boot_sources(src,True)
    cfg=regular(out/'.config').read_text();delta=exact_config_delta(regular(baseline).read_text(),cfg)
    verify_config(cfg,True);verify_isolated(cfg,'isolated-rootfs/atlas-isolated.cpio')
    archive=regular(out/'isolated-rootfs/atlas-isolated.cpio').read_bytes()
    require(hashlib.sha256(archive).hexdigest()==ARCHIVE_SHA,'unexpected prior embedded seed archive')
    require(regular(out/'usr/initramfs_inc_data').read_bytes()==archive,'Kbuild archive mismatch')
    elf=regular(out/'vmlinux');image=regular(out/'arch/arm/boot/zImage')
    linked=linked_review(elf,archive);compressed=compressed_review(out,archive)
    fallback=review_object(out/'init/main.o')
    info=subprocess.check_output(['readelf','-Ws',str(elf)],text=True)
    for symbol in SYMBOLS:
        matched=[l for l in info.splitlines() if re.search(r'\bFUNC\b.*\bGLOBAL\b.*\b'+re.escape(symbol)+r'\s*$',l)]
        require(len(matched)==1,'missing or ambiguous linked symbol '+symbol)
    return {'commit':stage['commit'],'config_sha256':sha(out/'.config'),'semantic_config_delta':delta,'vmlinux_sha256':sha(elf),'zimage_sha256':sha(image),'linked_initramfs_sha256':linked,'compressed_image':compressed,'compiled_init_fallback':fallback,'boot_source_pins':pins,'linked_symbols':list(SYMBOLS),'status':'protected_seccomp_kernel_linked_only','physical_access_allowed':False,'boot_qualified':False}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('baseline_config',type=Path);a=p.parse_args()
    print(json.dumps(review(a.source.resolve(),a.output.resolve(),a.baseline_config.resolve()),indent=2,sort_keys=True))
