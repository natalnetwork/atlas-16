"""Native CPU slice of an actual loaded executable and frozen RTL projection.
Isolated fixture: no production gate or transport, no guest slice authority.
"""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,load_source,first_pass,second_pass
from atlas_native_office_identity import PROFILES,expected_image

def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--dump',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    from atlas_native_office_slice import source
    raw=expected_image(a.profile);n=len(raw)//2
    state=tuple(int(v,16) for v in a.dump.read_text().splitlines()[-1].split())
    size=64+struct.unpack_from('<H',raw,16)[0];assert len(state)==512 and not any(state[:70]+state[size:])
    code=struct.unpack('<'+'H'*n,raw);stream=code+state[:size]
    offsets=sorted(set(range(0,len(stream),256))|{1629,1631,1632,n-1,n,n+69,n+70,len(stream)-1,len(stream),32767,32768,65535})
    asm=['@143','A=M','0;JMP']+load_source().splitlines()+source(a.profile).splitlines()+['(SLICE_DONE)','@SLICE_DONE','0;JMP']
    labels=first_pass(asm);sym=labels.copy();rom=[int(v,2) for v in second_pass(asm,sym)];assert sym==labels
    with tempfile.TemporaryDirectory() as d:
        t=Path(d);(t/'rom').write_text(''.join(f'{v:04x}\n' for v in rom+[0]*(32768-len(rom))))
        def hw(v):return ' '.join(f'{w:04x}' for w in v)+'\n'
        with (t/'vec').open('w') as f:
            f.write(f'{n} {size} {len(offsets)}\n'+hw(code)+hw(state))
            for off in offsets:
                val=stream[off:off+256] if off<len(stream) else ()
                f.write(f'{off} {len(val)}\n'+hw(val+(0,)*(256-len(val))))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';hwdir=ROOT/'Hardware'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_native_office_slice','-o',str(t/'tb'),str(hwdir/'hack_cpu.sv'),str(hwdir/'tb_native_office_slice.sv')],check=True)
        out=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vec"}',f'+load_pc={labels["ATX3_LOAD"]}',f'+slice_pc={labels["OFFICE_SLICE"]}',f'+done={labels["SLICE_DONE"]}'],capture_output=True,text=True,timeout=90)
        print(out.stdout,out.stderr);assert out.returncode==0
    print('PASS',a.profile,len(offsets),'fixed slices;',labels['SLICE_DONE']-labels['OFFICE_SLICE'],'slice ROM words')
if __name__=='__main__':main()
