"""Exact linked IR2 CPU tests of Calc record mapping and real hit routine."""
import argparse,json,random,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def oracle(row,scope):
    if scope not in ((3,1,0,0,0),(3,1,0,0,3)):return row[:]
    t,x,y,w,h,act,off,n=row
    xy=0<=x<432 and 0<=y<232
    ok=(t==36 and xy and 0<=n<=80 and x+32*n<=400 and y<=184 or
        t==38 and xy and 1<=w<=432 and 1<=h<=232 and x+w<=432 and y+h<=232 and act!=32767)
    return [t,x+204,y+104,w,h,act,off,n] if ok else [65535,*row[1:]]
def cases():
    seed=random.Random(0xAE52D)
    rows=[];good=[38,12,30,80,30,1,0,1]
    scopes=[(3,1,0,0,0),(0,1,0,0,0),(1,1,1,0,0),(2,1,2,0,0),(3,0,0,0,0),(3,1,0,1,0),(3,1,2,0,0),(3,1,0,0,2),(3,1,0,0,3)]
    samples=[good,[36,12,8,1,1,0,0,5],[36,12,110,1,1,0,0,1],[37,12,30,80,30,0,0,1],
       [38,431,231,1,1,2,0,0],[36,400,184,1,1,0,0,0],[36,16,184,1,1,0,0,12],
       [36,17,184,1,1,0,0,12],[36,0,185,1,1,0,0,0],[38,0,0,432,232,2,0,0]]
    for field in range(8):
        for v in (0,1,2,31,32,80,81,184,185,231,232,400,401,431,432,32767,32768,65535):
            q=good[:];q[field]=v;samples.append(q)
    for _ in range(200):
        t=seed.choice((36,37,38,39,65535))
        samples.append([t,seed.randrange(65536) if seed.randrange(4)==0 else seed.randrange(440),seed.randrange(240),seed.randrange(436),seed.randrange(236),seed.randrange(65536),seed.randrange(3504),seed.randrange(90)])
    for s in scopes:
        for q in samples:rows.append((s,q,oracle(q,s)))
    return rows

def hits():
    # Same copy record ABI as actual Calc. No fabricated user program.
    frame=[[36,12,8,1,1,0,0,5],[38,12,30,80,30,1,5,1],[38,100,30,80,30,2,6,1],[36,12,80,1,1,0,7,1],[36,12,110,1,1,0,8,1]]
    out=[]
    for s in ((3,1,0,0,0),(0,1,0,0,0),(3,1,0,1,0),(3,1,0,0,2)):
        for y in (0,29,30,44,59,60,83,84,99,100,133,134,148,163,164,335,336,479):
            for x in (0,11,12,31,91,92,99,100,179,180,215,216,236,295,296,303,304,383,384,613,614,635,636,853):
                action=0
                if s in ((3,1,0,0,0),(3,1,0,0,3)) and 614<=x<636 and 84<=y<100:action=32767
                else:
                    for q in frame:
                        r=oracle(q,s)
                        if r[0]==38 and r[1]<=x<r[1]+r[3] and r[2]<=y<r[2]+r[4]:action=r[5]
                out.append((s,x,y,0,action,0,frame))
    for field,value in ((0,37),(1,65535),(2,32768),(3,433),(4,233),(5,32767)):
        f=[q[:] for q in frame];f[1][field]=value
        out.append(((3,1,0,0,0),236,148,0,0,1,f))
    for b in (2,32768,65535):out.append(((3,1,0,0,0),236,148,b,0,1,frame))
    return out

def main(candidate,out):
    raw=(candidate/'instruction_store.rom16le').read_bytes();labels=json.loads((candidate/'labels.json').read_text())
    rows=cases();hitrows=hits()
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
        with (d/'cases').open('w') as f:
            f.write(f'{len(rows)} {len(hitrows)}\n')
            def line(vals):f.write(' '.join(f'{x:04x}' for x in vals)+'\n')
            for i,(s,q,r) in enumerate(rows):line([i%8,*s,*q,*r])
            for i,(s,x,y,bank,act,err,frame) in enumerate(hitrows):line([i%8,*s,x,y,bank,act,err,*[v for q in frame for v in q]])
        subprocess.run(cc+['-g2012','-s','tb_atlas_aes_calc_client','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_aes_calc_client.sv')],check=True)
        args={'entry':'AG_RECORD','hit':'APP_GUI_HIT_TEST','target':'KEY_POLL'}
        r=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"cases"}']+[f'+{k}={labels[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
        print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
        import re
        o=dict(zip(('records','hits','checks','retirements','logical_clocks','reads','selector_writes'),map(int,re.findall(r'\b\d+\b',next(x for x in r.stdout.splitlines() if x.startswith('PASS native Calc'))))))
        assert o['records']==len(rows) and o['hits']==len(hitrows)
        if out:out.write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();main(a.candidate,a.out)
