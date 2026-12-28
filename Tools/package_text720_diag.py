#!/usr/bin/env python3
"""Package reproducible isolated text/720p fit-only source and native ROM."""
from pathlib import Path
import argparse,hashlib,re,tempfile,zipfile
from build_text720_diag import build
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'Hardware/text720_selftest'
PREFIX='Atlas-16-Text720-Fit/'
def package(dst):
    dst=Path(dst)
    if dst.exists() or dst.is_symlink():raise ValueError('refusing overwrite')
    qsf=(P/'atlas_text720_diag.qsf').read_text();entries={}
    paths=re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$',qsf,re.M)
    assert len(paths)==9
    for s in paths:
        f=(P/s).resolve();name='rtl/'+f.name
        assert name not in entries and f.is_file() and f.is_relative_to(ROOT/'Hardware') and 'fixture' not in f.name
        entries[name]=f.read_bytes();qsf=qsf.replace('SYSTEMVERILOG_FILE '+s+'\n','SYSTEMVERILOG_FILE '+name+'\n')
    entries['atlas_text720_diag.qsf']=qsf.encode()
    for name in ('atlas_text720_diag.qpf','atlas_text720_diag.sdc','START-HIER.txt'):entries[name]=(P/name).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);words,digest=build(d)
        for name in ('rom_test.hex','atlas_text8x14.hex'):entries[name]=(d/name).read_bytes()
        for name in ('native-text720.asm','native-text720.hack','expected-a.hex','expected-b.hex'):
            entries['ROM-QUELLE/'+name]=(d/name).read_bytes()
        entries['ROM-SHA256.txt']=(f'Native standalone text720 diagnostic\nROM words={words}\npadded words=32768\nrom_test.hex SHA256={digest}\n').encode()
    for name in ('Terminus-OFL.txt','README.md','terminus-4.48-u14n.bdf'):
        entries['FONT-QUELLE/'+name]=(ROOT/'Software/fonts'/name).read_bytes()
    assert not any(n.endswith(('.sof','.rbf','.jic','.pof','.qip')) for n in entries)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(entries.items()):
            i=zipfile.ZipInfo(PREFIX+name,(2026,12,28,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    with zipfile.ZipFile(dst) as z:
        assert len(z.infolist())==len(entries)
        for n,b in entries.items():assert z.read(PREFIX+n)==b
    return hashlib.sha256(dst.read_bytes()).hexdigest(),len(entries)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    digest,n=package(a.output);print(f'PASS {n} verified entries; SHA256 {digest}')
