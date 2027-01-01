#!/usr/bin/env python3
"""Build a separate, pinned ARM preflight userspace fragment.
No boot image, init, device nodes, autostart, physical access, or publish."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SOURCES=('atlas_hps_media_probe','atlas_vfat_preflight','atlas_vfat_clean_header','atlas_vfat_device_scope','atlas_vfat_mount','atlas_vfat_exchange','atlas_vfat_recovery_digest','atlas_vfat_release','atlas_vfat_offline_result','atlas_vfat_offline_runner')
# Exact approved checker/runtime files from individually verified native
# Debian packages; no use of libraries from an arbitrary target filesystem.
ARM_FILES={
 'usr/sbin/fsck.fat':('libexec/atlas/fsck.fat','f4439e6e63753374a60320f94ecc20c14e8802fa2e956e5fc844075380f428cb',0o555),
 'usr/lib/arm-linux-gnueabihf/ld-linux-armhf.so.3':('lib/ld-linux-armhf.so.3','91c054573d3755f9f53ca77145d5414b8198726dfc99ea92b5801f9c86812d00',0o555),
 'usr/lib/arm-linux-gnueabihf/libc.so.6':('lib/arm-linux-gnueabihf/libc.so.6','3fe25a98d1d6eb634832d23790c04f4881a9bdb98dca45b6d4bfb45738529ee7',0o444),
 'usr/lib/arm-linux-gnueabihf/libgcc_s.so.1':('lib/arm-linux-gnueabihf/libgcc_s.so.1','7e333a24be0ea9bd6298ec7c2ebde56ab7d1c0693762477d0e4e6999e06bba65',0o444),
 'usr/lib/arm-linux-gnueabihf/gconv/IBM850.so':('usr/lib/arm-linux-gnueabihf/gconv/IBM850.so','61fcf03e9a65bf0bd0430292973ab2a603baaecb9169880ce615a323a2e4086e',0o444),
 'usr/lib/arm-linux-gnueabihf/gconv/gconv-modules':('usr/lib/arm-linux-gnueabihf/gconv/gconv-modules','ca370833ebc1ec0283a3e6b66cea63d5b1d2e118272e963d2a25c891564aa89d',0o444),
 'usr/lib/arm-linux-gnueabihf/gconv/gconv-modules.cache':('usr/lib/arm-linux-gnueabihf/gconv/gconv-modules.cache','1146f0671b89de8a4ca16fa954c26dfbb5796f7b6e1c6fc46dea5152e4a5ba23',0o444)}
CROSS_FILES={
 'usr/lib/arm-linux-gnueabihf/libcrypto.so.3':('lib/arm-linux-gnueabihf/libcrypto.so.3','ed5ec91f9d492d867d653fdea471b1c9aa654227977630f116e5c14dc818ae7d',0o444),
 'usr/lib/arm-linux-gnueabihf/libz.so.1':('lib/arm-linux-gnueabihf/libz.so.1','3be252240c726af7af9a54e385e660c6302e0d31610231340fa0da118efa252b',0o444),
 'usr/lib/arm-linux-gnueabihf/libzstd.so.1':('lib/arm-linux-gnueabihf/libzstd.so.1','59b0710544dab42c5b21852747720dfcbedca5ccb9e4fb5b7c68f0f2e432e140',0o444)}
def sha(data):return hashlib.sha256(data).hexdigest()
def pinned(root,files):
    data={}
    for source,(dest,want,mode) in files.items():
        p=(root/source).resolve()
        if not p.is_relative_to(root) or not p.is_file():raise ValueError('unsafe runtime dependency '+source)
        b=p.read_bytes()
        if sha(b)!=want:raise ValueError('runtime dependency pin mismatch '+source)
        data[dest]=(b,mode)
    return data
def build(arm,cross,out):
    arm=arm.resolve();cross=cross.resolve()
    if out.exists() or out.is_symlink():raise ValueError('refusing existing fragment')
    data=pinned(arm,ARM_FILES)|pinned(cross,CROSS_FILES)
    out.mkdir();exe=out/'libexec/atlas/media-preflight';exe.parent.mkdir(parents=True)
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    cc=cross/'usr/bin/arm-linux-gnueabihf-gcc-14';tools=ROOT/'Software/tools'
    subprocess.run([str(x) for x in [cc,'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(cross),'-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',tools,'-I'+str(cross/'usr/include'),'-I'+str(cross/'usr/include/arm-linux-gnueabihf'),*[tools/(s+'.c') for s in SOURCES],'-L'+str(cross/'usr/lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(cross/'usr/lib/arm-linux-gnueabihf'),'-lcrypto','-o',exe]],env=env,check=True)
    symbols=subprocess.check_output(['readelf','-Ws',str(exe)],text=True)
    if 'atlas_vfat_staged_rw_' in symbols or 'atlas_vfat_attach_target_' in symbols:
        raise ValueError('read-only media probe must not link attach/RW candidate')
    exe.chmod(0o555)
    for name,(b,mode) in data.items():
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(mode)
    data['libexec/atlas/media-preflight']=(exe.read_bytes(),0o555)
    report={'status':'explicit_read_only_arm_media_probe_fragment','files':{name:{'sha256':sha(b),'bytes':len(b),'mode':oct(mode)} for name,(b,mode) in sorted(data.items())},'autostart':False,'initramfs_boot_image':False,'writable_media_release':False,'physical_hps_execution':False}
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('arm_checker_root',type=Path);p.add_argument('arm_toolchain_root',type=Path);p.add_argument('output_fragment',type=Path);a=p.parse_args()
    print(json.dumps(build(a.arm_checker_root,a.arm_toolchain_root,a.output_fragment),indent=2,sort_keys=True))
