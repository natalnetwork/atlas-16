"""GFX2b strip oracle and actual synchronous CPU tests; no release linkage."""
import argparse,json,random,subprocess,tempfile,sys
from pathlib import Path
from atlas_writer_dirty import Frame,Receipt,plan,caret_words,NWORDS
ROOT=Path(__file__).resolve().parents[1]
def main(a):
    cap=a.capture; rng=random.Random(3478); cases=[]; groups=[]
    meta=json.loads((cap/'frames.json').read_text()); frames=[Frame.from_capture(x) for x in meta]
    def buf(i,k):
        b=(cap/f'{i}.{k}').read_bytes()
        return [int.from_bytes(b[j:j+2],'little') for j in range(0,len(b),2)]
    def add(t,f,rect,op,words=None,under=None,*,lease=1,quarantine=0,token=0,mode=0x8004,vs=0,irq=0,irq_status=0,busy=0,status=0,error=-1,selector_fault=0,actual_target=None):
        x,y,_,h=rect; before=[0xdead]*64
        if under is not None:before[:len(under)]=under
        after=before[:]; req=[]; banks=[]; base=(64 if t==0 else 128)*4096
        if status==0:
            masks=caret_words(rect)
            for i,(addr,m) in enumerate(masks.items()):
                old=words[addr] if words is not None else rng.randrange(65536)
                banks.append(addr//4096)
                if op!=1 or m!=65535:req.append((base+addr,0,old))
                if op!=1:after[i]=old&m
                if op!=0:
                    v=before[i] if op==1 else 0x1616&m
                    new=(old&~m)|v;req.append((base+addr,1,new))
                    if words is not None:words[addr]=new
        selectors=0 if status else 2+sum(a!=b for a,b in zip(banks,banks[1:]))
        if selector_fault:
            assert status==0 and error==-1 and selector_fault in (1,selectors)
            if selector_fault==1:
                req=[];after=before[:];selectors=2
            status=4
        sel=rng.randrange(16384)
        cases.append(((t,f,x&65535,y&65535,h&65535,op&65535,lease,quarantine,token,mode,vs,irq,irq_status,busy,status,sel,len(req),error,selectors,selector_fault,t if actual_target is None else actual_target),before,after,req))
        return after
    receipts=[Receipt.capture(f,i+1,1,buf(i,'paper')) for i,f in enumerate(frames)]
    for i in range(2,len(meta)):
        p=plan(receipts[i-2],receipts[i-1],frames[i],epoch=1,target_generation=i-1,front_generation=i,drained=True)
        if p is None:continue
        start=len(cases)
        word=buf(i-1,'back')
        if p:
            old=receipts[i-2]
            add(frames[i].target,frames[i-1].target,old.frame.rect,1,word,[v for _,_,v in old.underlay])
            saved=add(frames[i].target,frames[i-1].target,frames[i].rect,2,word)
            assert saved[:len(receipts[i].underlay)]==[v for _,_,v in receipts[i].underlay]
        assert word==buf(i,'front')
        groups.append((i,start,len(cases)))
    for t in (0,1):
        for x,y,h in ((0,0,1),(852,479,1),(851,479,1),(505,9,1),(505,9,32),(0,448,32),(1,448,32),(852,0,32),(1,0,17)):
            rect=(x,y,2,h);masks=caret_words(rect)
            for op in range(3):add(t,1-t,rect,op,under=[rng.randrange(65536)&m for m in masks.values()] if op==1 else None)
    for _ in range(64):
        h=rng.randint(1,32);rect=(rng.randint(0,852),rng.randint(0,480-h),2,h);t=rng.randrange(2);op=rng.randrange(3)
        add(t,1-t,rect,op,under=[rng.randrange(65536)&m for m in caret_words(rect).values()] if op==1 else None)
    for rect in ((-1,0,2,1),(853,0,2,1),(32767,0,2,1),(0,-1,2,1),(0,480,2,1),(0,479,2,2),(0,0,2,0),(0,0,2,33),(0,0,2,-1)):
        add(0,1,rect,0,status=1)
    for op in (-1,3,32767):add(0,1,(0,0,2,1),op,status=1)
    for t,f in ((0,0),(1,1),(2,0),(0,2),(65535,1)):add(t,f,(0,0,2,1),0,status=2)
    add(0,1,(0,0,2,1),0,status=2,actual_target=1)
    for kw in ({'lease':0},{'lease':2},{'quarantine':1},{'token':1},{'mode':0},{'mode':0x8006},{'irq':1},{'irq_status':1}):
        add(0,1,(0,0,2,1),0,status=2,**kw)
    for kw in ({'busy':1},{'vs':1}):add(0,1,(0,0,2,1),0,status=3,**kw)
    add(0,1,(1,0,2,2),1,under=[0x12,0x3400,0x56,0x7801],status=1)
    add(1,0,(505,9,2,1),2,selector_fault=1)
    add(1,0,(505,9,2,1),2,selector_fault=3)
    for err in (0,1,7,63,127):add(1,0,(505,9,2,32),2,error=err)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);asm=d/'strip.asm';sourcepath=ROOT/'Software/os/graphics_dirty_strip.asm'
        assert sourcepath.exists(),'GFX2b native strip routine not implemented'
        source=sourcepath.read_text();clip=(ROOT/'Software/os/graphics_native_clip.asm').read_text()
        output=d/'strip.hack';rom=d/'strip.hex'
        def assemble(s):
            asm.write_text('@DIRTY_STRIP\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+s+clip)
            subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(output)],check=True)
            rom.write_text(''.join(f'{int(x,2):04x}\n' for x in output.read_text().splitlines()))
        assemble(source)
        fixture=d/'cases';fixture.write_text(str(len(cases))+'\n'+''.join(' '.join(map(str,head))+'\n'+''.join(f'{x} {y}\n' for x,y in zip(bi,bo))+''.join(' '.join(map(str,r))+'\n' for r in req) for head,bi,bo,req in cases))
        exe=d/'obj'
        subprocess.run([str(a.verilator.resolve()),'--binary','--timing','-Wno-fatal','--top-module','tb_atlas_writer_dirty_strip','--Mdir',str(exe),'-j','2',*[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_writer_dirty_strip.sv')]],check=True,stdout=subprocess.DEVNULL,timeout=300)
        args=[str(exe/'Vtb_atlas_writer_dirty_strip'),f'+rom={rom}',f'+fixture={fixture}','+stop=2']
        run=subprocess.run(args,capture_output=True,text=True,timeout=180);print(run.stdout);print(run.stderr);run.check_returncode()
        records=[list(map(int,l.split()[1:])) for l in run.stdout.splitlines() if l.startswith('STRIP ')]
        assert len(records)==len(cases)
        baseline=json.loads((ROOT/'Spec/atlas_writer_dirty_word_rtl_v1.json').read_text())['groups']
        ledger=[]
        for (i,start,end),old in zip(groups,baseline):
            assert i==old['frame']
            vals=[sum(r[j] for r in records[start:end]) for j in range(1,7)]
            if end>start:
                assert vals[0]<old['clocks'] and vals[5]<old['selector_writes'],(i,vals,old)
            ledger.append(dict(frame=i,calls=end-start,clocks=vals[0],retires=vals[1],stall_clocks=vals[2],reads=vals[3],writes=vals[4],selector_writes=vals[5],old_word_clocks=old['clocks'],old_selector_writes=old['selector_writes']))
        report=dict(schema='atlas-writer-dirty-strip-rtl-v1',cases=len(cases),code_words=sum(bool(l.strip()) and not l.strip().startswith(('//','(')) for l in source.splitlines()),groups=ledger,max_clocks=max(r[1] for r in records),max_retires=max(r[2] for r in records))
        print(json.dumps(report,indent=2))
        if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
        if not a.measure:assert report==json.loads((ROOT/'Spec/atlas_writer_dirty_strip_rtl_v1.json').read_text())
        for old,new in (('@427\nD=A','@426\nD=A'),('@12018\nD=D&M\n@12013','@12018\nD=0\n@12013'),('@12004\nD=M-1','@12004\nD=M'),('@12008\nD=M\n@BANK_CTRL','@12008\nD=0\n@BANK_CTRL'),('@13721\nD=D-M','@13721\nD=0'),('(DS_DONE)\n@DS_RESTORE_SELECTOR','(DS_DONE)\n@12007\nM=0\n@DS_RESTORE_SELECTOR')):
            assert source.count(old)==1,old
            assemble(source.replace(old,new,1))
            bad=subprocess.run(args,capture_output=True,text=True,timeout=180)
            assert bad.returncode!=0 and 'case' in bad.stdout+bad.stderr,(old,bad.stdout,bad.stderr)
        print('PASS six native strip mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('capture',type=Path);p.add_argument('--verilator',type=Path,required=True);p.add_argument('--report',type=Path);p.add_argument('--measure',action='store_true');main(p.parse_args())
