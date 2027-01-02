#!/usr/bin/env python3
"""Construct and check a regular-file SD diagnostic image; never write a device.
Contains only pinned isolated SPL/U-Boot, tiny Linux, and disabled-provider DTB.
"""
import argparse,hashlib,json,os,struct,subprocess,tempfile,zlib
from pathlib import Path
from build_atlas_document45_r8_pinned_boot import KERNEL_SHA,DTB_SHA,pin
from review_atlas_afsm_fit_evidence import require
SFP_SHA='d82beea154c8c4daccfe472e33eeaf092c709c684ca730e5b1f4d6544a499007'
SECTOR=512;FAT_LBA=2048;FAT_COUNT=131072;A2_LBA=FAT_LBA+FAT_COUNT;A2_COUNT=4096
BYTES=(A2_LBA+A2_COUNT)*SECTOR
TOOLS={'usr/bin/mtools':'0fcd90361bb5077f1289342f6e7713f98269847dbda25d6f1657018f42c53e85',
       'usr/sbin/mkfs.fat':'70319b905ad6e925111f81fc588dd8371775341c7f0aad21724bdd1ce46f63d2',
       'usr/sbin/fsck.fat':'8f185d04345bdb4bc68d23f87a6dc6575301fc89bbf6ae4a0047488c9428ec85'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def verify_sfp(b,sfp_pin=(459917,SFP_SHA)):
    require((len(b),sha(b))==sfp_pin and 262208<len(b)<=A2_COUNT*SECTOR,'not exact linked diagnostic SFP')
    require(all(b[i:i+65536]==b[:65536] for i in range(0,262144,65536)),'SPL redundancy differs')
    validation,version,flags,length,zero,checksum=struct.unpack_from('<IBBHHH',b,0x40)
    require(validation==0x31305341 and version==0 and flags==0 and zero==0 and 0<length*4<=65536 and sum(b[0x40:0x49])==checksum,'invalid Cyclone V SPL header')
    h=b[262144:262208];magic,hcrc,t,size,load,entry,dcrc,os_id,arch,typ,comp,name=struct.unpack('>7I4B32s',h)
    require(magic==0x27051956 and size==len(b)-262208 and arch==2 and typ==5 and comp==0,'legacy U-Boot image header')
    require(zlib.crc32(h[:4]+b'\0'*4+h[8:])&0xffffffff==hcrc and zlib.crc32(b[262208:])&0xffffffff==dcrc,'legacy image CRC mismatch')
    return dict(spl_copies=4,spl_bytes=65536,uboot_sector_in_a2=512,uboot_bytes=size)
def mbr():
    v=bytearray(SECTOR)
    def part(at,kind,lba,count):v[at:at+16]=struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',kind,b'\xfe\xff\xff',lba,count)
    part(446,0x0c,FAT_LBA,FAT_COUNT);part(462,0xa2,A2_LBA,A2_COUNT);v[510:512]=b'\x55\xaa'
    return bytes(v)
def verify_structure(raw,sfp,sfp_pin=(459917,SFP_SHA)):
    r=verify_sfp(sfp,sfp_pin)
    require(len(raw)==BYTES and raw[:SECTOR]==mbr(),'wrong MBR geometry or extra partition')
    require(not any(raw[SECTOR:FAT_LBA*SECTOR]),'unexpected pre-partition data')
    off=FAT_LBA*SECTOR;b=raw[off:off+SECTOR]
    require(b[510:512]==b'\x55\xaa' and struct.unpack_from('<H',b,11)==(SECTOR,) and b[16]==2 and struct.unpack_from('<I',b,28)==(FAT_LBA,) and struct.unpack_from('<I',b,32)==(FAT_COUNT,),'invalid FAT geometry')
    a=A2_LBA*SECTOR
    require(raw[a:a+len(sfp)]==sfp and not any(raw[a+len(sfp):]),'changed raw A2 firmware or trailing bytes')
    return dict(r,fat_lba=FAT_LBA,fat_sectors=FAT_COUNT,a2_lba=A2_LBA,a2_sectors=A2_COUNT,disk_bytes=BYTES,physical_access_allowed=False,programming_allowed=False)
def verify_tools(root):
    root=root.resolve(strict=True)
    for n,h in TOOLS.items():
        p=root/n;require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h,'wrong pinned media tool '+n)
    for n in ('mmd','mcopy','mdir'):
        require((root/'usr/bin'/n).resolve()==root/'usr/bin/mtools','unexpected mtools link')
    return root
