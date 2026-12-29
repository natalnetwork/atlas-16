"""Actual CPU RTL native mask scan, exact linked SDK32+DIR candidate common ROM."""
import argparse,json,struct,tempfile,subprocess
from pathlib import Path
from fnmatch import fnmatchcase
ROOT=Path(__file__).resolve().parents[1]
def main(candidate):
    labels=json.loads((candidate/'labels.json').read_text())
    def pc(n):
        bank,p=labels[n];assert bank is None;return p
    raw=(candidate/'instruction_store.rom16le').read_bytes()
    words=list(struct.unpack(f"<{len(raw)//2}H",raw))[:32768]
    words[:2]=[pc("SHELL_DIR"),0xea87]
    k=pc("KEY_POLL");words[k:k+2]=[pc("SHELL_DIR_STREAM"),0xea87]
    names=sorted({"A","W","W.C","W0.BAS","A.BAS","A.B.C","A-B_9.BAS","TEST1.C","TEST2.C","TEST123.C","ABCD0123456789XY"}|{f"F{i:03}.BAS" for i in range(25)}|{f"F{i:03}.TMP" for i in range(25)})
    cases=[(names,m) for m in ['*.bas','w*.*','TEST?.C','*.*','A*B*.*','*','?.C','A.B.C','W','ABCD0123456789XY','**.BAS','*0*?*.TMP','ZZZZ.*']]
    max_names=[f"W{i:03}.BAS" if i%2 else f"W{i:03}.C" for i in range(256)]
    max_names.sort();cases.append((max_names,"W*.BAS"))
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);(d/'rom').write_text(''.join(f"{w:04x}\n" for w in words))
        with (d/'vectors').open('w') as f:
            f.write(str(len(cases))+'\n')
            for n,m in cases:
                match=[fnmatchcase(x,m.upper()) or (m.endswith(".*") and "." not in x and fnmatchcase(x,m[:-2].upper())) for x in n]
                line="DIR "+m;f.write(f"{len(n)} {len(line)} {sum(match)}\n")
                f.write(" ".join(f"{ord(c):04x}" for c in line)+"\n")
                for name in n:
                    f.write(" ".join(f"{x:04x}" for x in [len(name),*struct.unpack("<8H",name.encode().ljust(16,b'\0'))])+"\n")
                f.write(" ".join(f"{sum((1<<j) for j in range(16) if i*16+j<len(match) and match[i*16+j]):04x}" for i in range(16))+"\n")
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_dir_glob','-o',str(d/'tb'),str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_atlas_dir_glob.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+stop={pc("DIR_GLOB_SCAN_DONE")}'],check=True,timeout=180)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidate',type=Path);main(p.parse_args().candidate)
