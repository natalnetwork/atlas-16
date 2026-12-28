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
import secrets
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

def _open_directory(path):
    # The administrator supplies the two roots and trusted parent paths.
    # Pin the final directory and never follow a final symlink.
    expected=folder_identity(path)
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    info=os.fstat(fd)
    if (info.st_dev,info.st_ino)!=expected:
        os.close(fd)
        raise ExchangeError('directory changed during open')
    return fd,expected

def _linux_inventory(fd):
    names=sorted(os.listdir(fd))
    if len(names)>MAX_FILES:raise ExchangeError('exchange directory exceeds AtlasFS file limit')
    found={};device=os.fstat(fd).st_dev
    for basename in names:
        name=canonical(basename)
        if name in found:raise ExchangeError('filename collision')
        info=os.stat(basename,dir_fd=fd,follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode) or info.st_dev!=device or info.st_nlink!=1:
            raise ExchangeError('exchange requires ordinary single-link files on the source filesystem')
        found[name]=(basename,(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns))
    return found

def publish_snapshot(folder,catalog):
    """Linux/HPS-only content-addressed publication; no guest activation.

    Source may be FAT32; catalogue must be an administrator-owned private
    native Linux directory supporting hard links and directory fsync.
    As with the portable helper, pause concurrent source editing.
    """
    if not sys.platform.startswith('linux') or not hasattr(os,'O_PATH'):
        raise ExchangeError('versioned catalogue requires Linux')
    root,store=Path(folder),Path(catalog)
    root_real,store_real=root.resolve(),store.resolve()
    if (root_real.is_relative_to(store_real) or store_real.is_relative_to(root_real)):
        raise ExchangeError('source and catalogue must be separate directories')
    source_fd,source_id=_open_directory(root)
    try:
        catalog_fd,catalog_id=_open_directory(store)
        try:
            info=os.fstat(catalog_fd)
            if info.st_uid!=os.geteuid() or info.st_mode&0o077:
                raise ExchangeError('catalogue must belong to publisher and have private permissions (0700)')
            if catalog_id==source_id:raise ExchangeError('source and catalogue must be separate')
            initial=_linux_inventory(source_fd)
            files={};mapping={};remaining=MAX_BYTES
            for name,(basename,sig) in initial.items():
                path=Path(f'/proc/self/fd/{source_fd}')/basename
                if sig[2]>remaining or signature(path)!=sig:
                    raise ExchangeError('exchange source changed or exceeds image capacity')
                data=read_regular(path,remaining,expected_signature=sig)
                if signature(path)!=sig:
                    raise ExchangeError('exchange source changed during read')
                files[name]=data;mapping[basename]=name;remaining-=len(data)
            if _linux_inventory(source_fd)!=initial or folder_identity(root)!=source_id:
                raise ExchangeError('exchange directory changed while snapshotting')
            image=build_image(files);volume=parse_image(image)
            if {e.name:e.data for e in volume.entries}!=files:
                raise ExchangeError('snapshot verification failed')
            digest=hashlib.sha256(image).hexdigest();filename=digest+'.atlasfs'
            if folder_identity(store)!=catalog_id:
                raise ExchangeError('catalogue directory changed')
            # Stage completely, fsync, make read-only; publish the final name
            # atomically by linking it, without replacing an existing inode.
            temp='.stage-'+secrets.token_hex(16)
            fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,
                       0o600,dir_fd=catalog_fd)
            try:
                with os.fdopen(fd,'wb') as out:
                    out.write(image);out.flush()
                    os.fchmod(out.fileno(),0o444)
                    os.fsync(out.fileno())
                try:
                    os.link(temp,filename,src_dir_fd=catalog_fd,dst_dir_fd=catalog_fd,
                            follow_symlinks=False)
                    created=True
                except FileExistsError:
                    # Never trust an existing name without checking the bytes
                    # and file type. In particular never follow a symlink.
                    path=Path(f'/proc/self/fd/{catalog_fd}')/filename
                    existing=os.stat(filename,dir_fd=catalog_fd,follow_symlinks=False)
                    if (not stat.S_ISREG(existing.st_mode) or
                        existing.st_uid!=os.geteuid() or existing.st_mode&0o222 or
                        read_regular(path)!=image):
                        raise ExchangeError('existing catalogue version is not the verified read-only image')
                    created=False
            finally:
                os.unlink(temp,dir_fd=catalog_fd)
            os.fsync(catalog_fd)
            if folder_identity(store)!=catalog_id:
                raise ExchangeError('catalogue directory changed')
            return {'filename':filename,'sha256':digest,'files':len(files),
                    'sectors':volume.total_sectors,'mapping':dict(sorted(mapping.items())),
                    'created':created,'read_only_guest_snapshot':True,
                    'activation':'explicit-new-run-only'}
        finally:os.close(catalog_fd)
    except FormatError as e:raise ExchangeError(str(e)) from e
    finally:os.close(source_fd)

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
    pub=sub.add_parser('publish',help='Linux-only: publish a content-addressed snapshot to private catalogue')
    pub.add_argument('folder',type=Path);pub.add_argument('catalog',type=Path)
    exp=sub.add_parser('export',help='validated image to a new ordinary folder')
    exp.add_argument('image',type=Path);exp.add_argument('destination',type=Path)
    a=cli.parse_args(argv)
    try:
        if a.command=='snapshot':result=snapshot_folder(a.folder,a.output)
        elif a.command=='publish':result=publish_snapshot(a.folder,a.catalog)
        else:result=export_image(a.image,a.destination)
        print(json.dumps(result,indent=2));return 0
    except (ExchangeError,OSError) as exc:
        print(f'atlas-exchange: {exc}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
