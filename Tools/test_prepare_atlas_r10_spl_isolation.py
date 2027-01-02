#!/usr/bin/env python3
"""Source-pinned R10 early peripheral isolation staging; file-only."""
import argparse,hashlib,json,shutil,tempfile
from pathlib import Path
from prepare_atlas_r10_spl_isolation import stage,SOURCE_PINS
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('config',type=Path)
    a=p.parse_args();source=a.source.resolve();config=a.config.resolve()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/'staged';rec=stage(source,config,out)
        assert rec['physical_access_allowed'] is False
        assert rec['held_non_mmc_master_mask']=='0x1000001f'
        assert set(rec['outputs'])=={'spl.c','reset_manager.c'}
        spl=(out/'spl.c').read_text();reset=(out/'reset_manager.c').read_text()
        assert 'case 0x4:' in spl and 'case 0x5:' in spl
        assert 'SOCFPGA_RESET(SDMMC), 0' in spl
        assert 'SOCFPGA_RESET(DMA), 0' not in spl
        assert all(x not in spl for x in ['return BOOT_DEVICE_RAM','return BOOT_DEVICE_NAND','return BOOT_DEVICE_SPI'])
        assert 'const u32 hold = 0x1000001f;' in reset
        assert 'writel(hold, &reset_manager_base->per_mod_reset);' in reset
        assert 'writel(0, &reset_manager_base->per_mod_reset);' not in reset
        assert rec['outputs']=={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in rec['outputs']}
        assert json.loads((out/'R10-SPL-ISOLATION.json').read_text())==rec
        assert all(hashlib.sha256((source/name).read_bytes()).hexdigest()==sha for name,sha in SOURCE_PINS.items())
        checks=1
        def reject(root,cfg,output):
            nonlocal checks
            try:stage(root,cfg,output)
            except (ValueError,AssertionError):checks+=1
            else:raise AssertionError('accepted altered input '+str(output))
        reject(source,config,out)
        copy=d/'copy';copy.mkdir()
        for name in SOURCE_PINS:
            path=copy/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,path)
        for i,name in enumerate(SOURCE_PINS):
            path=copy/name;data=path.read_bytes();path.write_bytes(data+b'\n/* changed */\n')
            reject(copy,config,d/f'mutant{i}');path.write_bytes(data)
        cfg=d/'changed.config';cfg.write_bytes(config.read_bytes().replace(b'# CONFIG_DMA is not set',b'CONFIG_DMA=y'))
        reject(copy,cfg,d/'dma-enabled')
        cfg.write_bytes(config.read_bytes()+b'\n# changed\n');reject(copy,cfg,d/'changed')
        print('PASS R10 pinned SPL isolation',checks,'source/config/overwrite groups')
        print(json.dumps(rec,sort_keys=True,indent=2))
if __name__=='__main__':main()
