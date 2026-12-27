#!/usr/bin/env python3
"""Package a new standalone native ROM fit-only project (no binary .sof)."""
import argparse,hashlib,io,re,tempfile,zipfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from test_atlas_rom_diag import build_rom

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'Hardware'/'rom_selftest'
def package(dst):
    dst=Path(dst)
    if dst.exists() or dst.is_symlink():raise ValueError('refusing to overwrite test package')
    qsf=(P/'atlas_rom_diag.qsf').read_text()
    source_lines=re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$',qsf,re.M)
    assert len(source_lines)==8
    entries={}
    for s in source_lines:
        f=(P/s).resolve()
        name='rtl/'+f.name
        assert name not in entries and f.is_file() and f.is_relative_to(ROOT/'Hardware')
        entries[name]=f.read_bytes()
        qsf=qsf.replace('SYSTEMVERILOG_FILE '+s+'\n','SYSTEMVERILOG_FILE '+name+'\n')
    entries['atlas_rom_diag.qsf']=qsf.encode()
    for name in ('atlas_rom_diag.qpf','atlas_rom_diag.sdc','START-HIER.txt','rom_test.hex'):
        entries[name]=(P/name).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);result,digest=build_rom(d)
        rom=(d/'rom_test.hex').read_bytes();assert rom==entries['rom_test.hex']
        for name in ('atlas_boot.asm','atlas_boot.hex','atlas_boot.hack','atlas_boot_screen.hex'):
            entries['ROM-QUELLE/'+name]=(d/name).read_bytes()
        entries['ROM-SHA256.txt']=(f"Native AtlasOS basic shell (Classic standalone)\nROM words={result['rom_words']}\npadded words=32768\nrom_test.hex SHA256={digest}\n").encode()
    assert not any(n.endswith(('.sof','.rbf','.jic','.pof')) for n in entries)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(entries.items()):
            # Fixed ZIP header dates, reproducible content.
            i=zipfile.ZipInfo('Atlas-16-ROM-Boot-Test/'+name,(2026,12,27,0,0,0))
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    with zipfile.ZipFile(dst) as z:
        assert len(z.infolist())==len(entries)
        for n,b in entries.items():assert z.read('Atlas-16-ROM-Boot-Test/'+n)==b
    return hashlib.sha256(dst.read_bytes()).hexdigest(),len(entries)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    digest,n=package(a.output);print(f'PASS {n} verified entries; SHA256 {digest}')
