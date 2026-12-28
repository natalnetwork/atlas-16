#!/usr/bin/env python3
"""Generate a C header of the actual opt-in native Atlas OS ROM, not a host emulator."""
import argparse,hashlib,tempfile,struct
from pathlib import Path
from build_atlas_os_boot import build_boot

def build_header(output,*,native_graphics=False,desktop_font=None,desktop_pointer=False,desktop_cursor=False,desktop_compact=False,sound_test=False,monitor=False,monitor_symbols=False,monitor_import=False):
    output=Path(output)
    if output.exists() or output.is_symlink():raise ValueError("refusing to overwrite ROM header")
    with tempfile.TemporaryDirectory() as d:
        result=build_boot(d,shell_run=True,graphics_api=native_graphics,desktop_font=desktop_font,desktop_pointer=desktop_pointer,desktop_cursor=desktop_cursor,desktop_compact=desktop_compact,sound_test=sound_test,monitor=monitor,monitor_symbols=monitor_symbols,monitor_import=monitor_import)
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
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('output',type=Path);cli.add_argument('--native-graphics',action='store_true');cli.add_argument('--desktop-font',type=Path);cli.add_argument('--desktop-pointer',action='store_true');cli.add_argument('--desktop-cursor',action='store_true');cli.add_argument('--desktop-compact',action='store_true');cli.add_argument('--sound-test',action='store_true');cli.add_argument('--monitor',action='store_true');cli.add_argument('--monitor-symbols',action='store_true');cli.add_argument('--monitor-import',action='store_true');args=cli.parse_args()
    count,digest=build_header(args.output,native_graphics=args.native_graphics,desktop_font=args.desktop_font,desktop_pointer=args.desktop_pointer,desktop_cursor=args.desktop_cursor,desktop_compact=args.desktop_compact,sound_test=args.sound_test,monitor=args.monitor,monitor_symbols=args.monitor_symbols,monitor_import=args.monitor_import);print(f'ROM words={count} little_endian_sha256={digest}')
