#!/usr/bin/env python3
"""Real native CPU, IRQ and PSG test, timer accelerated for simulation."""
from pathlib import Path
import tempfile,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);src=d/'beep.asm';out=d/'beep.hack'
    # Actual timer ISR body, only reduce reload to 999 for this fixture.
    service=(ROOT/'Software/os/services.asm').read_text().split('(TIMER_ISR)',1)[1]
    src.write_text('''
@14097
M=0
@21
M=0
@22
M=0
@IRQ_CTRL
M=0
@IRQ_MASK
M=0
@TMR_CTRL
M=0
@TIMER_ISR
D=A
@IRQ_VECTOR2
M=D
@999
D=A
@TMR_RELOAD
M=D
@TMR_STATUS
M=1
@4
D=A
@IRQ_ACK
M=D
@IRQ_MASK
M=D
@IRQ_CTRL
M=1
@TMR_CTRL
M=1
@SHELL_BEEP
0;JMP
(KEY_POLL)
@SHELL_BEEP_WAIT
0;JMP
(SHELL_BEEP_OK)
@14097
M=1
@STOP
0;JMP
(SHELL_BEEP_BUSY)
(SHELL_BEEP_TIMEOUT)
@14097
M=-1
(STOP)
@STOP
0;JMP
(TIMER_ISR)
'''+service+'\n'+(ROOT/'Software/os/shell_sound_test.asm').read_text())
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
    rom=[int(w,2) for w in out.read_text().splitlines()]
    (d/'beep.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    files=[str(x) for x in sorted(hw.glob('*.sv')) if not x.name.startswith('tb_')]+[str(hw/'tb_atlas_beep_top.sv')]
    exe=d/'beep.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-DATLAS_BEHAVIORAL_XSD_PHY','-s','tb_atlas_beep_top',f'-Ptb_atlas_beep_top.ROM_WORDS={len(rom)}','-o',str(exe),*files],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=600)
