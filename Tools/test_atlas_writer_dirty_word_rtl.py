"""Actual native masked-word operation on the synchronous CPU/bridge/window."""
import argparse,json,random,subprocess,tempfile,sys
from pathlib import Path
from atlas_writer_dirty import Frame,Receipt,plan,replay,NWORDS
ROOT=Path(__file__).resolve().parents[1]
def main(a):
    cap=a.capture; rng=random.Random(854)
    meta=json.loads((cap/'frames.json').read_text())
    frames=[Frame.from_capture(x) for x in meta]
    def buf(i,k):
        b=(cap/f'{i}.{k}').read_bytes()
        return [int.from_bytes(b[j:j+2],'little') for j in range(0,len(b),2)]
    receipts=[Receipt.capture(f,i+1,1,buf(i,'paper')) for i,f in enumerate(frames)]
    rows=[];groups=[]
    def add(t,f,b,o,m,v,original,guard=1,cap=1,busy=0,quarantine=0,token=0,mode=0x8004,vs=0,irq=0,status=0):
        exp=(original&~m)|v if status==0 else original
        rows.append((t,f,b,o,m,v,guard,cap,busy,quarantine,token,mode,vs,irq,status,original,exp,(0x40000 if t==0 else 0x80000)+b*4096+o,int(status==0 and m!=65535),rng.randrange(16384)))
    for i in range(2,len(meta)):
        p=plan(receipts[i-2],receipts[i-1],frames[i],epoch=1,target_generation=i-1,front_generation=i,drained=True)
        if p is None:continue
        word=buf(i-1,'back');start=len(rows)
        for addr,m,v in p:
            b,o=divmod(addr,4096);add(frames[i].target,frames[i-1].target,b,o,m,v,word[addr]);word[addr]=(word[addr]&~m)|v
        assert word==buf(i,'front')
        groups.append((i,start,len(rows)))
    for t in (0,1):
        for addr in (0,4095,4096,NWORDS-1):
            for m in (255,65280,65535):
                add(t,1-t,*divmod(addr,4096),m,rng.randrange(65536)&m,rng.randrange(65536))
    for _ in range(60):
        m=rng.choice((255,65280,65535));t=rng.randrange(2)
        add(t,1-t,*divmod(rng.randrange(NWORDS),4096),m,rng.randrange(65536)&m,rng.randrange(65536))
    for t,f,b,o,m,v in [(0,1,51,0,255,1),(0,1,50,160,255,1),(0,1,65535,0,255,1),(0,1,0,4096,255,1),(0,1,0,65535,255,1),(0,1,0,0,0,0),(0,1,0,0,1,1),(0,1,0,0,255,256),(0,1,0,0,65280,1)]:
        add(t,f,b,o,m,v,0xabcd,status=1)
    for t,f in ((0,0),(1,1),(2,0),(0,2),(65535,1),(1,65535)):
        add(t,f,0,0,255,1,0xabcd,status=2)
    for kw in ({'guard':0},{'guard':2},{'cap':0,'mode':0},{'quarantine':1},{'token':1},{'mode':0x8000},{'mode':0x8006},{'irq':1}):
        add(0,1,0,0,255,1,0xabcd,status=2,**kw)
    for kw in ({'busy':1},{'vs':1}):add(0,1,0,0,255,1,0xabcd,status=3,**kw)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);asm=d/'word.asm';source=(ROOT/'Software/os/graphics_dirty_word.asm').read_text()
        asm.write_text('@DIRTY_WORD\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source)
        output=d/'word.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(output)],check=True)
        rom=d/'word.hex';rom.write_text(''.join(f'{int(x,2):04x}\n' for x in output.read_text().splitlines()))
        fixture=d/'cases';fixture.write_text(str(len(rows))+'\n'+''.join(' '.join(map(str,row))+'\n' for row in rows))
        exe=d/'obj'
        subprocess.run([str(a.verilator.resolve()),'--binary','--timing','-Wno-fatal','--top-module','tb_atlas_writer_dirty_word','--Mdir',str(exe),'-j','2',*[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_writer_dirty_word.sv')]],check=True,stdout=subprocess.DEVNULL,timeout=300)
        args=[str(exe/'Vtb_atlas_writer_dirty_word'),f'+rom={rom}',f'+fixture={fixture}','+stop=2']
        run=subprocess.run(args,capture_output=True,text=True,timeout=180);print(run.stdout);print(run.stderr);run.check_returncode()
        records=[list(map(int,l.split()[1:])) for l in run.stdout.splitlines() if l.startswith('WORD ')]
        assert len(records)==len(rows)
        assert max(r[1] for r in records)<=400 and max(r[2] for r in records)<=180
        assert max(r[3] for r in records)<=40
        # One helper at a time; sum for real candidate repair, excludes
        # receipt validation, underlay capture and PRESENT intentionally.
        measurements=[]
        for i,start,end in groups:
            totals=[sum(r[j] for r in records[start:end]) for j in range(1,7)]
            measurements.append(dict(frame=i,operations=end-start,clocks=totals[0],retires=totals[1],stall_clocks=totals[2],reads=totals[3],writes=totals[4],selector_writes=totals[5],baseline_full_functional_cycles=meta[i]['cycles'],baseline_full_blits=meta[i]['blits']))
        ledger=dict(schema='atlas-writer-dirty-word-rtl-v1',measurement='isolated actual synchronous CPU and bank adapter with delayed one-word backend; excludes receipt validation, staged capture, and PRESENT. Not comparable directly with full-render functional cycles.',cases=len(rows),code_words=len(output.read_text().splitlines())-4,groups=measurements)
        assert ledger==json.loads((ROOT/'Spec/atlas_writer_dirty_word_rtl_v1.json').read_text()),'fixed cycle ledger drift'
        if a.report:a.report.write_text(json.dumps(ledger,indent=2)+'\n')
        # Mutate only the helper, execute the same RTL and all original vectors.
        for old,new in [('@12004\nD=D&M','@12004\nD=0'),('@12005\nD=D|M','@12005\nD=M'),('@12000\nD=M\n@12001','@12000\nD=M\nD=D+1\n@12001'),('@160\nD=D-A','@161\nD=D-A')]:
            assert source.count(old)==1,old
            asm.write_text('@DIRTY_WORD\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source.replace(old,new,1))
            subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(output)],check=True)
            rom.write_text(''.join(f'{int(x,2):04x}\n' for x in output.read_text().splitlines()))
            bad=subprocess.run(args,capture_output=True,text=True,timeout=180)
            assert bad.returncode!=0 and 'case' in bad.stdout+bad.stderr,(old,bad.stdout,bad.stderr)
        print('PASS four native helper mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('capture',type=Path);p.add_argument('--verilator',type=Path,required=True);p.add_argument('--report',type=Path);main(p.parse_args())
