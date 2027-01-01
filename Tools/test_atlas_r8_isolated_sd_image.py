#!/usr/bin/env python3
"""Validate actual offline SD image and refuse corrupted MBR/A2/firmware."""
import sys,tempfile
from pathlib import Path
from atlas_r8_isolated_sd_image import verify_structure,verify_sfp,manifest

def main(image,sfp):
    raw=image.read_bytes();b=sfp.read_bytes()
    r=verify_structure(raw,b)
    assert r['fat_lba']==2048 and r['a2_lba']==133120 and r['spl_copies']==4 and not r['programming_allowed']
    def expect_bad(data):
        try:verify_structure(data,b)
        except ValueError:return
        raise AssertionError('wrong media structure admitted')
    for at in (510,446+4,462+4,462+8,133120*512,133120*512+0x40000+64):
        changed=bytearray(raw);changed[at]^=1;expect_bad(bytes(changed))
    print('PASS exact offline SD partition structure and six mutations refused')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
