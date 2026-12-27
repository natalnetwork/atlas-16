#!/usr/bin/env python3
"""Verify a native initialized ROM, cold boot, buttons and HDMI in RTL."""
import argparse,hashlib,re,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from atlas_console_font import font_words

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
PROJ=HW/'rom_selftest'

def build_rom(out):
    result=build_boot(out,shell=True)
    words=(out/'atlas_boot.hex').read_text().splitlines()
    assert len(words)==result['rom_words'] and len(words)<=32768
    padded='\n'.join(words+['0000']*(32768-len(words)))+'\n'
    assert padded==(PROJ/'rom_test.hex').read_text(),'ROM in project does not match native build'
    (out/'rom_test.hex').write_text(padded)
    (out/'font.hex').write_text(''.join(f'{x:04x}\n' for x in font_words()))
    return result,hashlib.sha256(padded.encode()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    p.add_argument('--only',choices=('core','board'))
    a=p.parse_args()
    tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    qsf=(PROJ/'atlas_rom_diag.qsf').read_text()
    sdc=(PROJ/'atlas_rom_diag.sdc').read_text()
    sources=[(PROJ/s).resolve() for s in re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$",qsf,re.M)]
    assert len(sources)==8 and all(x.is_file() for x in sources)
    assert '5CSEBA6U23I7' in qsf and 'PIN_AH16 -to KEY[1]' in qsf
    assert 'RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED"' in qsf
    assert 'set_false_path' not in sdc and '-edges {2 4 6}' in sdc
    assert '.PHASE_SHIFT_10NS(1)' in (PROJ/'atlas_rom_diag_top.sv').read_text()
    assert '.USE_TEST_ROM(1)' in (PROJ/'atlas_rom_diag_core.sv').read_text()
    assert '.wr_en(1\'b0)' in (PROJ/'atlas_rom_diag_core.sv').read_text()
    assert 'HPS' not in qsf and 'SDRAM' not in qsf # isolated physical pin list
    assert not re.search(r'-to\s+\{',qsf)
    for x in sources:assert not re.search(r"[0-9]+'[bBdDhHoO][0-9a-fA-FxXzZ_]+\?",x.read_text()),x
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);result,digest=build_rom(d);print(f"Verified native shell ROM {result['rom_words']} words, padded SHA256 {digest}",flush=True)
        for label in ('core','board'):
            if a.only is not None and a.only!=label:continue
            top='tb_atlas_rom_diag_core' if label=='core' else 'tb_atlas_rom_diag_top';out=d/(top+'.vvp')
            subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,'-o',str(out),*map(str,sources),str(PROJ/(top+'.sv'))],check=True,cwd=d)
            subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out),'+BANNER=atlas_boot_screen.hex','+FONT=font.hex'],check=True,cwd=d,timeout=300)
if __name__=='__main__':main()
