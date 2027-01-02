"""Independent AOI1 wire-vector parity, host and Cortex-A9 QEMU."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BOOT=0x1122334455667788;GEN=0xdeadbeef01234567;OWNER=0x7788
fields=dict(save=(0,1),seq=(1,16),serial=(17,32),bank=(49,1),mode=(50,8),profile=(58,8),owner=(66,16),generation=(82,64),boot=(146,64))
def main():
    p=argparse.ArgumentParser();p.add_argument('--arm-root',required=True,type=Path);p.add_argument('--qemu',required=True,type=Path);a=p.parse_args()
    data=bytearray();expected=[]
    def emit(prof,mode,bank,r,query=0,deny=False,result='OK',pad=0):
        v=sum(r[k]<<at for k,(at,n) in fields.items())|(pad<<210) if r else 0
        data.extend(bytes((prof,mode,bank,deny))+query.to_bytes(4,'little')+v.to_bytes(28,'little'))
        expected.append('OK '+' '.join(str(r[k])for k in ('boot','generation','serial','owner','seq','profile','mode','bank','save')) if result=='OK' else result)
    for pr in (1,2,3):
        for m in (1,2):
            for b in (0,1):
                for save in (0,1):
                    r=dict(save=save,seq=65535 if save else 0,serial=0xffffffff if save else 1,bank=b,mode=m,profile=pr,owner=OWNER,generation=GEN,boot=BOOT)
                    emit(pr,m,b,r,query=r['serial'])
    r=dict(save=1,seq=65535,serial=7,bank=1,mode=2,profile=1,owner=OWNER,generation=GEN,boot=BOOT)
    for k,v in [('serial',0),('bank',0),('mode',1),('profile',2),('owner',OWNER+1),('generation',GEN+1),('boot',BOOT+1)]:emit(1,2,1,r|{k:v},result='DENY')
    emit(1,2,1,r,query=8,result='DENY');emit(1,2,1,r,result='DENY',pad=1)
    emit(1,2,1,{},deny=True,result='NONE');emit(1,2,1,r,deny=True,result='DENY')
    root=a.arm_root.resolve();src=ROOT/'Software/tools';flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    files=[str(src/'atlas_native_office_intent_client.c'),str(ROOT/'Tools/test_atlas_native_office_intent_cross.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*files,'-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
        subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,*files,'-o',str(arm)],check=True,env=env)
        h=subprocess.check_output([str(host)],input=data,timeout=60);q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),str(arm)],input=data,timeout=60)
        assert h==q==('\n'.join(expected)+'\n').encode()
        print('PASS',len(expected),'Python/host/Cortex-A9 QEMU AOI1 vectors SHA256',hashlib.sha256(h).hexdigest())
if __name__=='__main__':main()
