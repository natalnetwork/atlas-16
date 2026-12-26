#!/usr/bin/env python3
"""Independent oracle for native shell/filesystem command sequencing.
Filesystem results explicitly driven here; full CPU/sector transport
integration is tested separately.
"""
from pathlib import Path
import tempfile,struct
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_console_oracle import ConsoleOracle
from test_atlas_shell_oracle import tick, key, type_text, response, screen_text

def command(m,rom,labels,text):
    type_text(m,rom,labels,text);key(m,rom,labels,128)

def fs_result(m,rom,labels,status):
    m.ram[43]=0;m.ram[44]=status;tick(m,rom,labels)

def data_result(m,rom,labels,data):
    padded=data+b"\0"*(len(data)%2)
    m.ram[4096:4096+len(padded)//2]=struct.unpack(f"<{len(padded)//2}H",padded)
    m.ram[131]=len(data)
    fs_result(m,rom,labels,12)

def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell_fs=True)
        rom=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        count=0
        for plus in (False,True):
            m=ConsoleOracle(plus);m.ram[20]=2 if plus else 1;tick(m,rom,labels)
            command(m,rom,labels,"type A");response(m,rom,labels,1,10);screen_text(m,1,0,"MOUNT FIRST")
            command(m,rom,labels,"mount")
            assert m.ram[155]==3 and m.ram[43]==1
            if not plus:
                fs_result(m,rom,labels,3);response(m,rom,labels,2,8)
                screen_text(m,3,0,"STORAGE UNAVAILABLE");assert m.ram[189]==0
                count+=2;continue
            fs_result(m,rom,labels,2)
            assert m.ram[155]==4 and m.ram[43]==2
            fs_result(m,rom,labels,8);response(m,rom,labels,2,6)
            screen_text(m,3,0,"MOUNT OK");assert m.ram[189]==1
            command(m,rom,labels,"type abc-2.txt")
            assert m.ram[93]==9 and struct.pack("<8H",*m.ram[94:102])==b"ABC-2.TXT"+b"\0"*7
            assert m.ram[155]==5 and m.ram[43]==3
            fs_result(m,rom,labels,9);assert m.ram[155]==6 and m.ram[43]==4
            data_result(m,rom,labels,b"Hello\nWorld")
            response(m,rom,labels,3,7);screen_text(m,5,0,"Hello");screen_text(m,6,0,"World")
            command(m,rom,labels,"TYPE MISSING")
            fs_result(m,rom,labels,10);response(m,rom,labels,4,9);screen_text(m,8,0,"NOT FOUND")
            command(m,rom,labels,"TYPE B");fs_result(m,rom,labels,9)
            data_result(m,rom,labels,b"A\x01B")
            response(m,rom,labels,5,7);screen_text(m,10,0,"A\x7fB")
            command(m,rom,labels,"TYPE LARGE");fs_result(m,rom,labels,9)
            fs_result(m,rom,labels,13);response(m,rom,labels,6,12);screen_text(m,12,0,"FILE TOO LARGE")
            command(m,rom,labels,"TYPE EMPTY");fs_result(m,rom,labels,9)
            data_result(m,rom,labels,b"");response(m,rom,labels,7,7);screen_text(m,14,0,"ATLAS> ")
            command(m,rom,labels,"TYPE ../X");response(m,rom,labels,8,11)
            screen_text(m,15,0,"INVALID NAME");assert m.ram[43]==0 and m.ram[189]==1
            command(m,rom,labels,"TYPE BAD");fs_result(m,rom,labels,9);fs_result(m,rom,labels,4)
            response(m,rom,labels,9,13);screen_text(m,17,0,"READ ERROR")
            assert m.ram[189]==0
            count+=9
        print(f"PASS {count} shell filesystem oracle scenarios")
if __name__=="__main__":main()
