"""Exact Cortex-A9 and x86 parity with independent Python ADC1-v3 oracle."""
import argparse,hashlib,os,struct,subprocess,tempfile,zlib
from pathlib import Path
from test_atlas_office_projection_store import samples
from test_atlas_office_open_wire import request
from test_atlas_file_rpc import Ingress
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path)
    p.add_argument('--arm-root',type=Path,required=True);p.add_argument('--arm-crypto',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);a=p.parse_args()
    g=Ingress(1,2,77);data=bytearray();expected=bytearray()
    for pr,(_,img,state,payload,kind) in enumerate(samples((a.sheet,a.db,a.db2)),1):
        total=len(state);crc=zlib.crc32(state);data.extend(struct.pack('<BHHH',pr,total,len(img),len(payload))+img+payload)
        def response(phase,off,part,op):
            x=struct.pack('<4sBBHQIHBBIIIQIHHBB2xI60s',b'ADR1',3,op,0,g.boot,3,g.owner,phase,6,7,off+len(part),total,1,2,5,6,pr,len(part),crc,part.ljust(60,b'\0'))
            expected.extend(x+struct.pack('<I',zlib.crc32(x)))
        for off in range(0,total,60):
            data.extend(request(g,3,pr,7,5,6,total,off,6));part=state[off:off+60];response(2 if off+len(part)==total else 1,off,part,1)
        data.extend(request(g,3,pr,7,5,6,total,total,6,2,crc));response(3,total,b'',2);expected.extend(struct.pack('<BH',kind,total))
    root=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf';src=ROOT/'Software/tools'
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    files=[str(src/n) for n in ('atlas_document_capture.c','atlas_app_state_codec.c','atlas_office_open_wire.c')]+[str(ROOT/'Tools/test_atlas_office_open_cross.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm';subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
        subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
        h=subprocess.check_output([str(host)],input=data,timeout=60)
        q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],input=data,timeout=60)
        assert h==q==expected
        print('PASS exact x86/Cortex-A9/Python 18 ADC1 v3 replies + 3 typed delivery results, SHA256',hashlib.sha256(h).hexdigest())
if __name__=='__main__':main()
