#!/usr/bin/env python3
"""Read-only linked SoCFPGA kernel ABI audit, not a physical boot or release."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from review_atlas_seccomp_kernel_candidate import config_fields

CONFIG_REQUIRED=('CONFIG_BLOCK','CONFIG_SWAP','CONFIG_NAMESPACES','CONFIG_SECCOMP',
 'CONFIG_SECCOMP_FILTER','CONFIG_DEVTMPFS','CONFIG_PROC_FS','CONFIG_SYSFS','CONFIG_TMPFS',
 'CONFIG_FAT_FS','CONFIG_VFAT_FS','CONFIG_NLS_CODEPAGE_437','CONFIG_NLS_ASCII',
 'CONFIG_NLS_ISO8859_1','CONFIG_NLS_UTF8','CONFIG_MSDOS_PARTITION','CONFIG_EFI_PARTITION',
 'CONFIG_SCSI','CONFIG_BLK_DEV_SD','CONFIG_USB','CONFIG_USB_STORAGE','CONFIG_USB_DWC2','CONFIG_USB_DWC2_HOST',
 'CONFIG_EXT4_FS','CONFIG_JBD2','CONFIG_FS_MBCACHE','CONFIG_FILE_LOCKING')
SYMBOLS=('sys_fsopen','sys_fsconfig','sys_fsmount','sys_statx','sys_openat2','sys_pread64',
 'sys_seccomp','__secure_computing','fat_fill_super','vfat_fs_type','diskseq_show','blkdev_ioctl','devtmpfs_mount',
 'sys_fspick','sys_move_mount','sys_mount_setattr','fat_remount','fat_set_state',
 'blkdev_direct_IO','blkdev_read_iter','generic_file_read_iter','filemap_write_and_wait_range','sys_umount','path_umount',
 'sys_fsync','sys_syncfs','sys_flock','sys_renameat2','fat_file_fsync','vfat_rename','ext4_sync_file')
SOURCE_PINS={
'arch/arm/tools/syscall.tbl':'1d76d3aac29959f5ec881a93142157110812e12853952ce71bd7401eb388aeb5',
'include/uapi/linux/fs.h':'d8e38d0e1ce8eac4074d7b9fd0528e50437c53387d43fbd7c5267269fbd405dd',
'include/uapi/linux/mount.h':'04a173e3ed47c7768d2654db3c591cb00a8eade3a33ba09f61707b33e17a2e55',
'include/uapi/linux/stat.h':'f68727af2b26d4dd6c0bb23c827cf670d2721f047bf3f6fc5e62ad6c9171be14',
'block/ioctl.c':'f709e06b53c78431a36b49a9c0289825f93e4ac30f7b600eac8a4ce12eae9795',
'block/genhd.c':'64846f905235c5cb6e4eb750ea7710d854ca99f2bc9774e0bb1f52031bc6e829',
'fs/namespace.c':'f648e2b171c6dccf765cc79a111fd39385e00c24662088ffda1345fbaf7b47d1',
'fs/stat.c':'c44c35aa8c1e766e1187fda0ad5d3dfb9b0cc2218ead2c37f3af9f58bd88ffa3',
'fs/fsopen.c':'5ff8bcaf653e1d4e7dbe12781eec15a13e999a9502db0f52eb934236af548c49',
'fs/fat/inode.c':'fc31da19071e9a59b1cb902959e2a6f219a6f9d6b819be1fe6e8be408cc23dcf',
'block/fops.c':'8da79daabb57bb1f6affee123344b3028cd67764f5ad3e3845e8e7bda8118963',
'mm/filemap.c':'a4fa42ef4489d1b37ebccb247334520f39a08148eb256f579da79b70b24d6e2a',
'include/linux/fs.h':'9ef279aea6801acb2f72a981648ea143106b30fe37e558665116ea5c0c349944',
'arch/arm/include/uapi/asm/fcntl.h':'d34ec5bff46d4e98e9cf6c5629aeaa9bb8b05ac10c4e0289be7a3496bf53bf14',
'fs/fat/namei_vfat.c':'0f7e861f09d529b9a67fb4977ddef2d9512b49da918c3ab6b77fb0e99192531f',
'fs/fat/file.c':'71e0584a6cab829b5d935b16a4b0aa78f41da09e4c86b0a7532042fc6f9a6514',
'fs/ext4/fsync.c':'73461b283134b6c722bbff3577bb10f9958e6f2d908a1e76c8156b0e4a998895',
'fs/sync.c':'30411c45c9c00bb2347e391a186bddd02113f2d08b32597aa41d85b30c2687ad',
'fs/namei.c':'41299af667e0e308adf1fb2b7be365627df1646756e9e3369a3acd87ef88e82e',
'fs/locks.c':'9f51261e94e87458e892034dddf17347d547b83ef75c8d390f9e31d05b0ec544'}
BUILD_PINS={'.config':'7e5eb82144115875369edeb64666b9621b698c7c7dc5a23a125c3683447ca335',
'vmlinux':'055c606758994cc96d5403f1ad515bfd54a3bda54c138b1e5171367b2f246f7c',
'arch/arm/boot/zImage':'08e056cb934b3431c1f61eb415ffd856234f8b4fc17018a02191212aa2820010'}
SYSCALLS={'umount2':52,'fsync':118,'flock':143,'syncfs':373,'renameat2':382,'statx':397,'move_mount':429,'fsopen':430,'fsconfig':431,'fsmount':432,'fspick':433,'openat2':437,'mount_setattr':442}
def require(c,msg):
    if not c:raise ValueError(msg)
def verify_config(text):
    values=config_fields(text)
    for symbol in CONFIG_REQUIRED:require(values.get(symbol)=='y','missing built-in '+symbol)
def verify_symbols(text):
    for symbol in SYMBOLS:
        lines=[l for l in text.splitlines() if re.search(r'\b(?:FUNC|OBJECT)\b.*\b(?:GLOBAL|LOCAL)\b.*\b'+re.escape(symbol)+r'\s*$',l)]
        require(len(lines)==1 and ' UND ' not in lines[0],'missing or ambiguous linked '+symbol)
def verify_pins(root,pins):
    for name,want in pins.items():
        p=root/name
        require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root),'unsafe file '+name)
        with p.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        require(actual==want,'digest mismatch '+name)
def review(src,out):
    verify_pins(src,SOURCE_PINS);verify_pins(out,BUILD_PINS)
    verify_config((out/'.config').read_text())
    elf=out/'vmlinux'
    header=subprocess.check_output(['readelf','-h',str(elf)],text=True)
    require('ELF32' in header and re.search(r'Machine:\s+ARM\b',header) and 'little endian' in header,'wrong ELF ABI')
    verify_symbols(subprocess.check_output(['readelf','-Ws',str(elf)],text=True))
    table=(src/'arch/arm/tools/syscall.tbl').read_text()
    for name,number in SYSCALLS.items():
        symbol='sys_umount' if name=='umount2' else 'sys_'+name
        require(re.search(r'^'+str(number)+r'\s+common\s+'+name+r'\s+'+symbol+r'\s*$',table,re.M),'missing syscall '+name)
    require('BLKGETDISKSEQ' in (src/'include/uapi/linux/fs.h').read_text() and 'case BLKGETDISKSEQ:' in (src/'block/ioctl.c').read_text(),'missing disk generation ioctl')
    require('DEVICE_ATTR(diskseq, 0444, diskseq_show, NULL)' in (src/'block/genhd.c').read_text(),'missing disk generation sysfs')
    require('STATX_MNT_ID' in (src/'include/uapi/linux/stat.h').read_text() and 'STATX_MNT_ID' in (src/'fs/stat.c').read_text(),'missing mount identity')
    fat=(src/'fs/fat/inode.c').read_text()
    require('static void fat_set_state(' in fat and 'fat_set_state(sb, 1, 1);' in fat and 'sync_dirty_buffer(bh);' in fat,
        'target FAT remount/dirty witness source changed')
    blk=(src/'block/fops.c').read_text();mm=(src/'mm/filemap.c').read_text();fs=(src/'include/linux/fs.h').read_text();arm=(src/'arch/arm/include/uapi/asm/fcntl.h').read_text()
    require(re.search(r'^#define\s+O_DIRECT\s+0200000\b',arm,re.M) and 'file->f_flags & O_DIRECT' in fs and 'res |= IOCB_DIRECT;' in fs and
        'iocb->ki_flags & IOCB_DIRECT' in mm and 'filemap_write_and_wait_range(mapping,' in mm and 'mapping->a_ops->direct_IO(iocb, iter)' in mm and
        'ret = generic_file_read_iter(iocb, to);' in blk and '.direct_IO\t= blkdev_direct_IO,' in blk and
        'bio.bi_opf = REQ_OP_READ;' in blk and 'blk_status_to_errno(bio.bi_status)' in blk,
        'target aligned block direct-read path changed')
    vfat=(src/'fs/fat/namei_vfat.c').read_text();fatfile=(src/'fs/fat/file.c').read_text();ext4=(src/'fs/ext4/fsync.c').read_text();sync=(src/'fs/sync.c').read_text()
    require('if (flags & ~RENAME_NOREPLACE)' in vfat and 'fat_file_fsync(' in fatfile and 'blkdev_issue_flush(inode->i_sb->s_bdev)' in fatfile and
            'ext4_sync_file(' in ext4 and 'ext4_fsync_journal(inode' in ext4 and 'blkdev_issue_flush(inode->i_sb->s_bdev)' in ext4 and
            'SYSCALL_DEFINE1(syncfs' in sync and 'SYSCALL_DEFINE1(fsync' in sync and
            'SYSCALL_DEFINE5(renameat2' in (src/'fs/namei.c').read_text() and 'SYSCALL_DEFINE2(flock' in (src/'fs/locks.c').read_text(),
            'target durable write ABI source changed')
    return {'status':'exact_linked_target_fat32_read_only_abi_present','source_pins':SOURCE_PINS,'build_pins':BUILD_PINS,
            'builtin_config':list(CONFIG_REQUIRED),'linked_symbols':list(SYMBOLS),'arm_eabi_syscalls':SYSCALLS,
            'physical_hps_execution':False,'target_socfpga_kernel_execution':False,'writable_media_release':False,
            'rootfs':'existing minimal non-interactive init; media diagnostic is separate and not activated',
            'target_dirty_witness_required':True,'target_reconfiguration_execution':False,
            'target_direct_read_path_present':True,'target_direct_read_execution':False,
            'target_durable_write_abi_present':True,'target_durable_write_execution':False,
            'direct_read_boundary':'aligned single logical sector block device read; may wait/flush pending cache writeback; not physical power-cut durability'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('build',type=Path);a=p.parse_args()
    print(json.dumps(review(a.source.resolve(),a.build.resolve()),indent=2,sort_keys=True))
