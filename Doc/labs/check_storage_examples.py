#!/usr/bin/env python3
"""Offline book lab: exact header bytes, host reference and actual Hack ATX interpreter.

No MMIO, media, connected board or native Jack runtime calls.
"""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Software/tools"), str(ROOT/"Tools")]
from atlasfs import build_image, parse_image, FormatError
from atlas_program import run, ProgramError
from hack_ref import Hack
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_program_guest import Guarded, check

def make_volume():
    # Literal bytes independently specified in the chapter.
    atx = bytes.fromhex("41 54 58 31 01 00 10 00 04 00 00 00 04 00 00 00 "
                       "01 00 15 00 01 00 15 00 05 00 00 00 00 00 00 00")
    v = build_image({"HELLO.TXT": b"ABC", "SUM.ATX": atx})
    assert len(v) == 2048
    word = lambda offset,n: struct.unpack_from(f"<{n}H", v, offset)
    assert word(0,11) == (0x5441,0x5346,1,1,4,1,1,2,2,0xb967,0x9f06)
    assert word(512,16) == (1,9,0x4548,0x4c4c,0x2e4f,0x5854,0x54,0,0,0,
                            2,1,3,0,0x4284,0)
    assert word(544,16) == (1,7,0x5553,0x2e4d,0x5441,0x58,0,0,0,0,
                            3,1,32,0,0x85e3,0)
    assert v[1024:1536] == b"ABC"+bytes(509)
    assert v[1536:] == atx+bytes(480)
    volume = parse_image(v)
    assert [(e.name,e.first_lba,e.size_bytes) for e in volume.entries] == [
           ("HELLO.TXT",2,3),("SUM.ATX",3,32)]
    assert volume.entries[1].data==atx
    result = run(atx)
    assert (result.value,result.output,result.steps)==(42,b"",4)
    bad = bytearray(v)
    bad[1024] ^= 1
    try:
        parse_image(bad)
    except FormatError:
        pass
    else:
        raise AssertionError("corrupt payload accepted")
    return atx

def verify_assembly(temp):
    src=ROOT/"Doc/labs/sector_header_request.asm"
    out=temp/"request.hack"
    subprocess.run([sys.executable,str(ROOT/"Software/tools/hackasm.py"),
                    str(src),"-o",str(out)],check=True)
    words=[int(line,2) for line in out.read_text().splitlines()]
    class Trace(Hack):
        def __init__(self):
            super().__init__()
            self.stores=[]
        def write(self,address,value):
            self.stores.append((address,value&65535))
            super().write(address,value)
    for command, status, expected in ((0,0,True),(0,2,True),(1,0,False),(0,1,False)):
        m=Trace()
        m.ram[27:32]=[command,0x1234,0x5678,500,status]
        for _ in range(100):
            if m.pc==len(words):
                break
            m.step(words[m.pc])
        else:
            raise AssertionError("fragment did not terminate")
        assert m.stores==([(28,0),(29,0),(30,0),(27,1)] if expected else [])
    print(f"PASS {len(words)} ASM words, four request cases, exact publish order")

def verify_jack(temp):
    src=ROOT/"Software/atlas16/src/main/java"
    target=temp/"classes";target.mkdir()
    jack=temp/"StorageProbe.jack"
    shutil.copyfile(ROOT/"Doc/labs/StorageProbe.jack",jack)
    compiler=(["javac","--release","17"] if shutil.which("javac") else
              ["java","-m","jdk.compiler/com.sun.tools.javac.Main","-source","17","-target","17"])
    subprocess.run(compiler+["-d",str(target),*map(str,sorted(src.rglob("*.java")))],check=True)
    subprocess.run(["java","-cp",str(target),"br.com.natalnetwork.atlas16.Main","jack",str(jack)],check=True)
    expected="""
function StorageProbe.ready 0
push constant 27
call Memory.peek 1
push constant 0
eq
push constant 31
call Memory.peek 1
push constant 2
eq
and
return
function StorageProbe.firstWord 0
call StorageProbe.ready 0
not
if-goto StorageProbe_L1
push constant 3840
call Memory.peek 1
return
goto StorageProbe_L2
label StorageProbe_L1
label StorageProbe_L2
push constant 0
return
""".strip().splitlines()
    actual=jack.with_suffix(".vm").read_text().splitlines()
    assert actual==expected,"\n".join(actual)
    print(f"PASS Jack host compilation, {len(actual)} VM lines; no runtime/link claim")

def main():
    atx=make_volume()
    with tempfile.TemporaryDirectory() as td:
        temp=Path(td)
        verify_assembly(temp)
        build_boot(temp/"rom",program=True)
        rom=[int(line,16) for line in (temp/"rom/atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((temp/"rom/atlas_boot.asm").read_text().splitlines())
        guest=Guarded()
        check(guest,rom,labels,atx)
        assert guest.ram[9217:9221]==[1,42,0,4]
        print("PASS exact 2048-byte AtlasFS image, ATX1 reference and real assembled guest result 42/4 steps")
        if "--jack" in sys.argv:
            verify_jack(temp)

if __name__=="__main__":
    main()
