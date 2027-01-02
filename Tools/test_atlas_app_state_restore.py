"""Independent Python typed file decoder + materialization oracle, actual C x86/A9."""
import argparse,random,struct,subprocess,tempfile,os
from pathlib import Path
from atlas_atx3_banked import ROOT
from atlas_native_office_identity import expected_image
from test_atlas_office_projection_store import samples
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db

def reference(profile,payload):
    if profile=='sheet':
        m=sheet.decode_sheet(payload); words=[0]*130
        for i,(cell,value) in enumerate(zip(m.cells,m.values)):
            if value is not None:words[70+i]=value&65535
            if cell.kind:
                words[79+i]=(cell.kind if value is None else -cell.kind)&65535
                words[88+i]=cell.left;words[97+i]=cell.right
        words[106:]=sheet.POOL
        assert sheet.snapshot(expected_image(profile),tuple(words))==m
        kind=1
    else:
        m=db.decode_db(payload);pool=db.POOL if profile=='db' else db.QUERY_POOL;words=[0]*(79+len(pool))
        for i,(p,c) in enumerate(zip(m.parents,m.children)):
            if p is not None:words[70+i]=p+1000
            if c is not None:words[73+i]=c.value&65535;words[76+i]=c.parent
        words[79:]=pool
        assert db.snapshot(expected_image(profile),tuple(words))==m
        kind=2
    return kind,struct.pack('<'+'H'*len(words),*words)

def cases(paths):
    rng=random.Random(1668);out=[]
    for profile,(_,img,state,actual,kind) in zip(('sheet','db','db2'),samples(paths)):
        def add(raw,image=img):
            try:result=reference(profile,raw) if image==img else None
            except (sheet.SheetError,db.DBError):result=None
            out.append((image,raw,result))
        add(actual);add(actual[:-1]);add(actual+b'\0');add(b'');add(actual,img[:-1]);add(actual,img[:-1]+bytes([img[-1]^1]))
        for i in range(len(actual)):
            for bit in range(8):
                bad=bytearray(actual);bad[i]^=1<<bit;add(bytes(bad))
        for _ in range(300):
            if kind==1:
                model=sheet.Sheet(tuple(sheet.Cell(literal=rng.randint(-999,999)) if rng.randrange(3)==0 else sheet.Cell(rng.randint(1,2),0,rng.randrange(9),rng.randrange(9)) for _ in range(9)))
                payload=sheet.encode_sheet(model)
            else:
                parents=tuple(rng.choice((None,rng.randint(-999,999))) for _ in range(3));present=[i for i in range(1,4) if parents[i-1] is not None]
                child=tuple(None if not present or rng.randrange(2) else db.Child(rng.choice(present),rng.randint(-999,999)) for _ in range(3))
                model=db.Database(parents,child);payload=db.encode_db(model)
            add(payload)
            bad=bytearray(payload);j=rng.randrange(len(bad));bad[j]=rng.randrange(256);add(bytes(bad))
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--arm-root',type=Path);p.add_argument('--arm-crypto',type=Path);p.add_argument('--qemu',type=Path);p.add_argument('--restore-dir',type=Path);a=p.parse_args()
    src=ROOT/'Software/tools';flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    sources=[os.environ.get('ATLAS_STATE_CODEC_SOURCE',str(src/'atlas_app_state_codec.c')),str(ROOT/'Tools/test_atlas_app_state_restore.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*sources,'-lcrypto','-o',str(host)],check=True)
        vectors=cases((a.sheet,a.db,a.db2));stream=b''.join(struct.pack('<HH',len(i),len(p))+i+p for i,p,_ in vectors)
        h=subprocess.check_output([str(host)],input=stream,timeout=90)
        if a.arm_root:
            assert a.arm_crypto and a.qemu
            root=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf'
            env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
            subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,
                '-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*sources,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],env=env,check=True)
            q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],input=stream,timeout=90)
            assert h==q
        lines=h.decode().splitlines();assert len(lines)==len(vectors)
        count=0;saved=set()
        named={expected_image(p):p for p in ('sheet','db','db2')}
        if a.restore_dir:a.restore_dir.mkdir()
        for line,(img,_,expected) in zip(lines,vectors):
            status,kind,length,data=line.split();status,kind,length=map(int,(status,kind,length));raw=bytes.fromhex(data)
            assert len(raw)==298
            if expected is None:assert status and kind==length==0 and not any(raw)
            else:
                k,words=expected;assert status==0 and kind==k and length==len(words) and raw==words.ljust(298,b'\0')
                if a.restore_dir and img in named and named[img] not in saved:
                    name=named[img];saved.add(name)
                    with (a.restore_dir/(name+'.state')).open('xb') as f:f.write(raw[:length])
                count+=1
        if a.restore_dir:assert saved==set(named.values())
        print('PASS',len(vectors),'typed import cases;',count,'canonical states,',len(vectors)-count,'refused;','host/ARM identical' if a.arm_root else 'host')
if __name__=='__main__':main()
