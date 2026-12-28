#!/usr/bin/env python3
"""Independent Hack instruction oracle for keyboard -> guest shell -> console."""
from pathlib import Path
import tempfile,argparse
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_console_oracle import ConsoleOracle, run
from atlas_console_font import font_words

def tick(m,rom,labels):
    return run(m,rom,labels,"CONSOLE_STEP")

def key(m,rom,labels,code):
    m.ram[24]=(m.ram[24]+1)&0xffff;m.ram[25]=code
    for _ in range(100):
        tick(m,rom,labels)
        if m.ram[156]==m.ram[24] and not m.ram[146] and m.ram[147]!=1:return
    raise AssertionError("shell key budget")

def type_text(m,rom,labels,text):
    for ch in text:key(m,rom,labels,ord(ch))

def response(m,rom,labels,count,outcome):
    for _ in range(100):
        tick(m,rom,labels)
        if m.ram[155]==1 and m.ram[187]==count and not m.ram[146]:break
    else:raise AssertionError("shell response budget")
    assert m.ram[188]==outcome and m.ram[157:159]==[0,0]

def screen_text(m,row,col,text):
    for i,ch in enumerate(text):
        for y in range(8):
            addr=(32+row*8+y)*32+col+i
            assert m.active()[addr]==font_words()[(ord(ch)-32)*8+y],(row,col+i,ch)

def main():
    p=argparse.ArgumentParser();p.add_argument("--compact",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell=True,shell_compact=a.compact)
        rom=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        count=0
        for plus in (False,True):
            m=ConsoleOracle(plus);m.ram[20]=2 if plus else 1
            tick(m,rom,labels);assert m.ram[142]==2 and m.ram[155]==1
            screen_text(m,0,0,"ATLAS> ")
            type_text(m,rom,labels,"hE");key(m,rom,labels,129);type_text(m,rom,labels,"eLP")
            assert m.ram[157]==4
            screen_text(m,0,7,"heLP")
            key(m,rom,labels,128);response(m,rom,labels,1,1)
            screen_text(m,1,0,"HELP VERSION");screen_text(m,2,0,"ATLAS> ")
            type_text(m,rom,labels,"version");key(m,rom,labels,13)
            # New events during a response have no queue and are discarded.
            m.ram[24]+=3;m.ram[25]=ord("Z")
            response(m,rom,labels,2,2)
            assert m.ram[156]==m.ram[24]
            screen_text(m,3,0,"ATLAS OS 0.1");screen_text(m,4,0,"ATLAS> ")
            key(m,rom,labels,ord("x"))
            for _ in range(4):tick(m,rom,labels)
            assert m.ram[157]==1
            key(m,rom,labels,130);assert m.ram[157]==1
            key(m,rom,labels,ord("x"));key(m,rom,labels,8)
            screen_text(m,4,7,"x ")
            key(m,rom,labels,128);response(m,rom,labels,3,3)
            screen_text(m,5,0,"UNKNOWN COMMAND");screen_text(m,6,0,"ATLAS> ")
            type_text(m,rom,labels,"AB"*13);assert m.ram[157]==24 and m.ram[158]==1
            key(m,rom,labels,129);assert m.ram[157]==23 and m.ram[158]==1
            key(m,rom,labels,128);response(m,rom,labels,4,4)
            screen_text(m,7,0,"LINE TOO LONG");screen_text(m,8,0,"ATLAS> ")
            key(m,rom,labels,10);response(m,rom,labels,5,5)
            screen_text(m,9,0,"ATLAS> ")
            assert m.bank==0
            count+=9
        print(f"PASS {count} shell oracle scenarios (both modes)")
if __name__=="__main__":main()
