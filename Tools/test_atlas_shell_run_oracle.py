"""Actual assembled RUN shell via independent CPU; filesystem results driven explicitly."""
import tempfile,struct
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_console_oracle import ConsoleOracle
from test_atlas_shell_oracle import tick,screen_text
from test_atlas_shell_fs_oracle import command,fs_result,data_result
from test_atlas_program import image

def finish(m,rom,labels,outcome):
    for _ in range(650):
        tick(m,rom,labels)
        if m.ram[155]==1 and m.ram[187]==1 and not m.ram[146]:break
    else: raise AssertionError("RUN response did not complete")
    assert m.ram[188]==outcome,(m.ram[188],outcome)
    assert m.ram[157:159]==[0,0]
def start(rom,labels,plus=True,mounted=True):
    m=ConsoleOracle(plus);m.ram[20]=2 if plus else 1;tick(m,rom,labels)
    if mounted:m.ram[189]=1;m.ram[44]=8
    m.ram[9668]=0xbeef
    return m
def request(m,rom,labels,text="run a.atx"):
    command(m,rom,labels,text)
    assert m.ram[43]==3 and m.ram[155]==5
    assert m.ram[93]==5 and struct.pack("<8H",*m.ram[94:102])==b"A.ATX"+b"\x00"*11
    fs_result(m,rom,labels,9);assert m.ram[43]==4 and m.ram[155]==6
def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell_run=True)
        rom=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        count=0
        for plus in (False,True):
            m=start(rom,labels,plus,False);command(m,rom,labels,"RUN A.ATX")
            finish(m,rom,labels,10);screen_text(m,1,0,"MOUNT FIRST")
            assert m.ram[43]==0 and m.ram[9217:9221]==[0]*4
            count+=1
        good=image([(1,65),(17,0),(1,66),(17,0),(1,0xface),(0,0)])
        for raw,expected,status,msg in [
            (good,19,1,"RUN OK 0xFACE"),
            (image([(1,0),(0,0)]),19,1,"RUN OK 0x0000"),
            (b"not ATX",20,2,"ATX FORMAT"),
            (image([(1,65),(17,0),(2,0)]),21,3,"ATX STACK"),
            (image([(1,1)]),22,4,"ATX PC"),
            (image([(13,0)],budget=10),23,5,"ATX BUDGET"),
            (image([(1,65),(17,0),(1,31),(17,0),(1,0),(0,0)]),24,6,"ATX OUTPUT")]:
            m=start(rom,labels);request(m,rom,labels)
            data_result(m,rom,labels,raw);finish(m,rom,labels,expected)
            assert m.ram[9217]==status and m.ram[189]==1
            if raw==good:
                screen_text(m,1,0,"AB");screen_text(m,2,0,msg);assert m.ram[9218]==0xface
            else:
                screen_text(m,1,0,msg)
                if status!=1:assert m.ram[9218:9221]==[0]*3
            assert m.ram[9668]==0xbeef and m.bank==0
            count+=1
        for text,expected in [("RUN",11),("RUN ../X",11),("RUN  A",11)]:
            m=start(rom,labels);m.ram[9217:9221]=[1,123,1,2]
            command(m,rom,labels,text);finish(m,rom,labels,expected)
            assert m.ram[43]==0 and m.ram[9217:9221]==[0]*4
            count+=1
        for fsstat,expected in [(10,9),(13,12),(4,13)]:
            m=start(rom,labels);m.ram[9217:9221]=[1,123,1,2]
            command(m,rom,labels,"RUN A.ATX")
            if fsstat!=10:fs_result(m,rom,labels,9)
            fs_result(m,rom,labels,fsstat);finish(m,rom,labels,expected)
            assert m.ram[9217:9221]==[0]*4
            count+=1
        m=start(rom,labels);request(m,rom,labels);data_result(m,rom,labels,good);finish(m,rom,labels,19)
        m.ram[187]=0;command(m,rom,labels,"TYPE A.ATX");fs_result(m,rom,labels,9)
        data_result(m,rom,labels,b"TEXT");finish(m,rom,labels,7)
        screen_text(m,4,0,"TEXT");count+=1
        print(f"PASS {count} RUN oracle scenarios, ROM {len(rom)} words")
if __name__=="__main__":main()
