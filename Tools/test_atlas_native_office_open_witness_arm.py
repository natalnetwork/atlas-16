"""Independent packed AOW3 vectors, portable C host/Cortex-A9 QEMU decode."""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT

def main():
    p=argparse.ArgumentParser();p.add_argument('--arm-root',required=True,type=Path);p.add_argument('--arm-crypto',required=True,type=Path);p.add_argument('--qemu',required=True,type=Path);a=p.parse_args()
    data=bytearray();expected=[]
    fields={'state':(0,3),'delivery':(3,32),'scrub':(35,1),'exclusive':(36,1),'frozen':(37,1),'marker':(38,1),'count':(39,16),'off':(55,16),'total':(71,16),'freeze':(87,16),'session':(103,16),'profile':(119,8),'flags':(127,8),'scope':(135,3),'version':(138,32),'epoch':(170,32),'id':(202,32),'owner':(234,16),'lease':(250,64),'boot':(314,64)}
    fields={k:(start+32,n) for k,(start,n) in fields.items()};fields['crc']=(0,32)
    def record(profile,scope,mode,bank,off=0):
        total=(260,286,298)[profile-1];cap=scope==1;current=1-bank if scope==3 else bank
        return dict(state=3 if scope<3 else 0,delivery=103 if scope==3 else 0,scrub=int(scope==3),exclusive=int(scope in (1,2,4)),frozen=int(not cap),marker=int(scope in (1,2,4)),count=min(60,total-off) if cap else 0,off=off if cap else total,total=total,freeze=6,session=6,profile=profile,flags=mode+4*bank+8*current,scope=scope,version=9,epoch=7,id=103,owner=8,lease=2,boot=1,crc=0 if cap else 0xaf841d5e)
    def emit(profile,scope,r,ok=True,padding=0):
        v=sum(r[k]<<start for k,(start,n) in fields.items())|(padding<<410);data.extend(bytes((profile,scope))+v.to_bytes(52,'little'))
        expected.append('OK '+' '.join(str(x) for x in (r['scope'],profile,r['flags']&3,(r['flags']>>2)&1,(r['flags']>>3)&1,r['version'],r['off'],r['total'],r['count'],r['session'],r['freeze'],r['epoch'],r['marker'],r['frozen'],r['exclusive'],r['scrub'],r['crc'])) if ok else 'DENY')
    for profile in range(1,4):
        for scope in range(1,5):
            for mode,bank in ((1,0),(2,1)):emit(profile,scope,record(profile,scope,mode,bank))
        emit(profile,1,record(profile,1,2,0,240))
    base=record(1,1,1,0)
    for k,v in [('state',0),('delivery',1),('scrub',1),('exclusive',0),('frozen',1),('marker',0),('count',61),('off',1),('total',286),('freeze',32768),('session',0),('profile',2),('flags',3),('scope',7),('version',0),('epoch',8),('id',102),('owner',9),('lease',3),('boot',2),('crc',1)]:emit(1,1,base|{k:v},False)
    emit(1,1,base,False,1)
    root=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf';src=ROOT/'Software/tools'
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    files=[str(src/n) for n in ('atlas_document_capture.c','atlas_native_office_open_witness_client.c')]+[str(ROOT/'Tools/test_atlas_native_office_open_witness_cross.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm';subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
        subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
        h=subprocess.check_output([str(host)],input=data,timeout=60);q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],input=data,timeout=60)
        assert h==q==('\n'.join(expected)+'\n').encode()
        print('PASS',len(expected),'exact Python/host/Cortex-A9 QEMU AOW3 observations; SHA256',hashlib.sha256(h).hexdigest())
if __name__=='__main__':main()
