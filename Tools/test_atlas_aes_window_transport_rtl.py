"""Actual native synchronous CPU, bank-window, delayed peer transport."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
from test_atlas_aes_window_transport import assembled,fixtures,Oracle,data
def main(out,full=False):
    words,l=assembled();allseq=list(fixtures())
    # All directed sequences plus fixed randomized suffix; full 3296 in functional fixture.
    seqs=allseq if full else allseq[:-90]+allseq[-6:]
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(seqs)}\n')
            def row(a):f.write(' '.join(f'{w:04x}' for w in a)+'\n')
            for last,active,records,capture,seq in seqs:
                f.write(f'{len(seq)}\n');o=Oracle(last,active,records,capture);row(data(o));row(o.capture)
                for req in seq:
                    old=data(o);expected=o.call(req);new=data(o);row(req);row(expected);row(new);row(o.capture);f.write(f'{int(old!=new)}\n')
        subprocess.run(cc+['-g2012','-s','tb_atlas_aes_window_transport','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_aes_window_transport.sv')],check=True)
        args={'entry':'AES_WINDOW_BANK_CALL','init':'AES_WINDOW_BANK_INIT','ret':'RETURN'}
        r=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{k}={l[v]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
        print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
        line=next(x for x in r.stdout.splitlines() if x.startswith('PASS native Window transport RTL'))
        o=dict(zip(('calls','commits','checks','retirements','logical_clocks','reads','writes'),map(int,re.findall(r'\b\d+\b',line))))
        if out:out.write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--full',action='store_true');a=p.parse_args();main(a.out,a.full)
