"""Current pinned SDK Writer identity after actual native loader, real CPU.
No new production ROM/profile/authority allocation; exact code proof only.
"""
import argparse,hashlib,random,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,load_source,first_pass,second_pass
from atlas_edit_app import editor_image
from atlas_native_writer_identity import source,expected_image,PIN

def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--mutation',choices=('drop-and','drop-or'));p.add_argument('--quick',action='store_true');a=p.parse_args()
    image=expected_image();words=struct.unpack('<1480H',image);assert image==editor_image(writer=True,seeded=True,writer_fonts=True) and hashlib.sha256(image).hexdigest()==PIN
    proof,counts,groups=source(a.mutation)
    assert len(counts)==1480 and all(n in (1,2) for n in counts)
    # Make the actual banked loader use the same SYS32..46 upper limit
    # as the current DOS2aa candidate. No instruction validation shortcut.
    loader=load_source();old='(ATX3_CHECK_SYS)\n@2790\nD=M\n@ATX3_BAD\nD;JLT\n@32\nD=D-A\n@ATX3_BAD\nD;JLT\n@7\n';assert loader.count(old)==1;loader=loader.replace(old,old.replace('@7\n','@14\n'))
    asm=['@143','A=M','0;JMP']+loader.splitlines()+proof.splitlines()+['(WRITER_ID_DONE)','@WRITER_ID_DONE','0;JMP']
    labels=first_pass(asm);syms=labels.copy();rom=[int(w,2) for w in second_pass(asm,syms)];assert labels==syms
    # Target compressed group first so omitted OR/AND mutants fail fast.
    sample=next(i for v,ix,kind in groups if v==20 and kind=='both' for i in ix)
    cases=[(-1,0,1),(sample,1,0),(sample,4,0),(-2,0,0)]
    if a.mutation:cases=[(sample,1 if a.mutation=='drop-or' else 4,0)]+cases
    rng=random.Random(921)
    positions=list(range(1480)) if not a.quick else sorted(rng.sample(range(1480),40))
    cases +=[(i,1,0) for i in positions]+[(i,0x8000,0) for i in (0,7,12,74,512,1023,1479)]
    images=[(image,cases),(editor_image(writer=True,seeded=True),[(-1,0,0)]),(editor_image(writer=True),[(-1,0,0)])]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def wordshex(data):return ' '.join(f'{w:04x}' for w in data)+'\n'
        with (t/'vectors').open('w') as f:
            f.write(f'{len(images)}\n'+' '.join(map(str,counts))+'\n')
            for raw,cs in images:
                n=len(raw)//2;f.write(f'{n} {len(cs)}\n'+wordshex(struct.unpack(f'<{n}H',raw)))
                for offset,mask,ok in cs:f.write(f'{offset} {mask:04x} {ok}\n')
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_native_writer_identity','-o',str(t/'tb'),str(hw/'hack_cpu.sv'),str(hw/'tb_native_writer_identity.sv')],check=True)
        q=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vectors"}',f'+load_pc={labels["ATX3_LOAD"]}',f'+proof_pc={labels["WRITER_ID"]}',f'+done={labels["WRITER_ID_DONE"]}'],capture_output=True,text=True,timeout=420)
        print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
    print(f'PASS {sum(len(cs) for _,cs in images)} exact CPU cases, {labels["WRITER_ID_DONE"]-labels["WRITER_ID"]} proof words, {sum(counts)} fixed code reads')
if __name__=='__main__':main()
