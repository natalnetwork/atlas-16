#!/usr/bin/env python3
"""Copy only exact manifest-pinned Qsys inputs from the owner's dir/archive.
This program never executes files from the evidence.
"""
import hashlib,sys,stat,tarfile
from pathlib import Path,PurePosixPath
MAX_MEMBER=30_000_000;MAX_TOTAL=100_000_000;MAX_MEMBERS=25000
def require(ok,msg):
    if not ok:raise ValueError(msg)
def relative(name):
    rel=PurePosixPath(name)
    require(not rel.is_absolute() and '..' not in rel.parts and name==rel.as_posix(),'unsafe path')
    return rel
def manifest(path):
    rows={}
    for line in path.read_text().splitlines():
        digest,name=line.split('  ',1);relative(name)
        require(len(digest)==64 and all(c in '0123456789abcdef' for c in digest) and name not in rows,'invalid manifest')
        rows[name]=digest
    require(0<len(rows)<=MAX_MEMBERS,'invalid manifest count');return rows
def data_from_directory(src,expected):
    rows={}
    for name in expected:
        p=src.joinpath(*relative(name).parts)
        require(not any(src.joinpath(*relative(name).parts[:i]).is_symlink() for i in range(1,len(relative(name).parts)+1)),'symbolic link '+name)
        require(p.is_file() and 0<p.stat().st_size<=MAX_MEMBER,'missing/oversized '+name)
        with p.open('rb') as f:raw=f.read(MAX_MEMBER+1)
        require(0<len(raw)<=MAX_MEMBER,'bad size '+name);rows[name]=raw
    return rows
def data_from_archive(src,expected):
    require(src.stat().st_size<=MAX_TOTAL,'compressed archive bound')
    rows={};seen=set();total=0
    with tarfile.open(src,'r|gz') as t:
        for i,m in enumerate(t):
            require(i<MAX_MEMBERS,'too many archive members')
            rawname=m.name
            while rawname.startswith('./'):rawname=rawname[2:]
            if not rawname and m.isdir():continue
            if m.isdir():rawname=rawname.rstrip('/')
            name=relative(rawname).as_posix()
            require(name not in seen,'duplicate archive member '+name);seen.add(name)
            require(m.isdir() or m.isfile(),'nonregular archive member '+name)
            require(0<=m.size<=MAX_MEMBER,'archive member bound '+name)
            total+=m.size;require(total<=MAX_TOTAL,'expanded archive bound')
            if name in expected:
                require(m.isfile() and m.size>0,'nonfile expected '+name)
                f=t.extractfile(m);require(f is not None,'missing archive payload')
                with f:b=f.read(m.size+1)
                require(len(b)==m.size,'archive member length mismatch');rows[name]=b
    return rows
def copy(src,dst,manifest_path):
    require(not dst.exists() and not dst.is_symlink(),'qsys already exists; use fresh kit')
    require(src.exists() and not src.is_symlink(),'source missing or symlink')
    expected=manifest(manifest_path);src=src.resolve()
    rows=data_from_directory(src,expected) if src.is_dir() else data_from_archive(src,expected)
    require(set(rows)==set(expected) and sum(map(len,rows.values()))<=MAX_TOTAL,'incomplete/oversized pinned inventory')
    for n,b in rows.items():require(hashlib.sha256(b).hexdigest()==expected[n],'Qsys differs '+n)
    dst.mkdir()
    for name,b in rows.items():
        p=dst.joinpath(*relative(name).parts);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    print(f'PASS: {len(rows)} exact Qsys files copied from supplied evidence.')
    return len(rows)
if __name__=='__main__':
    try:copy(Path(sys.argv[1]),Path('qsys'),Path('QSYS-SHA256SUMS'))
    except (ValueError,OSError,tarfile.TarError,IndexError) as e:
        print('Qsys input refused:',e,file=sys.stderr);raise SystemExit(2)
