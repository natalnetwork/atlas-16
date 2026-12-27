#!/usr/bin/env python3
"""Generate a C header of the actual opt-in native Atlas OS ROM, not a host emulator."""
import argparse,hashlib,tempfile,struct
from pathlib import Path
from build_atlas_os_boot import build_boot

def build_header(output):
    output=Path(output)
    if output.exists() or output.is_symlink():raise ValueError("refusing to overwrite ROM header")
    with tempfile.TemporaryDirectory() as d:
        result=build_boot(d,shell_run=True)
        words=[int(line,16) for line in (Path(d)/'atlas_boot.hex').read_text().splitlines()]
    assert len(words)==result['rom_words'] and len(words)<=32768
    digest=hashlib.sha256(struct.pack(f'<{len(words)}H',*words)).hexdigest()
    lines=['/* Deterministic native ROM, little-endian word digest '+digest+' */',
           'static const uint16_t atlas_boot_rom[] = {']
    lines += ['    '+','.join(f'0x{x:04x}' for x in words[i:i+12])+',' for i in range(0,len(words),12)]
    lines.append('};')
    with output.open('x') as f:f.write('\n'.join(lines)+'\n')
    return len(words),digest

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('output',type=Path);args=cli.parse_args()
    count,digest=build_header(args.output);print(f'ROM words={count} little_endian_sha256={digest}')
