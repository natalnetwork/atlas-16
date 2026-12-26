#!/usr/bin/env python3
"""Fast independent Hack oracle for the assembled directory parser.
Full actual CPU/sector transport integration is tested separately by
test_atlas_os_boot.py --directory. No I/O is modeled or performed here.
"""
from pathlib import Path
import tempfile
import struct
import random

from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlasfs import build_image, parse_image, FormatError
from atlasfs_dir_fixtures import cases, directory_checksum, put_word


def check_parser(rom, symbols, image, expected):
    machine=Hack()
    h=struct.unpack_from("<256H",image)
    machine.ram[44]=7
    machine.ram[45:50]=[h[4],h[6],h[7],h[8],h[9]]
    machine.ram[54:58]=[1,h[7],h[8],0]
    max_steps=0
    for lba in range(1,h[6]+1):
        assert machine.ram[54]==lba
        machine.ram[3840:4096]=struct.unpack_from("<256H",image,lba*512)
        machine.pc=symbols["DIR_PARSE"]
        for steps in range(1,200001):
            machine.step(rom[machine.pc])
            if machine.pc in (symbols["DIR_SUBMIT"],symbols["KEY_POLL"]):
                break
        else:raise AssertionError("directory parser instruction budget")
        max_steps=max(max_steps,steps)
        if machine.pc==symbols["KEY_POLL"]:
            break
    if machine.ram[44]!=expected:
        raise AssertionError(f"status {machine.ram[44]} expected {expected}")
    if expected==8:
        assert machine.ram[55]==0 and machine.ram[56]==h[4] and machine.ram[57]==h[9]
    else:
        assert machine.ram[45:50]==[0]*5
    return max_steps


def main():
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,directory=True)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        symbols=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        count=0
        for name,expected,img in cases():
            if expected==3:continue  # host READ error is an RTL integration case
            try:
                parse_image(img)
                host_expected=8
            except FormatError:
                host_expected=4
            assert host_expected==expected,name
            try:check_parser(words,symbols,img,expected)
            except AssertionError as exc:raise AssertionError(f"{name}: {exc}") from exc
            count+=1
        rng=random.Random(12345)
        for _ in range(24):
            files={}
            for i in range(rng.randrange(1,35)):
                name=f"{i:02}"+''.join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.") for _ in range(rng.randrange(0,15)))
                size=rng.choice([0,1,511,512,513,32767,32768,32769,65535,65536,65537])
                files[name]=bytes(size)
            check_parser(words,symbols,build_image(files),8)
            count+=1
        # Edge arithmetic: largest legal image / 32-bit length, plus explicit
        # ceil overflow (0x00FFFFFF requires 32768 sectors).
        max_image=build_image({"MAX":bytes(32765*512)})
        check_parser(words,symbols,max_image,8);count+=1
        too_big=bytearray(build_image({"A":b"X"}))
        put_word(too_big,256+12,0xffff)
        put_word(too_big,256+13,255)
        directory_checksum(too_big)
        check_parser(words,symbols,too_big,4);count+=1
        # Check canonical 16-byte and prefix names (shorter sorts first), and
        # compare corrupted metadata to the independent host validator.
        base=build_image({"0":b"", "A":b"", "A-":b"", "A-._0123456789AZ":b"",
                          "AZ":b"X", "B0":b"Y"*513, "ZZ":b""})
        check_parser(words,symbols,base,8);count+=1
        for _ in range(120):
            damaged=bytearray(base)
            entry=rng.randrange(16)
            # Do not mutate active file checksum (data integrity is deferred).
            offsets=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,15] if entry<7 else list(range(16))
            offset=rng.choice(offsets)
            # Avoid modifying name fields into a longer valid file extent
            # while leaving data checksum semantically out of scope.
            put_word(damaged,256+entry*16+offset,rng.randrange(65536))
            directory_checksum(damaged)
            try:
                parse_image(damaged)
                expected=8
            except FormatError:
                expected=4
            check_parser(words,symbols,damaged,expected)
            count+=1
        # Dispatch must not drop an owned sector read on an overlapping
        # filesystem command while a header or directory is active.
        for state, command in ((1,2),(7,1),(7,2)):
            m=Hack()
            m.ram[43]=command;m.ram[44]=state;m.ram[31]=1
            m.pc=symbols["FS_STEP"]
            for _ in range(1000):
                m.step(words[m.pc])
                if m.pc==symbols["KEY_POLL"]:break
            else:raise AssertionError("overlap dispatch did not yield")
            assert m.ram[43]==0 and m.ram[44]==state and m.ram[31]==1
            count+=1
        dense=build_image({f"{i:02}ABCDEFGHIJKLMN":bytes(65535-i) for i in range(16)})
        steps=check_parser(words,symbols,dense,8)
        count+=1
        print(f"Dense 16-name sector fixture: {steps} oracle instructions (not hardware timing)")
        print(f"PASS {count} assembled directory parser fixtures, independent Hack oracle")

if __name__=="__main__":main()
