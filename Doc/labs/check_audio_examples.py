#!/usr/bin/env python3
"""Check the textbook's audio listings, without a board, playback or live RAM.

The Hack oracle records MMIO writes and supplies deliberately synthetic status
responses; real RTL timing is tested independently by Hardware/tb_atlas_sound
and Hardware/tb_atlas_audio_top. Java is optional for the Jack-to-VM check.
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools"))
from hack_ref import Hack

REG = {r["name"]: r["address"] for r in
       json.loads((ROOT / "Spec/memory_map.json").read_text())["registers"]}

class Fixture(Hack):
    def __init__(self, terminal_status=4):
        super().__init__()
        self.stores = []
        self.status = [2, 2, terminal_status, terminal_status]
        self.mmio = set(REG[n] for n in REG if n.startswith(("SQ", "PCM"))) | {
            REG["BANK_CTRL"], 0x7400, 0x7401}

    def write(self, address, value):
        if address in self.mmio:
            self.stores.append((address, value & 0xFFFF))
        else:
            super().write(address, value)

    def read(self, address):
        if address == REG["PCM0_STATUS"]:
            return self.status.pop(0)
        return super().read(address)

def run(words, terminal_status=4):
    machine = Fixture(terminal_status)
    for _ in range(1000):
        machine.step(words[machine.pc])
        if machine.pc == len(words)-2:
            return machine
    raise AssertionError("example did not reach HALT")

def check_vm(temp):
    src = ROOT/"Software/atlas16/src/main/java"
    target = temp/"classes"
    target.mkdir()
    jack = temp/"AudioProbe.jack"
    shutil.copyfile(ROOT/"Doc/labs/AudioProbe.jack", jack)
    if shutil.which("javac"):
        compiler = ["javac", "--release", "17"]
    else:
        # Some Java 21 runtimes include jdk.compiler but omit its launcher
        # and ct.sym. This checks source/target syntax, not JDK17 API usage.
        compiler = ["java", "-m", "jdk.compiler/com.sun.tools.javac.Main",
                    "-source", "17", "-target", "17"]
    subprocess.run(compiler+["-d",str(target),*map(str, sorted(src.rglob("*.java")))],check=True)
    subprocess.run(["java","-cp",str(target),"br.com.natalnetwork.atlas16.Main","jack",str(jack)],check=True)
    expected=[]
    for name,pairs in (("start",[(25345,0),(25344,25000),(25345,3)]),
                       ("stop",[(25345,0),(25344,0)])):
        expected.append(f"function AudioProbe.{name} 0")
        for a,v in pairs:
            expected.extend([f"push constant {a}",f"push constant {v}",
                             "call Memory.poke 2","pop temp 0"])
        expected.extend(["push constant 0","return"])
    assert jack.with_suffix(".vm").read_text().splitlines()==expected
    print(f"PASS Jack host compilation, {len(expected)} VM lines; no runtime/link claim")

def main():
    with tempfile.TemporaryDirectory() as d:
        temp=Path(d)
        programs=[]
        for name in ("audio_register_probe","pcm_byte_probe"):
            out=temp/(name+".hack")
            subprocess.run([sys.executable,str(ROOT/"Software/tools/hackasm.py"),
                            str(ROOT/"Doc/labs"/(name+".asm")),"-o",str(out)],check=True)
            programs.append([int(line,2) for line in out.read_text().splitlines()])
        sq,pcm=programs
        def writes(pairs):
            return [(REG.get(n,n),v) for n,v in pairs]
        assert run(sq).stores==writes([
            ("SQ0_VOL",0),("SQ0_FREQ",25000),("SQ0_VOL",3),
            ("SQ0_VOL",0),("SQ0_FREQ",0)])
        for status in (4,8):
            m=run(pcm,status)
            assert m.stores==writes([("BANK_CTRL",0),(0x7400,0x0080),(0x7401,0xFF80),
                ("PCM0_ADDR_LO",1024),("PCM0_ADDR_HI",0),("PCM0_LEN",4),
                ("PCM0_RATE",1000),("PCM0_VOL",255),("PCM0_CTRL",1),("PCM_ACK",1)])
            assert m.ram[1]==status
        print(f"PASS ASM listings {len(sq)}/{len(pcm)} instructions, exact MMIO trace + success/fault fixture")
        if "--jack" in sys.argv:
            check_vm(temp)

if __name__=="__main__":
    main()
