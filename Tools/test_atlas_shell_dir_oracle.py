#!/usr/bin/env python3
"""Independent Hack oracle for paginated cached validated directory listing."""
from pathlib import Path
import tempfile,struct
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlasfs import build_image
from test_atlas_console_oracle import ConsoleOracle
from test_atlas_shell_oracle import tick, screen_text
from test_atlas_shell_fs_oracle import command

def install_cache(m,names):
    m.ram[189]=1;m.ram[44]=8;m.ram[47]=len(names);m.ram[245]=len(names)
    for i,name in enumerate(names):
        raw=name.encode()
        m.ram[6912+9*i]=len(raw)
        m.ram[6913+9*i:6921+9*i]=struct.unpack("<8H",raw.ljust(16,b"\0"))

def finish(m,rom,labels,count,outcome):
    for _ in range(600):
        tick(m,rom,labels)
        if m.ram[155]==1 and m.ram[187]==count and not m.ram[146]:break
    else:raise AssertionError("directory paging budget")
    assert m.ram[188]==outcome

def cache_from_parser(rom,labels,names,corrupt=False):
    image=build_image({name:b"" for name in names})
    h=struct.unpack_from("<256H",image)
    m=Hack()
    m.ram[44]=7;m.ram[45:50]=[h[4],h[6],h[7],h[8],h[9]]
    m.ram[54:58]=[1,h[7],h[8],0];m.ram[244]=6912;m.ram[245]=0;m.ram[9216]=0xcafe
    for lba in range(1,h[6]+1):
        m.ram[3840:4096]=struct.unpack_from("<256H",image,lba*512)
        if corrupt and lba==h[6]:m.ram[3855]=1
        m.pc=labels["DIR_PARSE"]
        for _ in range(200000):
            m.step(rom[m.pc])
            if m.pc in (labels["DIR_SUBMIT"],labels["KEY_POLL"]):break
        else:raise AssertionError("directory cache parser budget")
        if m.pc==labels["KEY_POLL"]:break
    if corrupt:assert m.ram[44]==4 and m.ram[245]==0
    else:
        assert m.ram[44]==8 and m.ram[245]==len(names) and m.ram[244]==6912+9*len(names)
        for i,name in enumerate(sorted(names)):
            assert m.ram[6912+9*i]==len(name)
            assert struct.pack("<8H",*m.ram[6913+9*i:6921+9*i])==name.encode().ljust(16,b"\0")
    assert m.ram[9216]==0xcafe

def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell_dir=True)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        for plus in (False,True):
            m=ConsoleOracle(plus);m.ram[20]=2 if plus else 1
            m.active()[:1024]=[0xa55a]*1024
            inactive=m.screen if plus else m.external;inactive[:]=[0x5aa5]*8192
            tick(m,words,labels)
            command(m,words,labels,"DIR");finish(m,words,labels,1,10)
            screen_text(m,1,0,"MOUNT FIRST")
            install_cache(m,[f"F{i:03}" for i in range(17)])
            command(m,words,labels,"DIR");assert m.ram[155]==8
            finish(m,words,labels,2,16)
            for i in range(16):screen_text(m,i,0,f"F{i:03}")
            screen_text(m,16,0,"MORE");screen_text(m,17,0,"ATLAS> ")
            assert m.ram[246]==16
            command(m,words,labels,"MORE");finish(m,words,labels,3,16)
            screen_text(m,0,0,"F016");screen_text(m,1,0,"ATLAS> ")
            assert m.ram[246]==17
            command(m,words,labels,"MORE");finish(m,words,labels,4,17)
            screen_text(m,2,0,"END OF DIRECTORY")
            install_cache(m,[]);command(m,words,labels,"DIR");finish(m,words,labels,5,18)
            screen_text(m,4,0,"EMPTY DIRECTORY")
            assert m.active()[:1024]==[0xa55a]*1024 and inactive==[0x5aa5]*8192 and m.bank==0
        for names in ([],["A"],[f"F{i:03}" for i in range(17)],[f"F{i:03}ABCDEFGHIJKL" for i in range(256)]):
            cache_from_parser(words,labels,names)
        cache_from_parser(words,labels,[f"F{i:03}" for i in range(17)],True)
        print("PASS 15 directory-cache/page oracle scenarios (both modes, max256 cache)")
if __name__=="__main__":main()
