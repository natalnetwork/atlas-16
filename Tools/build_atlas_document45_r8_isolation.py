#!/usr/bin/env python3
"""Rebuild deliberately isolated ARM SPL/U-Boot from exact generated R8 QTS.
No device or media access. The resulting candidate halts, never loads Linux.
"""
import argparse,json,subprocess
from pathlib import Path
from prepare_atlas_isolated_uboot import prepare,validate,PATCHED
from build_atlas_isolated_uboot_candidate import environment,verify
from atlas_document45_r8_qts import review_qts,normalize,read_qts,sha,require

def build(archive,generated,output,arm_root,host_root):
    output=output.absolute();require(not output.exists() and not output.is_symlink(),'refuse overwrite')
    output.mkdir();source=output/'source';dest=output/'build'
    prepare(archive,source);qts=source/'board/terasic/de10-nano/qts'
    old=read_qts(qts);new=read_qts(generated);meta=review_qts(old,new)
    for n,b in new.items():(qts/n).write_bytes(normalize(b))
    require({n:sha((qts/n).read_bytes()) for n in new}==meta['normalized_qts_sha256'] and validate(source),'exact generated QTS/source gate failed')
    manifest=json.loads((source/'atlas-isolation-source.json').read_text())
    manifest['patched_sha256']={p:sha((source/p).read_bytes()) for p in PATCHED};manifest['r8_qts']=meta
    (source/'atlas-isolation-source.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    e=environment(arm_root,host_root);e['SOURCE_DATE_EPOCH']='1798675200'
    settings=['CROSS_COMPILE=arm-linux-gnueabihf-','CC=arm-linux-gnueabihf-gcc-14 -mfloat-abi=soft']
    with (output/'configure.log').open('w') as log:
        subprocess.run(['make',f'O={dest}',*settings,'Atlas16_isolation_defconfig'],cwd=source,env=e,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
    with (output/'build.log').open('w') as log:
        subprocess.run(['make',f'O={dest}',*settings,'KCFLAGS=-fcommon','HOSTCFLAGS=-O2 -fcommon','-j4','all'],cwd=source,env=e,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
    r=verify(source,dest,arm_root);r.update(exact_generated_qts_source_review=True,qts=meta)
    (output/'build-evidence.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('archive','generated','output','arm_root','host_root'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(build(*vars(a).values()),sort_keys=True,indent=2))
