#!/usr/bin/env python3
"""Portable, bounded snapshot/export between ordinary folders and AtlasFS v1.

This is an offline exchange helper, not a mounted guest filesystem.
No raw SD device, symlink, network service or mounted image is written.
The HPS sector service must consume an immutable, separately named snapshot.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import stat
import sys

from atlasfs import MAX_FILES, MAX_BYTES, NAME, FormatError, build_image, parse_image, read_regular

class ExchangeError(ValueError):
    """Unsafe, ambiguous, changing or unsupported exchange input."""

DOS_DEVICE=re.compile(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]",re.ASCII)

def canonical(name):
    if not name.isascii():
        raise ExchangeError(f"non-ASCII AtlasFS filename: {name!r}")
    n=name.upper()
    if not NAME.fullmatch(n) or n.endswith('.') or DOS_DEVICE.fullmatch(n.split('.')[0]):
        raise ExchangeError(f"not a portable AtlasFS name (1–16 characters): {name!r}")
    return n

def reparse(info):
    return bool(getattr(info,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0))

def folder_identity(path):
    info=path.lstat()
    if path.is_symlink() or reparse(info) or not stat.S_ISDIR(info.st_mode):
        raise ExchangeError('exchange root must be a real ordinary directory')
    return info.st_dev,info.st_ino

def signature(path):
    s=path.lstat()
    if path.is_symlink() or reparse(s) or not stat.S_ISREG(s.st_mode):
        raise ExchangeError(f"not an ordinary flat exchange file: {path.name!r}")
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def inventory(root):
    paths=sorted(root.iterdir(),key=lambda p:p.name)
    if len(paths)>MAX_FILES:raise ExchangeError('exchange directory exceeds AtlasFS file limit')
    found={}
    for p in paths:
        name=canonical(p.name)
        if name in found:raise ExchangeError(f"filename collision: {found[name][0].name!r} and {p.name!r}")
        found[name]=(p,signature(p))
    return found

def write_new(path,data):
    # Exclusive create also works on ordinary FAT/exFAT/NTFS/EXT volumes.
    # A failed write is an error, never a successful snapshot.
    with path.open('xb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())

def snapshot_folder(folder,output):
    root,output=Path(folder),Path(output)
    try:
        identity=folder_identity(root)
        # Keep the output separate from the shared input. Never overwrite.
        try:
            output.resolve().relative_to(root.resolve())
        except ValueError:pass
        else:raise ExchangeError('snapshot output must be outside the input directory')
        if output.exists() or output.is_symlink():raise ExchangeError('snapshot output already exists')
        initial=inventory(root);remaining=MAX_BYTES;files={};mapping={}
        for name,(path,sig) in initial.items():
            if sig[2]>remaining:raise ExchangeError('files exceed AtlasFS image capacity')
            if signature(path)!=sig:raise ExchangeError('exchange source changed before read')
            contents=read_regular(path,remaining)
            if signature(path)!=sig:raise ExchangeError('exchange source changed during read')
            files[name]=contents;mapping[path.name]=name;remaining-=len(contents)
        # Detect changed files or directory entries before publication.
        # This is not a filesystem-atomic snapshot; pause external edits.
        if folder_identity(root)!=identity or inventory(root)!=initial:
            raise ExchangeError('exchange directory changed while snapshotting')
        image=build_image(files);volume=parse_image(image)
        if {e.name:e.data for e in volume.entries}!=files:raise ExchangeError('snapshot verification failed')
        write_new(output,image)
        return {'files':len(files),'sectors':volume.total_sectors,'sha256':hashlib.sha256(image).hexdigest(),
                'mapping':dict(sorted(mapping.items())),'read_only_guest_snapshot':True}
    except FormatError as e:raise ExchangeError(str(e)) from e

def export_image(image,destination):
    destination=Path(destination)
    try:
        data=read_regular(Path(image));volume=parse_image(data)
        # Validate all destinations before creating any file.
        for e in volume.entries:
            if canonical(e.name)!=e.name:raise ExchangeError('noncanonical export destination')
        if destination.exists() or destination.is_symlink():raise ExchangeError('export directory must be new')
        destination.mkdir(exist_ok=False)
        for e in volume.entries:write_new(destination/e.name,e.data)
        if {p.name:read_regular(p) for p in destination.iterdir()}!={e.name:e.data for e in volume.entries}:
            raise ExchangeError('export verification failed')
        return {'files':len(volume.entries),'sha256':hashlib.sha256(data).hexdigest()}
    except FormatError as e:raise ExchangeError(str(e)) from e

def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='command',required=True)
    pack=sub.add_parser('snapshot',help='ordinary flat host folder to new immutable AtlasFS image')
    pack.add_argument('folder',type=Path);pack.add_argument('output',type=Path)
    exp=sub.add_parser('export',help='validated image to a new ordinary folder')
    exp.add_argument('image',type=Path);exp.add_argument('destination',type=Path)
    a=cli.parse_args(argv)
    try:
        result=snapshot_folder(a.folder,a.output) if a.command=='snapshot' else export_image(a.image,a.destination)
        print(json.dumps(result,indent=2));return 0
    except (ExchangeError,OSError) as exc:
        print(f'atlas-exchange: {exc}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
