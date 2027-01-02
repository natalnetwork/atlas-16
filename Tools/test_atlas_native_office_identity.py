"""Actual native split loader and read-only exact code proof for office apps."""
import argparse,hashlib,random,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,load_source,first_pass,second_pass
from atlas_native_office_identity import source,expected_image,PROFILES

def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',choices=tuple(PROFILES),required=True)
    p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--quick',action='store_true')
    p.add_argument('--mutation',choices=('drop-or','drop-and'));a=p.parse_args()
    image=expected_image(a.profile);words=struct.unpack('<'+'H'*(len(image)//2),image)
    proof,counts,groups=source(a.profile,a.mutation);assert len(counts)==len(words) and all(n in (1,2) for n in counts)
    asm=['@143','A=M','0;JMP']+load_source().splitlines()+proof.splitlines()+['(OFFICE_ID_DONE)','@OFFICE_ID_DONE','0;JMP']
    labels=first_pass(asm);symbols=labels.copy();rom=[int(w,2) for w in second_pass(asm,symbols)];assert labels==symbols
    # A nontrivial mixed-bit group necessarily needs both reductions.
    val,ix,_=next((v,ix,k) for v,ix,k in groups if v not in (0,65535) and k=='both')
    one=val&-val;zero=(~val)&65535;zero=zero&-zero
    vectors=[(-1,0,1),(ix[0],one,0),(ix[0],zero,0),(-2,0,0)]
    if a.mutation:vectors=[(ix[0],zero if a.mutation=='drop-or' else one,0)]+vectors
    rng=random.Random(1611);pos=list(range(len(words))) if not a.quick else sorted(rng.sample(range(len(words)),64))
    vectors += [(i,1,0) for i in pos]+[(i,0x8000,0) for i in (0,7,12,511,1023,1631,1632,len(words)-1)]
    if len(words)<2048:vectors.append((len(words),1,1))
    images=[(image,vectors)]+[(expected_image(v),[(-1,0,0)]) for v in PROFILES if v!=a.profile]
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        with (t/'vectors').open('w') as f:
            f.write(f'{len(images)} {len(words)}\n'+' '.join(map(str,counts))+'\n')
            for raw,cs in images:
                nw=len(raw)//2;f.write(f'{nw} {len(cs)}\n'+' '.join(f'{w:04x}' for w in struct.unpack('<'+'H'*nw,raw))+'\n')
                for offset,mask,ok in cs:f.write(f'{offset} {mask:04x} {ok}\n')
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_native_office_identity','-o',str(t/'tb'),str(hw/'hack_cpu.sv'),str(hw/'tb_native_office_identity.sv')],check=True)
        q=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vectors"}',f'+load_pc={labels["ATX3_LOAD"]}',f'+proof_pc={labels["OFFICE_ID"]}',f'+done={labels["OFFICE_ID_DONE"]}'],capture_output=True,text=True,timeout=700)
        print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
    print('PASS',a.profile,len(words),'code words',sum(len(cs) for _,cs in images),'identity cases;',labels['OFFICE_ID_DONE']-labels['OFFICE_ID'],'proof ROM words;',sum(counts),'exact code reads')
if __name__=='__main__':main()
