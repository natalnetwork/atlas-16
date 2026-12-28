#!/usr/bin/env python3
"""Build a native ROM for the isolated text/720p fit-only diagnostic."""
from pathlib import Path
import argparse,hashlib,subprocess,sys,shutil
from test_atlas_854_text_cpu import Fixture
ROOT=Path(__file__).resolve().parents[1]
def build(out,*,native=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    f=Fixture()
    def flush_and_wait(label):
        f.call('TEXT854_FLUSH')
        f.code.extend(['@13609','D=M','@DIAG_FAIL','D;JNE',f'({label})','@24705','D=M','@8','D=D&A','@DIAG_FAIL','D;JNE','@24705','D=M','@1','D=D&A',f'@{label}','D;JEQ'])
    f.init();f.text('ATLAS16 | STANDALONE TEXT720 DIAGNOSTIC | FIRST FRAME\n')
    f.repeat(ord('-'),106);f.text('Native Hack CPU: first complete text bank.\n');a=f.model.cells[:]
    flush_and_wait('WAIT_FIRST')
    f.init()
    f.text('ATLAS16 | NATIVE TEXT / 720p HDMI DIAGNOSTIC | SECOND FRAME\n')
    f.repeat(ord('-'),106)
    if native:
        f.text('1280 x 720 native pixels   |   1280 x 720 HDMI   |   60 Hz target\n')
        f.text('106 x 34 cells             |   Atlas Native Bold |   12 x 21\n\n')
    else:
        f.text('854 x 480 logical pixels   |   1280 x 720 HDMI   |   60 Hz target\n')
        f.text('106 x 34 cells             |   Terminus 8 x 14   |   16 colors\n\n')
    f.text('The real native CPU executes the text driver, no HPS or external RAM.\n')
    f.text('Two complete banks were staged; the hardware publishes at vertical blank.\n\n')
    f.text('Latin-1: ÄÖÜ äöü ß  Português: ç ã á ê ú\n')
    f.text('ABCDEFGHIJKLMNOPQRSTUVWXYZ   abcdefghijklmnopqrstuvwxyz\n')
    f.text('0123456789  !?.,:;+-*/=<>[](){}\n\n')
    f.text('Column test:');f.repeat(ord('.'),94)
    f.text('Line after 106 columns.\n\n')
    f.text('The HDMI PLL and timing still require the physical fit and display test.\n')
    f.text('KEY0 restarts this diagnostic. This is not the full AtlasOS shell.\n')
    while f.model.y<33:f.put(10)
    f.text('LAST ROW: ');f.repeat(ord('.'),95)
    b=f.model.cells[:]
    flush_and_wait('WAIT_SECOND')
    f.code.extend(['@12345','D=A','@13618','M=D','(DIAG_STOP)','@DIAG_STOP','0;JMP','(DIAG_FAIL)','@32767','D=A','@13618','M=D','@DIAG_STOP','0;JMP'])
    f.code.append((ROOT/'Software/os/text854.asm').read_text())
    asm=out/'native-text720.asm';asm.write_text('\n'.join(f.code)+'\n')
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out/'native-text720.hack')],check=True)
    words=[int(s,2) for s in (out/'native-text720.hack').read_text().splitlines()];assert 0<len(words)<32768
    rom=out/'rom_test.hex';rom.write_text(''.join(f'{v:04x}\n' for v in words+[0]*(32768-len(words))))
    for name,cells in [('expected-a.hex',a),('expected-b.hex',b)]:(out/name).write_text(''.join(f'{w:04x}\n' for w in cells))
    font='atlas_native12x21.hex' if native else 'atlas_text8x14.hex'
    shutil.copyfile(ROOT/'Hardware/experimental'/font,out/font)
    digest=hashlib.sha256(rom.read_bytes()).hexdigest()
    print(f'Native text720 ROM {len(words)} words, padded SHA256 {digest}',flush=True)
    return len(words),digest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);p.add_argument('--native',action='store_true');a=p.parse_args();build(a.out,native=a.native)
