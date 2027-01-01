#!/usr/bin/env python3
"""Check exact target FAT32 read-only kernel ABI evidence without boot."""
import argparse
import hashlib
import tempfile
from pathlib import Path
from review_atlas_media_kernel_abi import verify_config,verify_symbols,review,verify_pins,CONFIG_REQUIRED,SYMBOLS

def refused(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('mutated evidence accepted')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('build',type=Path);a=p.parse_args()
    cfg=(a.build/'.config').read_text()
    verify_config(cfg)
    for symbol in CONFIG_REQUIRED:
        refused(lambda:verify_config(cfg.replace(symbol+'=y','# '+symbol+' is not set')))
    lines='\n'.join('  1: c0000000 12 FUNC GLOBAL DEFAULT 2 '+s for s in SYMBOLS)
    verify_symbols(lines)
    for symbol in SYMBOLS:
        refused(lambda:verify_symbols(lines.replace(' '+symbol+'\n',' absent\n').replace(' '+symbol+' ',' absent ') if not lines.endswith(' '+symbol) else lines[:-len(symbol)]+'absent'))
    refused(lambda:verify_symbols(lines+'\n'+lines.splitlines()[0]))
    with tempfile.TemporaryDirectory() as td:
        base=Path(td).resolve();root=base/'root';root.mkdir();f=root/'source'
        original=b'approved fixture';f.write_bytes(original)
        pins={'source':hashlib.sha256(original).hexdigest()}
        verify_pins(root,pins)
        f.write_bytes(b'changed');refused(lambda:verify_pins(root,pins))
        f.unlink();(base/'outside').write_bytes(original);f.symlink_to(base/'outside')
        refused(lambda:verify_pins(root,pins))
        f.unlink();refused(lambda:verify_pins(root,pins))
    result=review(a.source.resolve(),a.build.resolve())
    assert result['physical_hps_execution'] is False
    assert result['target_direct_read_path_present'] is True and result['target_direct_read_execution'] is False
    assert {'blkdev_direct_IO','blkdev_read_iter','generic_file_read_iter','filemap_write_and_wait_range'}.issubset(result['linked_symbols'])
    assert result['arm_eabi_syscalls']['umount2']==52 and {'sys_umount','path_umount'}.issubset(result['linked_symbols'])
    assert result['target_durable_write_abi_present'] is True and result['target_durable_write_execution'] is False
    assert {'sys_fsync','sys_syncfs','sys_flock','sys_renameat2','fat_file_fsync','vfat_rename','ext4_sync_file'}.issubset(result['linked_symbols'])
    assert {'CONFIG_EXT4_FS','CONFIG_JBD2','CONFIG_FS_MBCACHE','CONFIG_FILE_LOCKING'}.issubset(result['builtin_config'])
    print('PASS',len(CONFIG_REQUIRED)+len(SYMBOLS)+4,'mutated configuration/symbol checks and exact linked target ABI')
if __name__=='__main__':main()
