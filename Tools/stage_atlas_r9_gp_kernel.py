#!/usr/bin/env python3
"""Prepare source-only R9 kernel stage from reviewed R8 plus verified file-only evidence.
Archives every modified stage file before change; no hardware operations.
"""
import argparse,hashlib,json,re,shutil
from pathlib import Path
from prepare_atlas_protected_kernel import ROOT,require,sha,regular
from prepare_atlas_r9_gp_observer import patch_observer,patch_kconfig,patch_makefile,OLD_RBF
from patch_atlas_gp_target import OLD_PIN,HELPER,ANCHOR,make_patch
GP_FILES=('atlas_hps_gp_observer.c','atlas_hps_gp_observer.h','atlas_hps_gp_observer_kernel.c','atlas_hps_gp_observer_kernel.h')
SRC='drivers/fpga/socfpga.c';DRIVER='drivers/fpga/atlas16/';MANIFEST='atlas16-source-manifest.json'
def digest(b):return hashlib.sha256(b).hexdigest()
def check_evidence(rbf,e):
    require(e.get('status')=='r9-isolated-gp-candidate-file-only' and e.get('physical_access_allowed') is False and all(e.get(k) is True for k in ('timing_pass','gp_pass','qts_matches_r8')),'incomplete R9 qualification evidence')
    require(all(re.fullmatch('[0-9a-f]{64}',e.get(k,'')) and e[k]!='0'*64 for k in ('rbf_sha256','fit_evidence_sha256','assembly_evidence_sha256','source_manifest_sha256')),'missing exact evidence pins')
    n=e.get('rbf_size');h=e['rbf_sha256'];require(type(n) is int and 0<n<16*1024*1024 and n%4==0 and h!=OLD_RBF and regular(rbf).stat().st_size==n and sha(rbf)==h,'wrong R9 compressed stream');return n,h
def verify_gp_stage(src,m):
    gp=m['gp_observer'];n=gp.get('rbf_size');h=gp.get('rbf_sha256');require(m.get('config_done_poll') and gp.get('physical_access_allowed') is False and all(gp.get(k) is True for k in ('timing_pass','gp_pass','qts_matches_r8')),'not isolated GP stage')
    d=ROOT/'Software/driver';target=regular(src/SRC).read_bytes();require(target.count(HELPER+ANCHOR)==1,'GP helper missing or ambiguous');old=target.replace(HELPER+ANCHOR,ANCHOR,1);require(digest(old)==OLD_PIN and make_patch(old)==target,'target GP source drift')
    for name,expected in (('atlas_hps_isolation_boot_observer.c',patch_observer((d/'atlas_hps_isolation_boot_observer.c').read_bytes(),n,h)),('Kconfig',patch_kconfig((d/'Kconfig').read_bytes())),('Makefile',patch_makefile((d/'Makefile').read_bytes()))): require(regular(src/DRIVER/name).read_bytes()==expected,'GP source transform drift '+name)
    for name in GP_FILES:require(regular(src/DRIVER/name).read_bytes()==regular(d/'experimental'/name).read_bytes(),'GP companion drift '+name)
    require(all(re.fullmatch('[0-9a-f]{64}',gp.get(k,'')) for k in ('fit_evidence_sha256','assembly_evidence_sha256','source_manifest_sha256','evidence_sha256')),'missing stage evidence pin')
def stage(src,rbf,evidence,backup):
    from build_atlas_protected_kernel_candidate import validate_stage
    m=validate_stage(src);require(m.get('config_done_poll') and not m.get('gp_observer') and not backup.exists() and not backup.is_symlink(),'require exact old stage and new backup')
    e=json.loads(regular(evidence).read_text());n,h=check_evidence(rbf,e);d=ROOT/'Software/driver';old=regular(src/SRC).read_bytes();new=make_patch(old)
    outputs={SRC:new,DRIVER+'atlas_hps_isolation_boot_observer.c':patch_observer(regular(src/DRIVER/'atlas_hps_isolation_boot_observer.c').read_bytes(),n,h),DRIVER+'Kconfig':patch_kconfig(regular(src/DRIVER/'Kconfig').read_bytes()),DRIVER+'Makefile':patch_makefile(regular(src/DRIVER/'Makefile').read_bytes())}
    for name in GP_FILES:
        p=src/DRIVER/name;require(not p.exists() and not p.is_symlink(),'companion exists');outputs[DRIVER+name]=regular(d/'experimental'/name).read_bytes()
    backup.mkdir()
    for name in (MANIFEST,*outputs):
        p=src/name
        if p.exists():t=backup/name;t.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(regular(p),t);require(sha(t)==sha(p),'backup mismatch')
    for name,contents in outputs.items():
        p=src/name;p.write_bytes(contents)
        if name.startswith(DRIVER):m['files'][name[len(DRIVER):]]=digest(contents)
    patched=digest(new);m['bridge_patch']['patched_files'][SRC]=patched
    for k in ('manager_readback','first_config_state_wait','config_done_poll'):m[k]['patched_sha256']=patched
    m['gp_observer']={**e,'evidence_sha256':sha(evidence)};m['gp_observer']['physical_access_allowed']=False
    (src/MANIFEST).write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');require(validate_stage(src)==m,'new GP manifest invalid');return m
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','rbf','evidence','new_backup'):p.add_argument(n,type=Path)
    a=p.parse_args();v=stage(*vars(a).values());print(json.dumps(v['gp_observer'],indent=2))
