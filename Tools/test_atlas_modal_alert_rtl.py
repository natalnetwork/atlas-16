"""Run independent alert vectors against actual synchronous Hack CPU+ROM."""
import shutil, subprocess, tempfile
from pathlib import Path
from test_atlas_modal_alert import ROOT, assembled, fixtures, Oracle

def main():
    words,labels=assembled();seqs=list(fixtures())
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(seqs)}\n')
            for gen,seq in seqs:
                f.write(f'{gen} {len(seq)}\n');o=Oracle(gen)
                for req in seq:
                    status=o.call(req)
                    for row in (req,o.output(status),o.stage):f.write(' '.join(f'{w:04x}' for w in row)+'\n')
        subprocess.run(cc+['-g2012','-s','tb_atlas_modal_alert','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','hack_rom.sv','tb_atlas_modal_alert.sv')],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+return_pc={labels["RETURN"]}'],check=True,timeout=180)
if __name__=='__main__':main()
