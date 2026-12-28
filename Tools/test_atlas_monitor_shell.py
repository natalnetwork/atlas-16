#!/usr/bin/env python3
"""Execute the actual linked guest shell dispatch, not a host parser."""
from pathlib import Path
import tempfile
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
def main():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);base=p/'base';new=p/'new'
        old=build_boot(base,text854=True)
        new_build=build_boot(new,text854=True,monitor=True)
        assert new_build["rom_words"]<32768
        assert (base/'atlas_boot.hex').read_bytes()!=(new/'atlas_boot.hex').read_bytes()
        labels=first_pass((new/'atlas_boot.asm').read_text().splitlines())
        rom=[int(w,16) for w in (new/'atlas_boot.hex').read_text().splitlines()]
        cases=[("ASM @32767",52,"0x7FFF"),("asm D=M+1;JGT",52,"0xFDD1"),
               ("DISASM FDD1",53,"D=M+1;JGT"),("disasm 0x7fff",53,"@32767"),
               ("DISASM 8000",54,"MONITOR SYNTAX"),("ASM @32768",54,"MONITOR SYNTAX"),
               ("ASM",55,"ASM WORD / DISASM HEX"),("DISASM Q123",54,"MONITOR SYNTAX"),
               ("ASMX @0",3,"UNKNOWN COMMAND"),("DISASM 12345",54,"MONITOR SYNTAX")]
        m=Hack();steps=0
        for cmd,result,expected in cases:
            m.pc=labels['SHELL_DISPATCH'];m.ram[157]=len(cmd);m.ram[158]=0
            m.ram[160:184]=[ord(c) for c in cmd]+[0]*(24-len(cmd))
            m.ram[188]=0;m.ram[192:233]=[0xdead]*41
            for i in range(10000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==labels['SHELL_START_OUTPUT']:break
            else:raise AssertionError(("timeout",cmd,m.pc))
            queue=m.ram[192:233];actual="".join(chr(c) for c in queue[:queue.index(0)])
            assert (m.ram[188],actual)==(result,"\n"+expected+"\nATLAS> "),(cmd,m.ram[188],actual)
        print(f"PASS native monitor shell {len(cases)} commands, {steps} instructions, ROM {len(rom)} words; old profile {old['rom_words']} words")
if __name__=="__main__":main()
