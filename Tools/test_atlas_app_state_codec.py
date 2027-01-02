"""Physical-independent x86/ARM reference for exact native app state codecs."""
import argparse,random,struct,subprocess,tempfile,os
from pathlib import Path
from atlas_app import AppMachine,TEXT,START,KEY
from test_atx3_native_event import Native,assembled,ROOT
from atlas_basic_app import compile_app
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db

def cases():
    r,l=assembled()
    profiles=[('SHEET.BAS',False,sheet.snapshot,sheet.encode_sheet,1),
              ('DB.BAS',False,db.snapshot,db.encode_db,2),
              ('DB2.BAS',True,db.snapshot,db.encode_db,2)]
    out=[]
    def append(image,words,decoder,encoder,kind):
        raw=struct.pack('<'+'H'*len(words),*words)
        try:payload=encoder(decoder(image,tuple(words)))
        except (sheet.SheetError,db.DBError):payload=None
        out.append((image,raw,payload,kind))
    rng=random.Random(1605)
    for name,compact,decoder,encoder,kind in profiles:
        image=compile_app((ROOT/'Software/sdk'/name).read_text(),compact_bounds=True,compact_formatter=compact)
        a=AppMachine(image,TEXT);n=Native(r,l,image);n.event(START,TEXT,0,1,a)
        def snap():
            b=(8192,10304)[n.m.ram[166]]
            words=tuple(n.m.ram[b:b+64+n.m.mem]);assert words==a._locals+a.memory
            return words
        initial=snap();append(image,initial,decoder,encoder,kind)
        seq='E12\nNE7\nN=A+B\nPP=C+B\nE-3\n' if kind==1 else 'E-12\nNE34\nTR1\nE7\nNR2\nE8\n'
        for ch in seq:
            v=ord(ch);a.key(v);n.event(KEY,TEXT,v,1,a)
            if ch=='\n':
                committed=snap();append(image,committed,decoder,encoder,kind)
                if kind==1:
                    for j in range(9):
                        f=committed[64+15+j]
                        if f:
                            changed=list(committed);changed[64+15+j]=(-f)&65535
                            append(image,changed,decoder,encoder,kind)
                            if f>=32768:
                                altered=list(committed);altered[64+6+j]^=1
                                append(image,altered,decoder,encoder,kind)
                            break
                else:
                    for j in range(3):
                        if committed[64+12+j]==0:
                            changed=list(committed);changed[64+9+j]=1
                            append(image,changed,decoder,encoder,kind)
                            break
        current=snap()
        # Incorrect code fingerprints and truncation/layout corruption.
        wrong=image[:-1]+bytes((image[-1]^1,))
        append(wrong,current,decoder,encoder,kind)
        append(image[:-1],current,decoder,encoder,kind)
        append(image,current[:-1],decoder,encoder,kind)
        append(image,current+(0,),decoder,encoder,kind)
        for i in (64+6,64+7,64+12,64+15,len(current)-1):
            changed=list(current);changed[i]=0xffff
            append(image,changed,decoder,encoder,kind)
        # Generate independent semantic reference models, then materialize
        # synthetic coherent snapshots without claiming native derivation.
        for _ in range(300):
            w=list(initial)
            if kind==1:
                cells=tuple(sheet.Cell(literal=rng.randint(-999,999)) if rng.randrange(3)==0
                   else sheet.Cell(rng.randint(1,2),0,rng.randrange(9),rng.randrange(9)) for i in range(9))
                model=sheet.Sheet(cells)
                for i,(c,v) in enumerate(zip(cells,model.values)):
                    w[64+6+i]=(v if v is not None else rng.randrange(65536))&65535
                    w[64+15+i]=(c.kind if v is None else -c.kind)&65535
                    w[64+24+i]=c.left;w[64+33+i]=c.right
                assert decoder(image,tuple(w))==model
                append(image,w,decoder,encoder,kind)
                j=rng.randrange(9);w[64+15+j]=3;append(image,w,decoder,encoder,kind)
            else:
                parents=tuple(rng.choice((None,rng.randint(-999,999))) for _ in range(3))
                present=[i for i in range(1,4) if parents[i-1] is not None]
                children=tuple(None if not present or rng.randrange(2) else db.Child(rng.choice(present),rng.randint(-999,999)) for _ in range(3))
                model=db.Database(parents,children)
                for i,(p,c) in enumerate(zip(parents,children)):
                    w[64+6+i]=0 if p is None else p+1000
                    w[64+9+i]=0 if c is None else c.value&65535
                    w[64+12+i]=0 if c is None else c.parent
                assert decoder(image,tuple(w))==model
                append(image,w,decoder,encoder,kind)
                j=rng.randrange(3)
                for missing,p in enumerate(parents,1):
                    if p is None:
                        dangling=list(w);dangling[64+12+j]=missing;dangling[64+9+j]=0
                        append(image,dangling,decoder,encoder,kind)
                        break
                w[64+12+j]=4;append(image,w,decoder,encoder,kind)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--arm-root',type=Path);p.add_argument('--arm-crypto',type=Path);p.add_argument('--qemu',type=Path);args=p.parse_args()
    src=ROOT/'Software/tools';flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    sources=[str(src/'atlas_app_state_codec.c'),str(ROOT/'Tools/test_atlas_app_state_codec.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*sources,'-lcrypto','-o',str(host)],check=True)
        fixtures=cases()
        data=b''.join(struct.pack('<HH',len(i),len(s))+i+s for i,s,_,_ in fixtures)
        h=subprocess.check_output([str(host)],input=data,text=False,timeout=90)
        if args.arm_root:
            assert args.arm_crypto and args.qemu
            a=args.arm_root.resolve();crypto=args.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf';gcc=a/'bin/arm-linux-gnueabihf-gcc-14'
            env={**os.environ,'LD_LIBRARY_PATH':str(a/'lib/x86_64-linux-gnu')}
            subprocess.run([str(gcc),'--sysroot='+str(a.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,
                '-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*sources,
                '-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],env=env,check=True)
            q=subprocess.check_output([str(args.qemu.resolve()),'-cpu','cortex-a9','-L',str(a/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],input=data,timeout=90)
            assert h==q,'ARM vs host difference'
        lines=h.decode().splitlines();assert len(lines)==len(fixtures)
        count=0
        for row,(_,_,payload,kind) in zip(lines,fixtures):
            status,got_kind,length,zero,hexdata=row.split();status=int(status);got_kind=int(got_kind);length=int(length);zero=int(zero);result=bytes.fromhex(hexdata)
            assert zero==0 and len(result)==62
            if payload is None:assert status!=0 and got_kind==length==0 and result==bytes(62)
            else:
                assert status==0 and got_kind==kind and length==len(payload) and result==payload.ljust(62,b'\0')
                count+=1
        print('PASS',len(fixtures),'native/synthetic state cases;',count,'canonical outputs, remaining refused;', 'host/ARM identical' if args.arm_root else 'host only')
if __name__=='__main__':main()
