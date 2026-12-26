#!/usr/bin/env python3
"""Fast independent assembled lookup parser regression, no MMIO emulation."""
from pathlib import Path
import tempfile,struct
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlasfs import build_image, parse_image


def query_words(name_bytes):
    if len(name_bytes)>16:raise ValueError("test query too long")
    return struct.unpack("<8H",name_bytes.ljust(16,b"\0"))


def check_lookup(rom,symbols,image,name,expected,expected_entry=None,query_length=None):
    machine=Hack()
    h=struct.unpack_from("<256H",image)
    machine.ram[44]=7
    machine.ram[45:50]=[h[4],h[6],h[7],h[8],h[9]]
    machine.ram[54:58]=[1,h[7],h[8],0]
    machine.ram[92]=1
    machine.ram[115:123]=query_words(name)
    machine.ram[123]=len(name) if query_length is None else query_length
    for lba in range(1,h[6]+1):
        assert machine.ram[54]==lba
        machine.ram[3840:4096]=struct.unpack_from("<256H",image,lba*512)
        machine.pc=symbols["DIR_PARSE"]
        for _ in range(200000):
            machine.step(rom[machine.pc])
            if machine.pc in (symbols["DIR_SUBMIT"],symbols["KEY_POLL"]):break
        else:raise AssertionError("lookup parser instruction budget")
        if machine.pc==symbols["KEY_POLL"]:break
    assert machine.ram[44]==expected,f"lookup {name!r}: status {machine.ram[44]} expected {expected}"
    if expected==9:
        e=expected_entry
        assert machine.ram[110:115]==[e.first_lba,e.sectors,e.size_bytes&0xffff,e.size_bytes>>16,e.checksum]
    else:assert machine.ram[110:115]==[0]*5
    if expected==4:assert machine.ram[45:50]==[0]*5


def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,lookup=True)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        symbols=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        files={f"F{i:03}":bytes(i) for i in range(20)}
        files.update({"A":b"ABC","AZ":bytes(65537),"EMPTY":b"","LONG-ABCDEFGHIJK":b"xy"})
        image=build_image(files)
        volume=parse_image(image)
        count=0
        for e in volume.entries:
            check_lookup(words,symbols,image,e.name.encode(),9,e);count+=1
        for name in (b"NOPE",b"az",b"A\x00X",b"F",b"F999"):
            check_lookup(words,symbols,image,name,10);count+=1
        # A match in the first directory sector must not be published if
        # a later sector fails complete directory validation.
        bad=bytearray(image);bad[1024+20]^=1
        check_lookup(words,symbols,bad,b"A",4);count+=1
        # Dispatch validation and snapshot: no disk request on invalid
        # length, and subsequent caller modifications cannot retarget lookup.
        for length in (0,17,0xffff,1):
            m=Hack();m.ram[44]=8;m.ram[43]=3;m.ram[20]=2;m.ram[31]=2
            m.ram[93]=length;m.ram[94:102]=query_words(b"A");m.ram[45:50]=[4,1,1,2,0]
            m.pc=symbols["FS_STEP"]
            for _ in range(1000):
                m.step(words[m.pc])
                if m.pc==symbols["KEY_POLL"]:break
            else:raise AssertionError("lookup dispatch did not yield")
            if length==1:
                assert m.ram[44]==7 and m.ram[27]==1 and m.ram[28]==1
                assert m.ram[115:123]==list(query_words(b"A")) and m.ram[123]==1
            else:
                assert m.ram[44]==5 and m.ram[27]==0 and m.ram[110:115]==[0]*5
            count+=1
        print(f"PASS {count} lookup fixtures, independent Hack oracle")

if __name__=="__main__":main()
