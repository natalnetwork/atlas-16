#!/usr/bin/env python3
"""Independent Hack instruction oracle for the assembled guest console.
The minimal bank adapter below is test-only; actual RTL exercises the
real CPU window/DDR path separately.
"""
from pathlib import Path
import tempfile,random
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlas_console_font import font_words

BANK_CTRL=0x6430
class ConsoleOracle(Hack):
    def __init__(self,plus):
        super().__init__()
        self.plus=plus
        self.bank=0
        self.external=[0]*8192
    def read(self,address):
        if self.plus and address==BANK_CTRL:return self.bank
        if self.plus and 0x7000<=address<=0x7fff:return self.external[self.bank*4096+address-0x7000]
        return super().read(address)
    def write(self,address,value):
        if self.plus and address==BANK_CTRL:
            assert value in (0,1)
            self.bank=value
        elif self.plus and 0x7000<=address<=0x7fff:
            self.external[self.bank*4096+address-0x7000]=value&0xffff
        else:super().write(address,value)
    def active(self):
        return self.external if self.plus else self.screen

def run(m,rom,labels,start,budget=150000):
    m.pc=labels[start]
    for steps in range(budget):
        m.step(rom[m.pc])
        if m.pc==labels["KEY_POLL"]:return steps+1
    raise AssertionError(f"console oracle budget {start}")

def put(m,rom,labels,code,status=2):
    m.ram[145]=code;m.ram[146]=1
    steps=run(m,rom,labels,"CONSOLE_STEP")
    assert m.ram[146]==0 and m.ram[147]==status
    assert m.bank==0
    return steps

def paint(words,row,col,code):
    for yy in range(8):
        words[(32+row*8+yy)*32+col]=font_words()[(code-32)*8+yy]

def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,console=True)
        rom=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        rng=random.Random(2430);count=0
        assert font_words()[(ord("A")-32)*8:(ord("A")-32)*8+8]==[14,17,17,31,17,17,17,0]
        assert font_words()[(ord("a")-32)*8:(ord("a")-32)*8+8]!=font_words()[(ord("A")-32)*8:(ord("A")-32)*8+8]
        for plus in (False,True):
            m=ConsoleOracle(plus);m.ram[20]=2 if plus else 1;m.ram[6912]=0xcafe
            m.active()[:1024]=[0xa55a]*1024
            inactive=m.screen if plus else m.external;inactive[:]=[0x5aa5]*8192
            expected=m.active().copy()
            run(m,rom,labels,"CONSOLE_STEP")
            assert m.ram[142]==2 and m.ram[143:145]==[7,0]
            assert m.ram[6144:6912]==font_words()
            for col,ch in enumerate("ATLAS> "):paint(expected,0,col,ord(ch))
            assert m.active()==expected
            for code in range(32,128):
                row=rng.randrange(27);col=rng.randrange(32)
                m.ram[143:145]=[col,row]
                put(m,rom,labels,code)
                paint(expected,row,col,code)
                assert m.active()==expected
                assert m.ram[143:145]==([0,row+1] if col==31 else [col+1,row])
                count+=1
            m.ram[143:145]=[7,12];put(m,rom,labels,8);paint(expected,12,6,32)
            assert m.ram[143:145]==[6,12] and m.active()==expected
            put(m,rom,labels,13);assert m.ram[143:145]==[0,12]
            put(m,rom,labels,10);assert m.ram[143:145]==[0,13]
            put(m,rom,labels,0xffff);paint(expected,13,0,127);assert m.active()==expected
            m.ram[143:145]=[32,0];put(m,rom,labels,65,3);assert m.active()==expected
            m.ram[143:145]=[0,28];put(m,rom,labels,65,3);assert m.active()==expected
            m.ram[143:145]=[31,27];steps=put(m,rom,labels,90)
            expected[1024:]=[0]*7168
            assert m.active()==expected and m.ram[143:145]==[0,0]
            assert inactive==[0x5aa5]*8192 and m.ram[6912]==0xcafe
            # New command arrives immediately after an empty request read.
            m.ram[145]=ord("Q");m.pc=labels["CONSOLE_STEP"];posted=False
            for _ in range(1000):
                instruction=rom[m.pc]
                if not posted and instruction==0xfc10 and m.a==146:
                    m.step(instruction);m.ram[146]=1;posted=True
                else:m.step(instruction)
                if m.pc==labels["KEY_POLL"]:break
            else:raise AssertionError("late console command did not yield")
            assert posted and m.ram[146]==1
            run(m,rom,labels,"CONSOLE_STEP");paint(expected,0,0,ord("Q"))
            assert m.active()==expected and m.ram[146]==0
            count+=8
            print(f"{'Hack+' if plus else 'Classic'}: clear {steps} oracle instructions (not hardware timing)")
        print(f"PASS {count} console oracle fixtures")
if __name__=="__main__":main()
