#!/usr/bin/env python3
"""Actual ARM read-only SDK host service over clocked Avalon/sector RTL."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
from package_atlas_native_boot_disk import content
from atlasfs import build_image
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware'
PIN='ebb108814826a43e98e0f4a53a97bc6eca4a485b0838c3bdabb761e42a9a1321'

def run(arm,iv,font,session=False):
 env=dict(os.environ,LD_LIBRARY_PATH=str(arm/'lib/x86_64-linux-gnu'));lib=iv/'lib/x86_64-linux-gnu/ivl';data=build_image(content(font));assert len(data)==27*512 and hashlib.sha256(data).hexdigest()==PIN
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);disk=d/'image';disk.write_bytes(data);rtl=d/'sector.vvp';host=d/'host'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2005-sv','-s','tb_sector_service_cosim','-o',str(rtl),'-DATLAS_TEST_AVALON_AGENT',str(HW/'hps_extended/atlas_hps_avalon_agent.sv'),*[str(HW/n) for n in ('atlas_sector_transport.sv','atlas_sector_mmio.sv','tb_sector_service_cosim.sv')]],check=True)
  src=[str(ROOT/p) for p in ('Tools/test_atlas_native_boot_sector_cosim.c','Software/tools/atlas_sector_service.c','Software/tools/atlas_disk_image.c','Software/tools/atlas_boot_disk.c','Software/tools/atlas_boot_sector_guard.c')]
  if session:src.append(str(ROOT/'Software/tools/atlas_boot_media_session.c'))
  subprocess.run([str(arm/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard','-std=c11','-O2','-Wall','-Wextra','-Werror',*(['-DATLAS_BOOT_MEDIA_SESSION_CASE'] if session else []),'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*src,'-L'+str(arm/'lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(arm/'lib/arm-linux-gnueabihf'),'-lcrypto','-o',str(host)],env=env,check=True)
  with (d/'host.log').open('w+') as log:
   v=subprocess.Popen([str(iv/'bin/vvp'),'-M',str(lib),str(rtl)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
   c=subprocess.Popen([str(arm/'bin/qemu-arm'),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(arm/'lib/arm-linux-gnueabihf'),str(host),str(disk),PIN],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,text=True,bufsize=1,env=env)
   try:
    for line in c.stdout:
     v.stdin.write(line);v.stdin.flush();reply=v.stdout.readline();assert reply.startswith('R '),reply
     c.stdin.write(reply[2:]);c.stdin.flush()
    rc=c.wait(timeout=10);v.stdin.close();vr=v.wait(timeout=10);log.seek(0);report=log.read();print(report,end='');assert rc==vr==0 and 'PASS all 27 sealed native SDK sectors' in report
    if session:assert 'PASS immutable media session retired without rearm' in report
    assert disk.read_bytes()==data
   finally:
    for proc in (c,v):
     if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--font',type=Path,default=ROOT.parent/'toolchain/fonts-bookworm/usr/share/fonts/truetype/freefont/FreeSans.ttf');p.add_argument('--session',action='store_true');a=p.parse_args();run(a.arm_root.resolve(),a.iverilog_root.resolve(),a.font.resolve(),a.session)
