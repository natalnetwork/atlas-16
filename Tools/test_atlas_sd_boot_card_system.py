#!/usr/bin/env python3
"""Real generic Linux SDHC on isolated QEMU; synthetic MMC and virtio disks only."""
import argparse,errno,hashlib,lzma,os,stat,subprocess,tempfile
from pathlib import Path
from atlas_sd_data_partition_plan import plan
from test_atlas_internal_journal_system import REL,MODULE_PINS,LIB_PINS,sha
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('boot',type=Path);p.add_argument('--system',type=Path,required=True);p.add_argument('--cross',type=Path,required=True)
 p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_sd_boot_card.c');a=p.parse_args();q=a.system.resolve();c=a.cross.resolve()
 kernel=q/'boot'/('vmlinuz-'+REL);dtb=q/'usr/lib'/('linux-image-'+REL)/'vexpress-v2p-ca9.dtb'
 assert sha(kernel)=='1a5b58e752f586291644154ac97cfab4b9aa8236721b68c7fc675d15f746a66d'
 assert sha(dtb)=='cb35d197143510bcdadf022f925c23735c4e453f4aa7a207cfbc2b6fb99cb24d'
 assert sha(q/'usr/bin/qemu-system-arm')=='0dfd6c04c472cf2e6478092caf090a963a6e9ae354ffe39cfc309966430c093e'
 assert sha(c/'usr/bin/arm-linux-gnueabihf-gcc-14')=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
 assert a.boot.is_file() and not a.boot.is_symlink();boot=a.boot.read_bytes();sectors=16*1024**3//512;m,_=plan(boot,sectors,512)
 arm_lib=c/'usr/arm-linux-gnueabihf/lib';env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 base=ROOT/'Software/tools';sources=[ROOT/'Tools/atlas_sd_boot_card_system_fixture.c',a.source.resolve(),*[base/n for n in ('atlas_sd_layout_live.c','atlas_sd_layout.c','atlas_vfat_device_scope.c')]]
 with tempfile.TemporaryDirectory(prefix='atlas-mmc-layout-vm-') as td:
  d=Path(td);init=d/'init';ramfs=d/'ramfs.cpio'
  subprocess.run([str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','--sysroot='+str(c),'-ffunction-sections','-fdata-sections','-Wl,--gc-sections',*map(str,sources),'-o',str(init)],check=True,env=env)
  cp=bytearray();ino=0
  def add(name,mode,data=b'',major=0,minor=0):
   nonlocal ino
   ino+=1;nb=name.encode()+b'\0';fields=(ino,mode,0,0,1,0,len(data),0,0,major,minor,len(nb),0)
   cp.extend(b'070701'+''.join(f'{x:08x}' for x in fields).encode()+nb);cp.extend(b'\0'*(-len(cp)%4));cp.extend(data);cp.extend(b'\0'*(-len(cp)%4))
  for n in ('dev','proc','sys','lib','modules'):add(n,stat.S_IFDIR|0o755)
  add('dev/console',stat.S_IFCHR|0o600,major=5,minor=1);add('init',stat.S_IFREG|0o755,init.read_bytes());add('empty',stat.S_IFREG|0o600,bytes(512))
  pins=dict(MODULE_PINS,armmmci='abe4a4f892116c97bdcb94b678cfdcce89076197781143f29f271cd86d27de36')
  for n in ('armmmci','virtio_mmio','virtio_blk'):
   paths=list((q/'usr/lib/modules'/REL).rglob(n+'.ko.xz'));assert len(paths)==1 and sha(paths[0])==pins[n];add('modules/'+n+'.ko',stat.S_IFREG|0o644,lzma.decompress(paths[0].read_bytes()))
  for n in ('ld-linux-armhf.so.3','libc.so.6','libgcc_s.so.1'):
   assert sha(arm_lib/n)==LIB_PINS[n];add('lib/'+n,stat.S_IFREG|0o755,(arm_lib/n).read_bytes())
  add('TRAILER!!!',0);ramfs.write_bytes(cp)
  def image(name,mbr):
   f=d/name
   with f.open('xb') as fd:fd.write(mbr);fd.write(boot[512:]);fd.truncate(sectors*512)
   assert f.stat().st_blocks*512<100*1024**2
   return f
  v=image('virtio.img',m)
  vm_env=dict(os.environ,LD_LIBRARY_PATH=str(q/'usr/lib/x86_64-linux-gnu'))
  for bad in (False,True):
   expected=bytes([m[0]^1])+m[1:] if bad else m
   sd=image('bad.img' if bad else 'card.img',expected)
   cmd=[str(q/'usr/bin/qemu-system-arm'),'-L',str(q/'usr/share/qemu'),'-machine','vexpress-a9,accel=tcg,audiodev=audio0','-audiodev','none,id=audio0','-cpu','cortex-a9','-m','256','-smp','1','-nodefaults','-net','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',str(kernel),'-dtb',str(dtb),'-initrd',str(ramfs),'-append',f'console=ttyAMA0 rdinit=/init panic=-1 atlas_fixture_bad_mbr={int(bad)}',
         '-drive',f'if=sd,file={sd},format=raw,snapshot=on','-drive',f'if=none,id=vd0,file={v},format=raw,readonly=on','-device','virtio-blk-device,drive=vd0']
   r=subprocess.run(cmd,env=vm_env,capture_output=True,text=True,timeout=120)
   assert r.returncode==0 and 'ATLAS SD CARD VM PASS' in r.stdout and 'ATLAS SD CARD VM FAIL' not in r.stdout,(r.returncode,r.stdout[-6500:],r.stderr[-2000:])
   for line in r.stdout.splitlines():
    if line.startswith(('PASS actual','PASS wrong','PASS same','ATLAS SD CARD VM')):print(line)
   for f,mbr in ((sd,expected),(v,m)):
    with f.open('rb') as fd:
     assert fd.read(len(boot))==mbr+boot[512:]
     try:assert os.lseek(fd.fileno(),len(boot),os.SEEK_DATA)>=sectors*512
     except OSError as ex:assert ex.errno==errno.ENXIO
   print('PASS original synthetic image prefixes unchanged; no data partition extents')
if __name__=='__main__':main()
