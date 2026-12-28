#!/usr/bin/env python3
"""Test-only actual ATX2 graphics queue assembly, never a released ROM."""
from pathlib import Path
import struct,subprocess,tempfile,sys
from hack_ref import Hack
from atlas_program import run,ProgramError
from test_atlas_graphics_api import v2,push,HALT,CLEAR,RECT,PRESENT
from test_atlas_program_guest import program_cases,STATUS
from test_atlas_os_api import cases as api_cases,faults as api_faults
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from hackasm import first_pass
STATUS={**STATUS,'ATX_GFX':7}
class GuardedStage(Hack):
    def __init__(self):
        super().__init__();self.limit=4096
    def read(self,address):
        address &= 32767
        assert address in (44,131) or 4096<=address<self.limit or 9216<=address<9664 or 13800<=address<=13969,f'out-of-range read {address}'
        return super().read(address)
    def write(self,address,value):
        address &= 32767
        assert 9217<=address<9664 or 13800<=address<=13969,f'out-of-range write {address}'
        super().write(address,value)
def graphics_cases():
    return [
        v2(CLEAR+RECT+PRESENT+HALT),v2(CLEAR+RECT*31+PRESENT+HALT),
        v2([(18,1),(18,3),(5,0),(0,0)]),v2([(18,5),(18,6),(5,0),(0,0)]),
        v2(CLEAR+push(32767,-32768,32767,0,255)+[(18,8)]+PRESENT+HALT),
        v2(CLEAR+HALT),v2(RECT+HALT),v2(PRESENT+HALT),v2(CLEAR+CLEAR+PRESENT+HALT),
        v2(CLEAR+PRESENT+PRESENT+HALT),v2(CLEAR+PRESENT+RECT+HALT),
        v2(push(256)+[(18,7)]+PRESENT+HALT),
        v2(CLEAR+push(0,0,32768,1,0)+[(18,8)]+PRESENT+HALT),
        v2(CLEAR+push(0,0,1,65535,0)+[(18,8)]+PRESENT+HALT),
        v2(CLEAR+push(0,0,1,1,32768)+[(18,8)]+PRESENT+HALT),
        v2(CLEAR+push(0,0,1,1,256)+[(18,8)]+PRESENT+HALT),v2(CLEAR+RECT*32+PRESENT+HALT),
        v2(CLEAR+[(18,8)]+PRESENT+HALT),v2(CLEAR+RECT+PRESENT+[(2,0)]+HALT),
        v2(CLEAR+RECT+PRESENT+push(200)+[(17,0)]+HALT),
        v2(CLEAR+RECT+PRESENT+push(1,2)+[(0,0)]),
        v2(CLEAR+RECT+PRESENT+[(13,len(CLEAR+RECT+PRESENT))],budget=20),
        v2(HALT+[(18,10)]),v2(HALT),v2(CLEAR+RECT+PRESENT+HALT),v2(HALT)
    ]
def main():
    from atlas_api_rom import enable_graphics_stage
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'stage.asm'
        stage=enable_graphics_stage((ROOT/'Software/os/atx.asm').read_text(),(ROOT/'Software/os/atx_graphics_stage.asm').read_text())
        src.write_text('@ATX_RUN\n0;JMP\n(ATX_TEST_RETURN)\n@ATX_TEST_RETURN\n0;JMP\n'+stage)
        labels=first_pass(src.read_text().splitlines())
        out=d/'stage.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        assert labels['ATX_TEST_RETURN']==2
        (d/'stage.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
        # Existing API service 1 & 3 have minor version/capability changes
        # only in the explicitly selected stage model; prior format and
        # old output behavior otherwise retained.
        old=[raw for raw,_,_ in api_cases()]+[raw for raw,_ in api_faults() if raw!=v2([(1,0),(0,0),(18,5)])]
        cases=program_cases()+old+graphics_cases()
        m=GuardedStage()
        m.ram[9217:9664]=[0xdead]*447;m.ram[13800:13970]=[0xbeef]*170
        maxsteps=0
        with (d/'stage.vec').open('w') as f:
            f.write(f'{len(cases)}\n')
            for raw in cases:
                m.ram[44]=12;m.ram[131]=len(raw)
                packed=raw[:4096].ljust(4096,b'\x00')
                m.ram[4096:6144]=struct.unpack('<2048H',packed)
                m.limit=4096+(min(len(raw),4096)+1)//2;m.ram[9216]=2;m.pc=labels['ATX_RUN']
                for i in range(1200000):
                    m.step(rom[m.pc])
                    if m.pc==2:break
                else:raise AssertionError('stage instruction bound')
                maxsteps=max(maxsteps,i+1)
                try:
                    expected=run(raw,api=True,graphics=True)
                    status,value,length,steps=1,expected.value,len(expected.output),expected.steps
                    output=expected.output;batch=tuple(v&65535 for r in expected.graphics for v in r)
                except ProgramError as exc:
                    status,value,length,steps=STATUS[exc.code],0,0,0;output=b'';batch=()
                assert m.ram[9217:9221]==[status,value,length,steps],(raw[:40],status,m.ram[9217:9221])
                assert m.ram[13960]==len(batch)//5 and m.ram[13963]==bool(batch), (raw[:40],m.ram[13960:13964],batch)
                assert tuple(m.ram[13800:13800+len(batch)])==batch,(raw[:40],batch,m.ram[13800:13800+len(batch)])
                assert bytes(m.ram[9408:9408+length])==output
                raw_words=raw[:4096];raw_words+=b'\0'*(len(raw_words)%2)
                data=struct.unpack(f'<{len(raw_words)//2}H',raw_words)
                f.write(' '.join(map(str,(len(raw),len(data),status,value,length,steps,len(batch)//5)))+'\n')
                f.write(' '.join(f'{w:04x}' for w in data)+'\n')
                f.write(' '.join(f'{w:04x}' for w in output)+'\n')
                f.write(' '.join(f'{w:04x}' for w in batch)+'\n')
        print(f'PASS actual guest graphics queue {len(cases)} instruction oracle cases; max {maxsteps} steps, no MMIO',flush=True)
        exe=d/'stage.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atx_graphics_stage',f'-Ptb_atx_graphics_stage.ROM_WORDS={len(rom)}','-o',str(exe),str(hw/'hack_cpu.sv'),str(hw/'tb_atx_graphics_stage.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=180)
if __name__=='__main__':main()
