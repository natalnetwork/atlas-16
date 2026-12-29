"""Run independent iterator fixtures on actual Hack CPU RTL."""
import shutil,subprocess,tempfile
from pathlib import Path
from test_atlas_dos_find import fixtures,assembled,packed,ROOT

def main(baseline=False):
    words,labels=assembled(fast_decode=not baseline)
    assert labels['DOS_CALL']==0
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            rows=fixtures();f.write(f'{len(rows)}\n')
            for names,initial,seq in rows:
                f.write(f'{len(names)} {initial} {len(seq)}\n')
                for name in names:f.write(' '.join(f'{w:04x}' for w in packed(name))+'\n')
                for req,out in seq:
                    f.write(' '.join(f'{w:04x}' for w in req)+'\n')
                    f.write(' '.join(f'{w:04x}' for w in out)+'\n')
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_find','-o',str(d/'tb'),str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_atlas_dos_find.sv')],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+stop={labels["DOS_RETURN"]}'],check=True,timeout=180)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',action='store_true');main(p.parse_args().baseline)
