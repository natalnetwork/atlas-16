#!/usr/bin/env python3
"""Generate a ROM image and an instruction-retirement trace with the Hack oracle."""
from hack_ref import Hack, alu, c_word

def fetch_vectors(path):
    # Taken and untaken branches, writing consecutive instructions, PC wrap.
    program = {
        0: 7, 1: c_word(0b110000, 2), 2: 0,
        3: c_word(0b001100, 1), 4: c_word(0b110111, 1, use_m=True),
        5: c_word(0b110000, 2, use_m=True), 6: 9,
        7: c_word(0b001100, 0, 1), 8: c_word(0b111010, 1),
        9: 0, 10: c_word(0b110000, 2, use_m=True),
        11: 14, 12: c_word(0b001100, 0, 2), 13: 32767,
        14: c_word(0b101010, 0, 7), 32767: 4,
    }
    machine = Hack()
    trace = []
    # Full execution including wrap twice; stop before M=M+1 on third pass.
    while True:
        pc, a, d = machine.pc, machine.a, machine.d
        ins = program[pc]
        write = int(ins >= 0xe000 and bool(ins & 8))
        y = machine.read(a) if (ins & 0x9000) == 0x9000 else a
        out = alu(d, y, (ins >> 6) & 63)
        machine.step(ins)
        trace.append((pc,a,d,ins,write,out,machine.pc,machine.a,machine.d))
        if len(trace)>30 and machine.pc==4 and machine.a==0:
            break
        if len(trace)>100:
            raise RuntimeError("trace did not reach reset fixture")
    with path.open("w", encoding="ascii") as f:
        f.write(f"{len(program)}\n")
        for address, word in sorted(program.items()):
            f.write(f"{address:04x} {word:04x}\n")
        f.write(f"{len(trace)}\n")
        for row in trace:
            f.write(" ".join(f"{x:04x}" for x in row)+"\n")
    return len(trace)
