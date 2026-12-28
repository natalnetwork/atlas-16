#!/usr/bin/env python3
"""Actual HPS-loaded Atlas bootstrap in both modes; synthetic DDR only."""
from pathlib import Path
import tempfile,subprocess,shutil,argparse,struct
from build_atlas_os_boot import build_boot
from atlasfs import build_image, sum16
from atlasfs_dir_fixtures import write_fixture, cases
from atlasfs_lookup_fixture import write_lookup_fixture
from atlasfs_file_fixture import write_file_fixture
from atlas_console_font import font_words
from atlasfs_shell_fixture import write_shell_fixture
from atlasfs_shell_dir_fixture import write_shell_dir_fixture
from atlasfs_shell_run_fixture import write_shell_run_fixture
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--services",action="store_true");cli.add_argument("--storage",action="store_true");cli.add_argument("--filesystem",action="store_true");cli.add_argument("--directory",action="store_true");cli.add_argument("--lookup",action="store_true");cli.add_argument("--file-read",action="store_true");cli.add_argument("--console",action="store_true");cli.add_argument("--shell",action="store_true");cli.add_argument("--shell-fs",action="store_true");cli.add_argument("--shell-dir",action="store_true");cli.add_argument("--shell-run",action="store_true");cli.add_argument("--banner-compact",action="store_true");args=cli.parse_args();args.shell_dir=args.shell_dir or args.shell_run
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    if (tool/'bin/iverilog').is_file():
        iverilog=[str(tool/'bin/iverilog'),'-B',str(lib)]
        vvp=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:
        if not shutil.which('iverilog') or not shutil.which('vvp'):
            raise SystemExit('Install Icarus Verilog (iverilog and vvp) first.')
        iverilog=['iverilog'];vvp=['vvp']
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);result=build_boot(d, services=args.services, storage=args.storage, filesystem=args.filesystem, directory=args.directory, lookup=args.lookup, file_read=args.file_read, console=args.console, shell=args.shell, shell_fs=args.shell_fs, shell_dir=args.shell_dir,shell_run=args.shell_run,banner_compact=args.banner_compact)
        assert result['rom_words']<32768 and result['banner_nonzero_words']>0
        source=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        exe=d/'boot.vvp'
        subprocess.run([*iverilog,'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s','tb_atlas_os_boot',f'-Ptb_atlas_os_boot.ROM_WORDS={result["rom_words"]}',f'-Ptb_atlas_os_boot.SERVICES={int(args.services or args.storage or args.filesystem or args.directory or args.lookup or args.file_read or args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.STORAGE={int(args.storage or args.filesystem or args.directory or args.lookup or args.file_read or args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.FILESYSTEM={int(args.filesystem or args.directory or args.lookup or args.file_read or args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.DIRECTORY={int(args.directory or args.lookup or args.file_read or args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.LOOKUP={int(args.lookup or args.file_read or args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.FILE_READ={int(args.file_read or args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.CONSOLE={int(args.console or args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.SHELL={int(args.shell or args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.SHELL_FS={int(args.shell_fs or args.shell_dir)}',f'-Ptb_atlas_os_boot.SHELL_DIR={int(args.shell_dir)}',f'-Ptb_atlas_os_boot.SHELL_RUN={int(args.shell_run)}',f'-Ptb_atlas_os_boot.DIR_CASES={len(cases()) if args.directory and not args.lookup else 1}','-o',str(exe),*map(str,source),str(hw/'tb_atlas_os_boot.sv')],check=True)
        extra=[]
        if args.console or args.shell or args.shell_fs or args.shell_dir:
            fixture=d/"console_font.hex";fixture.write_text("".join(f"{word:04x}\n" for word in font_words()));extra=[f"+CONSOLE_FONT={fixture}"]
            if args.shell_run:
                image=d/"shell_run_image.hex";write_shell_run_fixture(image);extra.append(f"+SHELL_RUN_IMAGE={image}")
            elif args.shell_dir:
                image=d/"shell_dir_image.hex";write_shell_dir_fixture(image);extra.append(f"+SHELL_DIR_IMAGE={image}")
            elif args.shell_fs:
                image=d/"shell_image.hex";write_shell_fixture(image);extra.append(f"+SHELL_IMAGE={image}")
        elif args.file_read:
            fixture=d/"file_image.hex";write_file_fixture(fixture);extra=[f"+FILE_IMAGE={fixture}"]
        elif args.lookup:
            fixture=d/"lookup_image.hex";write_lookup_fixture(fixture);extra=[f"+LOOKUP_IMAGE={fixture}"]
        elif args.directory:
            fixture=d/"dir_images.hex";write_fixture(fixture);extra=[f"+DIR_IMAGES={fixture}"]
        elif args.filesystem:
            original=bytearray(build_image({"A.TXT":b"abc","B.BIN":b"X"*513,"EMPTY":b""})[:512])
            headers=[original]
            for offset,value in [(0,0),(2,2),(3,3),(4,32768),(6,2),(7,32768),(8,9),(11,1)]:
                bad=bytearray(original);struct.pack_into("<H",bad,2*offset,value)
                struct.pack_into("<H",bad,20,0);struct.pack_into("<H",bad,20,(-sum16(bad))&0xffff)
                headers.append(bad)
            bad=bytearray(original);bad[20]^=1;headers.append(bad)
            headers.append(bytearray(build_image({})[:512]))
            headers.append(bytearray(build_image({f"F{i:03}":b"" for i in range(256)})[:512]))
            fixture=d/"fs_headers.hex"
            fixture.write_text("".join(f"{w[0]:04x}\n" for h in headers for w in struct.iter_unpack("<H",h)))
            extra=[f"+FS_HEADERS={fixture}"]
        subprocess.run([*vvp,str(exe),f'+ROM={d/"atlas_boot.hex"}',f'+SCREEN={d/"atlas_boot_screen.hex"}',*extra],check=True)
if __name__=='__main__':main()
