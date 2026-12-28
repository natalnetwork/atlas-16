#!/usr/bin/env python3
"""AtlasFS v1 immutable, flat volume builder and validating image inspector."""
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Mapping
import argparse
import json
import os
import re
import stat
import struct
import sys

SECTOR = 512
MAX_SECTORS = 32767
MAX_BYTES = MAX_SECTORS * SECTOR
MAX_FILES = 256
ENTRY_BYTES = 32
MAGIC_AT, MAGIC_FS = 0x5441, 0x5346
NAME = re.compile(r"[A-Z0-9][A-Z0-9._-]{0,15}", re.ASCII)


class FormatError(ValueError):
    """Invalid or unsupported AtlasFS v1 image/input."""


@dataclass(frozen=True)
class Entry:
    name: str
    first_lba: int
    sectors: int
    size_bytes: int
    checksum: int
    data: bytes


@dataclass(frozen=True)
class Volume:
    total_sectors: int
    entries: tuple[Entry, ...]


def sum16(data: bytes) -> int:
    if len(data) % 2:
        raise FormatError("unaligned checksum data")
    return sum(word for (word,) in struct.iter_unpack("<H", data)) & 0xFFFF


def _sectors(size: int) -> int:
    return (size + SECTOR - 1) // SECTOR


def _name(name: str) -> bytes:
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise FormatError(f"invalid canonical file name: {name!r}")
    return name.encode("ascii")


