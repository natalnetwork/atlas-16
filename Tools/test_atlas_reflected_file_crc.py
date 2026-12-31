"""Private next-cycle CRC prototype: independent zlib vectors and actual RTL."""
import argparse,hashlib,random,subprocess,struct,tempfile,zlib,json
from pathlib import Path
D=Path(__file__).resolve().parents[1]/"Hardware/experimental"
def vectors(p):
    r=random.Random(0x41544657)
    cases=[]
    for n in (280,60):
        cases.extend([bytes(2*n),bytes([255])*2*n,bytes(i%256 for i in range(2*n))])
        for i in range(16):cases.append(bytes(r.randrange(256) for _ in range(2*n)))
    with p.open('w') as f:
        f.write(str(len(cases))+'\n')
        for b in cases:
            f.write(f'{len(b)//2} {zlib.crc32(b):08x}\n')
            f.write(' '.join(f'{x:04x}' for x in struct.unpack(f'<{len(b)//2}H',b))+'\n')
    return len(cases)
def run(iv):
    iv=Path(iv).resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);n=vectors(t/'vec');r={}
        for parallel in (0,1):
            exe=t/f'crc{parallel}'
            subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_reflected_file_crc',f'-Ptb_reflected_file_crc.PARALLEL={parallel}','-o',str(exe),str(D/'atlas_reflected_file_crc.sv'),str(D/'tb_reflected_file_crc.sv')],check=True)
            out=subprocess.check_output([str(iv/'bin/vvp'),'-M',str(lib),str(exe),f'+vectors={t/"vec"}'],text=True);print(out,end='')
            counts=next(x for x in out.splitlines() if x.startswith('PASS')).split()
            assert int(counts[1])==n and int(counts[3])==parallel
            r[str(parallel)]={'cases':n,'checks':int(counts[5]),'processing_clocks':int(counts[7])}
        return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True);p.add_argument('--report',type=Path);a=p.parse_args();r=run(a.iverilog_root);print(json.dumps(r,indent=2))
    if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
