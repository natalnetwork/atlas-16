#!/usr/bin/env python3
"""Offline textbook instruction trace and host Jack-to-VM compilation.

MMIO fixtures explicitly provide status sequences, not cycle/serial models.
The actual RTL timing and IRQ paths have their own Hardware testbenches.
"""
from pathlib import Path
import json
import re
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
    def __init__(self, status, data):
        super().__init__()
        self.status = {REG[k]: list(v) for k, v in status.items()}
        self.data = data
        self.stores = []
        self.reads = []

    def read(self, address):
        if address in self.status:
            value = self.status[address].pop(0)
            self.reads.append((address,value))
            return value
        if address == REG["UART_DATA"]:
            self.reads.append((address,self.data))
            return self.data
        return super().read(address)

    def write(self, address, value):
        if address in [REG[n] for n in ("UART_DATA","TMR_RELOAD","TMR_CTRL","TMR_STATUS")]:
            self.stores.append((address,value & 0xFFFF))
        else:
            super().write(address,value)

def run(words,m):
    for _ in range(500):
        m.step(words[m.pc])
        if m.pc == len(words)-2:
            assert all(not x for x in m.status.values())
            return m
    raise AssertionError("example did not reach HALT")

def check_vm(temp):
    src = ROOT/"Software/atlas16/src/main/java"
    target = temp/"classes"
    target.mkdir()
    jack = temp/"PeripheralProbe.jack"
    shutil.copyfile(ROOT/"Doc/labs/PeripheralProbe.jack",jack)
    compiler = (["javac","--release","17"] if shutil.which("javac") else
                ["java","-m","jdk.compiler/com.sun.tools.javac.Main","-source","17","-target","17"])
    subprocess.run(compiler+["-d",str(target),*map(str,sorted(src.rglob("*.java")))],check=True)
    subprocess.run(["java","-cp",str(target),"br.com.natalnetwork.atlas16.Main","jack",str(jack)],check=True)
    vm = jack.with_suffix(".vm").read_text().splitlines()
    # Full function bodies checked against the actual expected stack operations.
    expected = """
function PeripheralProbe.canSend 0
push constant 25601
call Memory.peek 1
push constant 1
and
push constant 0
eq
not
return
function PeripheralProbe.sendA 0
label PeripheralProbe_L1
call PeripheralProbe.canSend 0
not
not
if-goto PeripheralProbe_L2
goto PeripheralProbe_L1
label PeripheralProbe_L2
push constant 25600
push constant 65
call Memory.poke 2
pop temp 0
push constant 0
return
function PeripheralProbe.seconds 0
push constant 25616
call Memory.peek 1
return
function PeripheralProbe.setTimerReload 0
push constant 25633
push constant 15536
not
call Memory.poke 2
pop temp 0
push constant 0
return
function PeripheralProbe.padStickUp 0
push constant 25697
call Memory.peek 1
push constant 16383
not
and
push constant 0
eq
return
function PeripheralProbe.nested 0
call PeripheralProbe.seconds 0
call Memory.peek 1
return
function PeripheralProbe.objectCall 0
push argument 0
call PeripheralProbe.readKey 1
return
function PeripheralProbe.readKey 0
push argument 0
pop pointer 0
push constant 24576
call Memory.peek 1
return
function PeripheralProbe.implicitCall 0
push argument 0
pop pointer 0
push pointer 0
call PeripheralProbe.readKey 1
return
function PeripheralProbe.key 0
push constant 24576
call Memory.peek 1
return
""".strip().splitlines()
    assert vm == expected, "\n".join(vm)
    print(f"PASS Jack host compilation, {len(vm)} VM lines; no runtime/link claim")

def main():
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        programs=[]
        for name in ("uart_echo_once","timer_poll_once","timer_irq_handler"):
            out=temp/(name+".hack")
            subprocess.run([sys.executable,str(ROOT/"Software/tools/hackasm.py"),
                            str(ROOT/"Doc/labs"/(name+".asm")),"-o",str(out)],check=True)
            programs.append([int(line,2) for line in out.read_text().splitlines()])
        uart,timer,handler=programs
        # Independently compare handler with the machine words loaded by the
        # actual integrated RTL bench (timer case, at PC 128).
        bench=(ROOT/"Hardware/tb_atlas_irq_top.sv").read_text().split("if(source==2) begin",1)[1].split("else if(source==3)",1)[0]
        loaded={int(a):int(w,16) for a,w in re.findall(r"load_word\((\d+),16'h([0-9a-f]+)\)",bench)}
        assert handler==[loaded[a] for a in range(128,140)]
        for data in (0,65,255):
            m=run(uart,Fixture({"UART_STATUS":[1,0,14,0,1]},data))
            assert m.stores==[(REG["UART_DATA"],data)]
            assert m.ram[:2]==[14,data]
            assert m.reads==[(REG["UART_STATUS"],1),(REG["UART_STATUS"],0),
                (REG["UART_STATUS"],14),(REG["UART_DATA"],data),
                (REG["UART_STATUS"],0),(REG["UART_STATUS"],1)]
        m=run(timer,Fixture({"TMR_STATUS":[0,0,1]},0))
        assert m.stores==[(REG["TMR_RELOAD"],49999),(REG["TMR_CTRL"],1),
                         (REG["TMR_CTRL"],0),(REG["TMR_STATUS"],1)]
        assert all(((y<<8|x)&0xC000==0)==(y<64) for y in range(256) for x in range(256))
        print(f"PASS ASM {len(uart)}/{len(timer)} words, zero/A/FF UART fixture, timer stores and 65536 stick masks; exact 12-word traced RTL ISR")
        if "--jack" in sys.argv:
            check_vm(temp)

if __name__=="__main__":
    main()
