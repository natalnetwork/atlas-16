#!/usr/bin/env python3
"""R10 launch hook transform with a deliberately synthetic kernel record."""
import argparse,json,hashlib,tempfile
from pathlib import Path
from prepare_atlas_r10_uboot_boot import plan
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','early_stage','kernel_fixture','dtb'):p.add_argument(n,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);rec=d/'synthetic-build.json'
        r={'profile':'R10-RESET-PREFLIGHT','zimage_sha256':sha(a.kernel_fixture),'zimage_size':a.kernel_fixture.stat().st_size,
           'rbf_sha256':'49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d',
           'initramfs_sha256':'7c2c6af6198f2a252a484c698851a2fc516353c2067c9d87898132b1340ce64e',
           'lw_effect_caller_present':False,'physical_access_allowed':False,'boot_qualified':False}
        rec.write_text(json.dumps(r));files,m=plan(a.source,a.early_stage,a.kernel_fixture,rec,a.dtb)
        main=files['common/main.c'].decode();gate=files['common/atlas_isolated_boot_gate.c'].decode()
        assert main.index('atlas_r10_uboot_prepare_launch(1,1)')<main.index('return do_bootz')
        assert main.count('atlas_r10_uboot_prepare_launch(1,1)')==1
        assert 'if(atlas_r10_uboot_prepare_launch(1,1)||atlas_observe(context))return -1;' in main
        assert str(r['zimage_size'])+'UL' in gate
        assert m['physical_access_allowed'] is False and m['fpga_bridge_release_allowed'] is False
        checks=1
        for field,value in [('zimage_sha256','0'*64),('zimage_size',1),('lw_effect_caller_present',True),('physical_access_allowed',True)]:
            rec.write_text(json.dumps({**r,field:value}))
            try:plan(a.source,a.early_stage,a.kernel_fixture,rec,a.dtb)
            except ValueError:checks+=1
            else:raise AssertionError('accepted '+field)
        rec.write_text(json.dumps(r))
        dtb=d/'wrong.dtb';dtb.write_bytes(a.dtb.read_bytes()+b'X')
        try:plan(a.source,a.early_stage,a.kernel_fixture,rec,dtb)
        except ValueError:checks+=1
        else:raise AssertionError('changed DTB accepted')
        print('PASS R10 pinned launch transform',checks,'synthetic source/identity groups; no boot')
if __name__=='__main__':main()
