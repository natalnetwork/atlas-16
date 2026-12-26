#!/usr/bin/env python3
"""Actual HPS-loaded Atlas bootstrap in both modes; synthetic DDR only."""
from pathlib import Path
import tempfile,subprocess,shutil,argparse
from build_atlas_os_boot import build_boot
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--services",action="store_true");cli.add_argument("--storage",action="store_true");args=cli.parse_args()
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    if (tool/'bin/iverilog').is_file():
        iverilog=[str(tool/'bin/iverilog'),'-B',str(lib)]
        vvp=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:
        if not shutil.which('iverilog') or not shutil.which('vvp'):
            raise SystemExit('Install Icarus Verilog (iverilog and vvp) first.')
        iverilog=['iverilog'];vvp=['vvp']
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);result=build_boot(d, services=args.services, storage=args.storage)
        assert result['rom_words']<32768 and result['banner_nonzero_words']>0
        source=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        exe=d/'boot.vvp'
        subprocess.run([*iverilog,'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s','tb_atlas_os_boot',f'-Ptb_atlas_os_boot.ROM_WORDS={result["rom_words"]}',f'-Ptb_atlas_os_boot.SERVICES={int(args.services or args.storage)}',f'-Ptb_atlas_os_boot.STORAGE={int(args.storage)}','-o',str(exe),*map(str,source),str(hw/'tb_atlas_os_boot.sv')],check=True)
        subprocess.run([*vvp,str(exe),f'+ROM={d/"atlas_boot.hex"}',f'+SCREEN={d/"atlas_boot_screen.hex"}'],check=True)
if __name__=='__main__':main()
