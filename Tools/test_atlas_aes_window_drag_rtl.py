"""Actual synchronous CPU/ROM/RAM Window drag fixture, independent oracle."""
import argparse,json,re,shutil,subprocess,tempfile
from pathlib import Path
from test_atlas_aes_window_drag import ROOT,assembled,fixtures,Oracle
def main(out):
    words,labels=assembled();seqs=list(fixtures())
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(seqs)}\n')
            def row(a):f.write(' '.join(f'{w:04x}' for w in a)+'\n')
            for last,active,records,capture,seq in seqs:
                f.write(f'{last} {active} {len(seq)}\n');o=Oracle(last,active,records,capture);row(o.table());row(o.capture)
                for req in seq:
                    result=o.call(req);row(req);row(result+[o.last,o.active]);row(o.table());row(o.capture)
        subprocess.run(cc+['-g2012','-s','tb_atlas_aes_window_drag','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','hack_rom.sv','tb_atlas_aes_window_drag.sv')],check=True)
        result=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+return_pc={labels["RETURN"]}'],capture_output=True,text=True,timeout=240)
        print(result.stdout,end='');print(result.stderr,end='');result.check_returncode()
        data=next(l for l in result.stdout.splitlines() if l.startswith('PASS native Window drag RTL'))
        o=dict(zip(('calls','checks','retirements','logical_clocks','object_writes','capture_writes','max_logical_clocks'),map(int,re.findall(r'\b\d+\b',data))))
        if out:out.write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);a=p.parse_args();main(a.out)