def manifest(raw,sfp,kernel,dtb,sfp_pin=(459917,SFP_SHA)):
    return dict(verify_structure(raw,sfp,sfp_pin),status='offline_isolated_sd_image_only',sha256=sha(raw),sfp_sha256=sha(sfp),kernel_sha256=sha(kernel),dtb_sha256=sha(dtb),boot_qualified=False)
def create(sfp_path,kernel,dtb,toolroot,out,*,sfp_pin=(459917,SFP_SHA),kernel_pin=(7177968,KERNEL_SHA),dtb_pin=(20766,DTB_SHA)):
    pin(sfp_path,*sfp_pin);pin(kernel,*kernel_pin);pin(dtb,*dtb_pin)
    require(0<dtb_pin[0]<65536 and dtb.read_bytes()[:4]==bytes.fromhex("d00dfeed"),"invalid isolated DTB extent")
    require(0<kernel_pin[0]<0x1f00000,'kernel outside isolated load range')
    sfp=sfp_path.read_bytes();verify_sfp(sfp,sfp_pin)
    tools=verify_tools(toolroot)
    out=out.absolute();require(not out.exists() and not out.is_symlink() and not out.name.startswith('-') and out.parent.is_dir(),'refuse overwrite or invalid output path')
    with tempfile.TemporaryDirectory(prefix='atlas-r8-fat-') as td:
        d=Path(td);fat=d/'fat.img';cfg=d/'mtoolsrc';cfg.write_text('')
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(d),'MTOOLSRC':str(cfg)}
        def run(n,*args):
            p=tools/n
            return subprocess.run([str(p),*map(str,args)],cwd=d,env=env,check=True,timeout=120,capture_output=True,text=True)
        run('usr/sbin/mkfs.fat','-C','-F','32','-S','512','-s','1','-f','2','--invariant','-h',FAT_LBA,'-n','ATLAS16',fat,FAT_COUNT//2)
        run('usr/bin/mmd','-i',fat,'::/ATLAS16')
        run('usr/bin/mcopy','-i',fat,kernel.resolve(),'::/ATLAS16/ISOLINUX.BIN')
        run('usr/bin/mcopy','-i',fat,dtb.resolve(),'::/ATLAS16/ISOLINUX.DTB')
        volume=fat.read_bytes();require(len(volume)==FAT_COUNT*SECTOR,'FAT partition length')
        check=run('usr/sbin/fsck.fat','-n',fat)
        require(fat.read_bytes()==volume,'read-only FAT check changed volume')
        raw=mbr()+bytes((FAT_LBA-1)*SECTOR)+volume+sfp+bytes(A2_COUNT*SECTOR-len(sfp))
        r=manifest(raw,sfp,kernel.read_bytes(),dtb.read_bytes(),sfp_pin)
        # Independently read the FAT files back through the full disk image.
        # No loop device, filesystem mount or disk write.
        staged=d/'full.img';staged.write_bytes(raw)
        spec=str(staged)+'@@'+str(FAT_LBA*SECTOR)
        listing=run('usr/bin/mdir','-i',spec,'::/ATLAS16').stdout
        for n,p in [('ISOLINUX.BIN',kernel),('ISOLINUX.DTB',dtb)]:
            copy=d/n;run('usr/bin/mcopy','-i',spec,'::/ATLAS16/'+n,copy)
            require(copy.read_bytes()==p.read_bytes(),'full image FAT readback mismatch')
        require(staged.read_bytes()==raw and 'ISOLINUX' in listing,'unexpected readback change')
        r.update(fat_fsck_exit=check.returncode,fat_readback_exact=True)
        with out.open('xb') as f:f.write(raw)
    require(sha(out.read_bytes())==r['sha256'],'disk image readback')
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('sfp','kernel','dtb','toolroot','out'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(create(*vars(a).values()),indent=2,sort_keys=True))