def build_image(files: Mapping[str, bytes]) -> bytes:
    if len(files) > MAX_FILES:
        raise FormatError("too many files")
    checked = []
    for name, contents in files.items():
        encoded = _name(name)
        if not isinstance(contents, bytes):
            raise FormatError("file contents must be bytes")
        checked.append((encoded, contents))
    checked.sort(key=lambda pair: pair[0])
    directory_sectors = max(1, (len(checked) + 15) // 16)
    data_start = 1 + directory_sectors
    total = data_start + sum(_sectors(len(data)) for _, data in checked)
    if total > MAX_SECTORS:
        raise FormatError("volume exceeds v1 maximum")
    image = bytearray(total * SECTOR)
    next_lba = data_start
    for i, (name, contents) in enumerate(checked):
        size = len(contents)
        sectors = _sectors(size)
        base = next_lba if sectors else 0
        if sectors:
            image[base * SECTOR : base * SECTOR + size] = contents
        checksum = sum16(image[base * SECTOR : (base + sectors) * SECTOR]) if sectors else 0
        entry = struct.pack("<HH16s6H", 1, len(name), name, base, sectors,
                            size & 0xFFFF, size >> 16, checksum, 0)
        offset = SECTOR + i * ENTRY_BYTES
        image[offset:offset+ENTRY_BYTES] = entry
        next_lba += sectors
    directory_checksum = sum16(image[SECTOR : data_start * SECTOR])
    header = [MAGIC_AT, MAGIC_FS, 1, 1, total, 1, directory_sectors,
              len(checked), data_start, directory_checksum, 0]
    header[10] = (-sum(header)) & 0xFFFF
    struct.pack_into("<11H", image, 0, *header)
    return bytes(image)


def parse_image(image: bytes | bytearray) -> Volume:
    if not isinstance(image, (bytes, bytearray)):
        raise FormatError("image must be bytes")
    if len(image) < 2 * SECTOR or len(image) > MAX_BYTES or len(image) % SECTOR:
        raise FormatError("invalid image length")
    header = struct.unpack_from("<256H", image)
    if header[:4] != (MAGIC_AT, MAGIC_FS, 1, 1):
        raise FormatError("bad magic, revision or flags")
    if sum16(image[:SECTOR]) or any(header[11:]):
        raise FormatError("superblock checksum or reserved words")
    _, _, _, _, total, directory_start, directory_sectors, count, data_start, checksum, _ = header[:11]
    if total != len(image) // SECTOR or not 2 <= total <= MAX_SECTORS:
        raise FormatError("volume sector count")
    if count > MAX_FILES or directory_start != 1 or directory_sectors != max(1, (count+15)//16):
        raise FormatError("noncanonical directory shape")
    if data_start != 1+directory_sectors or data_start > total:
        raise FormatError("data region bounds")
    directory = image[SECTOR : data_start * SECTOR]
    if sum16(directory) != checksum or any(directory[count*ENTRY_BYTES:]):
        raise FormatError("directory checksum or nonzero unused entries")
    entries = []
    previous_name = ""
    next_lba = data_start
    for i in range(count):
        marker, name_len, raw_name, base, sectors, size_lo, size_hi, expected_sum, reserved = struct.unpack_from(
            "<HH16s6H", directory, i*ENTRY_BYTES)
        if marker != 1 or reserved or not 1 <= name_len <= 16 or any(raw_name[name_len:]):
            raise FormatError(f"invalid entry {i} metadata")
        try:
            name = raw_name[:name_len].decode("ascii")
        except UnicodeDecodeError as exc:
            raise FormatError(f"invalid entry {i} name encoding") from exc
        _name(name)
        if name <= previous_name:
            raise FormatError("duplicate or unsorted directory name")
        previous_name = name
        size = size_lo | (size_hi << 16)
        if sectors != _sectors(size):
            raise FormatError("incorrect extent sector count")
        if not sectors:
            if base or size or expected_sum:
                raise FormatError("noncanonical empty file")
            contents = b""
        else:
            if base != next_lba or base+sectors > total:
                raise FormatError("noncanonical or out-of-range extent")
            allocated = image[base*SECTOR : (base+sectors)*SECTOR]
            if any(allocated[size:]) or sum16(allocated) != expected_sum:
                raise FormatError("file checksum or nonzero padding")
            contents = bytes(allocated[:size])
            next_lba += sectors
        entries.append(Entry(name, base, sectors, size, expected_sum, contents))
    if next_lba != total:
        raise FormatError("unaccounted data region")
    return Volume(total, tuple(entries))


def read_regular(path: Path, limit: int = MAX_BYTES, *, expected_signature=None) -> bytes:
    """Bounded immutable read; avoid following links or opening raw devices."""
    def verify_expected(info):
        if expected_signature is not None:
            sig=(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
            if sig!=expected_signature or info.st_nlink!=1:
                raise FormatError(f"input identity or metadata changed: {path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os,"O_BINARY",0)
    # On Linux pin a metadata-only descriptor first, just as the real
    # C media layer does. No device or FIFO is opened for I/O.
    anchor = None
    if hasattr(os, "O_PATH"):
        anchor = os.open(path, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            identity = os.fstat(anchor)
            if not stat.S_ISREG(identity.st_mode) or identity.st_size > limit:
                raise FormatError(f"not a bounded regular input file: {path}")
            verify_expected(identity)
            fd = os.open(f"/proc/self/fd/{anchor}", os.O_RDONLY | os.O_CLOEXEC)
        finally:
            os.close(anchor)
    else:
        if path.is_symlink() or not path.is_file():
            raise FormatError(f"not a regular input file: {path}")
        fd = os.open(path, flags)
        identity = None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if identity is not None and (info.st_dev, info.st_ino) != (identity.st_dev, identity.st_ino):
            raise FormatError(f"input identity changed: {path}")
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise FormatError(f"input is not a bounded regular file: {path}")
        if os.name == "posix":
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_SH | fcntl.LOCK_NB)
            info = os.fstat(stream.fileno())
            if info.st_size > limit:
                raise FormatError(f"input too large: {path}")
        verify_expected(info)
        data = stream.read(limit+1)
        verify_expected(os.fstat(stream.fileno()))
        if len(data) != info.st_size or len(data) > limit:
            raise FormatError(f"input changed or too large: {path}")
        return data


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("pack", help="create a new regular image, never overwrite")
    pack.add_argument("output", type=Path)
    pack.add_argument("files", nargs="*", metavar="NAME=FILE")
    inspect = commands.add_parser("inspect", help="validate and show image metadata")
    inspect.add_argument("image", type=Path)
    args = cli.parse_args(argv)
    try:
        if args.command == "pack":
            files = {}
            remaining = MAX_BYTES
            for item in args.files:
                name, separator, pathname = item.partition("=")
                _name(name)
                if not separator or not pathname or name in files or len(files) >= MAX_FILES:
                    raise FormatError("invalid/duplicate file argument or too many files")
                contents = read_regular(Path(pathname), remaining)
                files[name] = contents
                remaining -= len(contents)
            image = build_image(files)
            # Verify generated data before opening output; exclusive create
            # prevents overwrite, symlink following or truncating a device.
            parse_image(image)
            with args.output.open("xb") as stream:
                stream.write(image)
        else:
            volume = parse_image(read_regular(args.image))
            print(json.dumps({"format":"AtlasFS v1","total_sectors":volume.total_sectors,
                "entries":[{"name":e.name,"first_lba":e.first_lba,"sectors":e.sectors,
                            "size_bytes":e.size_bytes,"checksum":e.checksum} for e in volume.entries]},indent=2))
    except (FormatError, OSError) as exc:
        print(f"atlasfs: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
