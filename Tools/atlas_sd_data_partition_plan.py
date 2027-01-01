#!/usr/bin/env python3
"""Offline proposal: keep the exact R9 boot area and plan two further partitions.
Never writes a block device or formats a medium; CLI emits a JSON plan only.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_r8_isolated_sd_image import mbr,BYTES,FAT_LBA,FAT_COUNT,A2_LBA,A2_COUNT
BOOT_SHA='7209d1970adab5fb7bf99ffe75aac793fca545b276379a1398f51407280ed237'
ALIGN=2048
INTERNAL=8*1024**3//512
MIN_EXCHANGE=1024**3//512
def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def plan(boot,total_sectors,logical_sector_size):
    require(type(boot) is bytes and len(boot)==BYTES and sha(boot)==BOOT_SHA and boot[:512]==mbr(),'not exact verified R9 boot image')
    require(type(logical_sector_size) is int and logical_sector_size==512,'only exact 512-byte logical sectors')
    require(type(total_sectors) is int and 0<total_sectors<2**32,'invalid 32-bit MBR geometry')
    start=A2_LBA+A2_COUNT
    require(start%ALIGN==0 and INTERNAL%ALIGN==0,'unaligned boot boundary')
    exchange=start+INTERNAL;end=total_sectors//ALIGN*ALIGN
    require(exchange+MIN_EXCHANGE<=end,'insufficient space for candidate data layout')
    parts=[('boot-fat',0x0c,FAT_LBA,FAT_COUNT),('boot-a2',0xa2,A2_LBA,A2_COUNT),
           ('atlas-internal-ext4-proposed',0x83,start,INTERNAL),
           ('atlas-exchange-fat32-proposed',0x0c,exchange,end-exchange)]
    candidate=bytearray(boot[:512])
    for i,(_,kind,lba,count) in enumerate(parts[2:],2):
        require(candidate[446+16*i:462+16*i]==bytes(16),'non-empty partition slot')
        candidate[446+16*i:462+16*i]=struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',kind,b'\xfe\xff\xff',lba,count)
    require(candidate[:478]==boot[:478] and candidate[510:]==boot[510:512],'boot MBR data changed')
    prev=0
    for _,_,lba,count in parts:
        require(prev<=lba and lba%ALIGN==0 and count>0 and lba+count<=total_sectors,'overlap, invalid alignment or out-of-range partition')
        prev=lba+count
    report={'status':'offline_candidate_only','physical_access_allowed':False,'formatting_executed':False,
            'sector_size':512,'total_sectors':total_sectors,'boot_prefix_sha256':BOOT_SHA,'candidate_mbr_sha256':sha(candidate),
            'unallocated_tail_sectors':total_sectors-end,'partitions':[
                {'index':i+1,'role':name,'mbr_type':f'0x{kind:02x}','start_lba':lba,'sectors':count,'size_bytes':count*512}
                for i,(name,kind,lba,count) in enumerate(parts)]}
    return bytes(candidate),report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('verified_boot_image',type=Path);p.add_argument('--sectors',required=True,type=int);p.add_argument('--sector-size',required=True,type=int);a=p.parse_args()
    f=a.verified_boot_image;require(f.is_file() and not f.is_symlink() and f.stat().st_size==BYTES,'exact regular file only')
    _,r=plan(f.read_bytes(),a.sectors,a.sector_size);print(json.dumps(r,sort_keys=True,indent=2))
