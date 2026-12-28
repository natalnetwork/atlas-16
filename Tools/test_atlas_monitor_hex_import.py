#!/usr/bin/env python3
"""Native hexadecimal program word ingestion, using linked shell and write guards."""
from pathlib import Path
import tempfile
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_monitor_symbols import Machine
def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);build_boot(p,monitor_import=True)
        rom=[int(w,16) for w in (p/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        m=Machine();steps=0
        def run(start,end):
            nonlocal steps
            m.pc=labels[start]
            for _ in range(10000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==labels[end]:return
            raise AssertionError(("timeout",m.pc))
        run("SHELL_INIT","KEY_POLL")
        count=0
        def cmd(line,status,text,word=None):
            nonlocal count
            m.program_writes.clear();m.ram[157]=len(line);m.ram[158]=0
            m.ram[160:184]=[ord(c) for c in line]+[0]*(24-len(line))
            m.ram[192:233]=[0xdead]*41
            run("SHELL_DISPATCH","SHELL_START_OUTPUT")
            out=m.ram[192:233];actual="".join(chr(c) for c in out[:out.index(0)])
            assert (m.ram[188],actual)==(status,"\n"+text+"\nATLAS> "),(line,m.ram[188],actual)
            if word is not None:
                assert m.program_writes==[(14200+count,word)] and m.ram[14624+count]==0
                count+=1
            else:assert not m.program_writes
            assert m.ram[14140]==count
        for word in (0,0x7fff,0xea87,0xfdd1,0xec10,0x6000):
            cmd(f"PUTHEX {word:04x}",56,f"0x{word:04X}",word)
        cmd("puthex 0x002a",56,"0x002A",42)
        for s in ("8000","FFFF","DFFF","123","12345","Q123","0xZZZZ"):
            cmd("PUTHEX "+s,54,"MONITOR SYNTAX")
        cmd("LIST 3",57,"D=M+1;JGT")
        for i in range(count,128):cmd(f"PUTHEX {i:04X}",56,f"0x{i:04X}",i)
        cmd("PUTHEX 1234",60,"MONITOR FULL")
        m.ram[14140]=129;count=129;cmd("PUTHEX 1234",61,"MONITOR RANGE")
        print(f"PASS native PUTHEX staging, invalid encodings and full/corrupt bounds, {steps} retirements, {len(rom)} ROM words")
if __name__=="__main__":main()
