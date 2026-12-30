"""Shared target selection for offline NE2000 C/RTL test fixtures.

Explicitly select a compiler and QEMU runner; never silently fall back
to a native binary or execute an ARM binary on a physical device.
"""
import argparse
import struct
from pathlib import Path

ARM_FLAGS = ('-static', '-mcpu=cortex-a9', '-mfpu=neon', '-mfloat-abi=hard')
SANITIZER_FLAGS = ('-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie')


def add_target_options(parser: argparse.ArgumentParser):
    parser.add_argument('--cc', default='gcc', help='C compiler executable (native by default)')
    parser.add_argument('--qemu-arm', help='execute verified static ARMv7 hard-float test binaries via this QEMU executable')


def target_flags(parser, args):
    if args.qemu_arm and args.sanitize:
        parser.error('static ARM/QEMU and native sanitizer modes must be tested separately')
    if args.qemu_arm:
        return list(ARM_FLAGS)
    return list(SANITIZER_FLAGS) if args.sanitize else []


def verify_arm_executable(path: Path):
    """Inspect the actual linked executable, not its filename or compiler claim."""
    data = path.read_bytes()
    if len(data) < 52 or data[:7] != b'\x7fELF\x01\x01\x01':
        raise ValueError(f'{path.name}: expected a little-endian ELF32 executable')
    typ, machine, version, _, phoff, _, flags, hsize, phsize, phnum, *_ = struct.unpack_from('<HHIIIIIHHHHHH', data, 16)
    if typ != 2 or machine != 40 or version != 1 or flags & 0xFF000600 != 0x05000400:
        raise ValueError(f'{path.name}: expected ARM EABI5 hard-float executable')
    if hsize != 52 or phsize != 32 or not phnum or phoff < hsize or phoff + phsize * phnum > len(data):
        raise ValueError(f'{path.name}: invalid program header table')
    types = [struct.unpack_from('<I', data, phoff + i * phsize)[0] for i in range(phnum)]
    if 1 not in types or 2 in types or 3 in types:
        raise ValueError(f'{path.name}: expected static executable, no PT_DYNAMIC or PT_INTERP')
    return path


def test_command(args, executable, *arguments):
    if args.qemu_arm:
        verify_arm_executable(Path(executable))
        return [args.qemu_arm, '-cpu', 'cortex-a9', str(executable), *map(str, arguments)]
    return [str(executable), *map(str, arguments)]
