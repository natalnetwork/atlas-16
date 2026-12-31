"""Test canonical archive and isolated ARM init image; no execution/device."""
from pathlib import Path
import argparse,hashlib,struct,tempfile,shutil,subprocess
from atlas_isolated_initramfs import build,archive,validate,verify_config,CMDLINE
from build_atlas_isolated_initramfs_kernel import read_window,verify_boot_sources,BOOT_SOURCE_PINS,linked_review,compressed_review
def reject(fn):
 try:fn()
 except (ValueError,OSError,subprocess.CalledProcessError):return
 raise AssertionError('unsafe variant accepted')
def independent_entries(raw,elf):
 off=0;seen=[]
 while True:
  header=raw[off:off+110];assert header[:6]==b'070701'
  ino,mode,uid,gid,nlink,mtime,fs,maj,minor,rmaj,rmin,n,check=[int(header[i:i+8],16) for i in range(6,110,8)]
  off+=110;name=raw[off:off+n-1].decode();assert raw[off+n-1]==0
  off=(off+n+3)&~3;payload=raw[off:off+fs];off=(off+fs+3)&~3
  if name=='TRAILER!!!':break
  assert mtime==maj==minor==check==0
  seen.append((name,mode,uid,gid,nlink,rmaj,rmin,fs))
  if name=='init':assert payload==elf
 assert seen==[('dev',0o40755,0,0,2,0,0,0),('dev/console',0o20600,0,0,1,5,1,0),('init',0o100500,0,0,1,0,0,len(elf))]
 assert not any(raw[off:])
def main():
 p=argparse.ArgumentParser();p.add_argument('--cross-prefix',required=True);p.add_argument('--kernel-source',type=Path);p.add_argument('--kernel-build',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);one=d/'one';two=d/'two';m=build(one,a.cross_prefix);n=build(two,a.cross_prefix)
  raw=(one/'atlas-isolated.cpio').read_bytes();elf=(one/'init').read_bytes()
  assert raw==(two/'atlas-isolated.cpio').read_bytes() and elf==(two/'init').read_bytes()
  assert raw==archive(elf) and m==n and m['archive_sha256']==hashlib.sha256(raw).hexdigest()
  assert len(raw) <= 8192 and len(elf) <= 8192
  assert read_window(elf,0x10000,32)==elf[4096:4128]
  reject(lambda:read_window(elf,0x10000,0x1000));reject(lambda:read_window(elf,0x8000,4));reject(lambda:read_window(elf[:52],0x10000,4))
  independent_entries(raw,elf)
  validate(raw,elf);assert not m['boot_qualified'] and not m['physical_access_allowed']
  for pos in (0,10,57,90,110,115,len(raw)-1):
   changed=bytearray(raw);changed[pos]^=1;reject(lambda:validate(bytes(changed),elf))
  reject(lambda:validate(raw+b'\0',elf));reject(lambda:validate(raw[:-1],elf))
  reject(lambda:validate(raw,elf[:-1]))
  changed=bytearray(elf);changed[18]=62;reject(lambda:archive(bytes(changed)))
  changed=bytearray(elf);changed[24:28]=b'\0'*4;reject(lambda:archive(bytes(changed)))
  code=elf.index(b'\x01\x00\xa0\xe3');changed=bytearray(elf);changed[code]^=1;reject(lambda:archive(bytes(changed)))
  changed=bytearray(elf);changed[52+24]=7;reject(lambda:archive(bytes(changed)))
  reject(lambda:build(one,a.cross_prefix))
  c='\n'.join(['CONFIG_DEFAULT_HOSTNAME="Atlas16"','CONFIG_BLK_DEV_INITRD=y','CONFIG_INITRAMFS_FORCE=y','CONFIG_CMDLINE_FORCE=y','CONFIG_INITRAMFS_SOURCE="isolated.cpio"','CONFIG_CMDLINE="'+CMDLINE+'"','CONFIG_INITRAMFS_COMPRESSION_NONE=y','# CONFIG_BOOT_CONFIG is not set','# CONFIG_DEVTMPFS_MOUNT is not set','# CONFIG_BINFMT_SCRIPT is not set'])+'\n'
  verify_config(c,'isolated.cpio')
  for old,new in (('CONFIG_DEFAULT_HOSTNAME="Atlas16"','CONFIG_DEFAULT_HOSTNAME="de10"'),('CONFIG_INITRAMFS_FORCE=y','# CONFIG_INITRAMFS_FORCE is not set'),('CONFIG_CMDLINE_FORCE=y','# CONFIG_CMDLINE_FORCE is not set'),('isolated.cpio','other.cpio'),(CMDLINE,'rdinit=/bin/sh'),('# CONFIG_BOOT_CONFIG is not set','CONFIG_BOOT_CONFIG=y'),('# CONFIG_DEVTMPFS_MOUNT is not set','CONFIG_DEVTMPFS_MOUNT=y'),('# CONFIG_BINFMT_SCRIPT is not set','CONFIG_BINFMT_SCRIPT=y')):
   reject(lambda:verify_config(c.replace(old,new),'isolated.cpio'))
  if a.kernel_source:
   assert verify_boot_sources(a.kernel_source)==BOOT_SOURCE_PINS
   src=d/'kernel'
   for name in BOOT_SOURCE_PINS:
    x=src/name;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes((a.kernel_source/name).read_bytes())
   verify_boot_sources(src)
   for name in BOOT_SOURCE_PINS:
    x=src/name;original=x.read_bytes();x.write_bytes(original+b'X')
    reject(lambda:verify_boot_sources(src));x.write_bytes(original)
   print('PASS eight pinned upstream source file mutations rejected')
  if a.kernel_build:
   b=a.kernel_build;review=compressed_review(b,raw)
   assert linked_review(b/'vmlinux',raw)==hashlib.sha256(raw).hexdigest()
   dest=d/'linked';boot=dest/'arch/arm/boot';(boot/'compressed').mkdir(parents=True)
   for name in ('Image','zImage','compressed/piggy_data'):
    shutil.copyfile(b/'arch/arm/boot'/name,boot/name)
   for name,offset in (('Image',review['archive_offset_in_image']),('zImage',review['payload_offset_in_zimage'])):
    path=boot/name;saved=path.read_bytes();m=bytearray(saved);m[offset]^=1;path.write_bytes(m)
    reject(lambda:compressed_review(dest,raw));path.write_bytes(saved)
   # Mutate trailer and mirror the changed payload in zImage, so both
   # uniqueness checks pass but the independent size check must fail.
   p=boot/'compressed/piggy_data';z=boot/'zImage';piggy=p.read_bytes();zs=z.read_bytes()
   changed=bytearray(piggy);changed[-1]^=1;p.write_bytes(changed);z.write_bytes(zs.replace(piggy,bytes(changed),1))
   reject(lambda:compressed_review(dest,raw));p.write_bytes(piggy);z.write_bytes(zs)
   # Actual ELF's read-back was verified above, then corrupt its only
   # embedded archive, not its symbol table.
   data=(b/'vmlinux').read_bytes();assert data.count(raw)==1;bad=dest/'vmlinux'
   changed=bytearray(data);changed[data.index(raw)]^=1;bad.write_bytes(changed)
   reject(lambda:linked_review(bad,raw))
   print('PASS four actual linked/compressed image defects rejected')
 print('PASS deterministic exact isolated ARM init/archive, 26 negative variants, no boot')
if __name__=='__main__':main()
