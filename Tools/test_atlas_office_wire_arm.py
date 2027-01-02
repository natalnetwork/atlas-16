"""Independent Python wire oracle vs C x86 and emulated Cortex-A9."""
import argparse,hashlib,os,struct,subprocess,tempfile,zlib
from pathlib import Path
from test_atlas_office_projection_store import samples
from test_atlas_office_wire import frame
from test_atlas_file_rpc import Ingress
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--native-streams',nargs=3,type=Path,required=True)
    p.add_argument('--arm-root',type=Path,required=True);p.add_argument('--arm-crypto',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);a=p.parse_args()
    g=Ingress(1,2,77);data=bytearray();expected=bytearray()
    for profile,((_,img,state,payload,kind),path) in enumerate(zip(samples((a.sheet,a.db,a.db2)),a.native_streams),1):
        raw=path.read_bytes();assert raw==img+state;total=len(raw);digest=hashlib.sha256(payload).digest()
        data.extend(struct.pack('<BH',profile,total))
        def response(phase,off,op):
            final=phase>=2
            x=struct.pack('<4sBBHQIHBBIIIQI32sHHBBB33s',b'ADR1',2,op,0,g.boot,3,g.owner,phase,6,7,off,total,1,2,
                          digest if final else bytes(32),5,6,profile,kind if final else 0,len(payload) if final else 0,bytes(33))
            expected.extend(x+struct.pack('<I',zlib.crc32(x)))
        for off in range(0,total,512):
            part=raw[off:off+512];data.extend(frame(g,3,7,6,total,off,5,6,profile,part))
            response(2 if off+len(part)==total else 1,off+len(part),1)
        data.extend(frame(g,3,7,6,total,total,5,6,profile,b'',2));response(3,total,2)
        expected.extend(bytes([kind,len(payload)])+digest+payload.ljust(62,b'\0'))
    root=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf';src=ROOT/'Software/tools'
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    files=[str(src/n) for n in ('atlas_document_capture.c','atlas_app_state_codec.c','atlas_app_state_capture.c','atlas_office_ingest.c','atlas_office_wire.c')]+[str(ROOT/'Tools/test_atlas_office_wire_cross.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
        subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,
            '-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
        h=subprocess.check_output([str(host)],input=data,timeout=60)
        q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],input=data,timeout=60)
        assert h==q==expected
        print('PASS exact host/Cortex-A9/Python 30 ADC1 v2 replies + 3 typed results; SHA256',hashlib.sha256(h).hexdigest())
if __name__=='__main__':main()
