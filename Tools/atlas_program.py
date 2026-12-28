"""Pure, bounded ATX1 / opt-in ATX2 reference model. No host device/file calls."""
from dataclasses import dataclass
import struct

MAX_IMAGE = 4096
STACK_CAPACITY = 64
LOCAL_CAPACITY = 64
OUTPUT_CAPACITY = 256
STEP_CAPACITY = 4096
GRAPHICS_BATCH_CAPACITY = 32

class ProgramError(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code

@dataclass(frozen=True)
class Program:
    instructions: tuple[tuple[int, int], ...]
    entry: int
    budget: int
    version: int = 1

@dataclass(frozen=True)
class Result:
    value: int
    output: bytes
    steps: int
    graphics: tuple[tuple[int,int,int,int,int], ...] = ()

def decode(image: bytes, *, api=False, graphics=False) -> Program:
    """Validate the entire immutable image, not just reachable code."""
    if graphics and not api:raise ProgramError("ATX_FORMAT")
    if not isinstance(image, bytes) or not 16 <= len(image) <= MAX_IMAGE:
        raise ProgramError("ATX_FORMAT")
    magic, version, header, count, entry, budget, flags = struct.unpack_from("<4s6H", image)
    if ((magic,version)!=(b"ATX1",1) and not (api and (magic,version)==(b"ATX2",2)) or header != 16 or flags or
        not 1 <= count <= 1020 or not 0 <= entry < count or
        not 1 <= budget <= STEP_CAPACITY or len(image) != 16 + 4*count):
        raise ProgramError("ATX_FORMAT")
    instructions = tuple(struct.iter_unpack("<HH", image[16:]))
    for op, arg in instructions:
        if op == 1:  # every literal valid
            continue
        if op == 18:
            valid = version == 2 and 1 <= arg <= (9 if graphics else 4)
        elif op in (13, 14):
            valid = arg < count
        elif op in (15, 16):
            valid = arg < LOCAL_CAPACITY
        else:
            valid = 0 <= op <= 17 and arg == 0
        if not valid:
            raise ProgramError("ATX_FORMAT")
    return Program(instructions, entry, budget, version)

def _signed(a: int) -> int:
    return a if a < 0x8000 else a - 0x10000

def run(image: bytes, *, api=False, graphics=False) -> Result:
    """Return a result only after valid HALT; faults expose no buffered output."""
    program = decode(image,api=api,graphics=graphics)
    stack: list[int] = []
    locals_ = [0] * LOCAL_CAPACITY
    output = bytearray()
    batch: list[tuple[int,int,int,int,int]] = []
    sealed = False
    pc, steps = program.entry, 0
    while True:
        if not 0 <= pc < len(program.instructions):
            raise ProgramError("ATX_PC")
        if steps == program.budget:
            raise ProgramError("ATX_BUDGET")
        op, arg = program.instructions[pc]
        steps += 1
        pc += 1
        if op == 0:
            if len(stack) != 1:
                raise ProgramError("ATX_STACK")
            if batch and not sealed:raise ProgramError("ATX_GFX")
            return Result(stack[0], bytes(output), steps, tuple(batch))
        if op == 18:
            if arg in (1,2,3,5,6):
                if len(stack)==STACK_CAPACITY:raise ProgramError("ATX_STACK")
                stack.append({1:0x0101 if graphics else 0x0100,2:0x0001,
                              3:0x0003 if graphics else 0x0001,5:854,6:480}[arg])
            elif arg==4:
                if not stack:raise ProgramError("ATX_STACK")
                a=stack.pop()
                if not (a==10 or 32<=a<=126) or len(output)==OUTPUT_CAPACITY:
                    raise ProgramError("ATX_OUTPUT")
                output.append(a)
            elif arg==7:
                if not stack:raise ProgramError("ATX_STACK")
                color=stack.pop()
                if batch or sealed or color>255:raise ProgramError("ATX_GFX")
                batch.append((0,0,854,480,color))
            elif arg==8:
                if len(stack)<5:raise ProgramError("ATX_STACK")
                x,y,w,h,color=stack[-5:]
                del stack[-5:]
                if not batch or sealed or len(batch)==GRAPHICS_BATCH_CAPACITY or w>32767 or h>32767 or color>255:
                    raise ProgramError("ATX_GFX")
                batch.append((_signed(x),_signed(y),w,h,color))
            elif arg==9:
                if not batch or sealed:raise ProgramError("ATX_GFX")
                sealed=True
            else:raise AssertionError("validated service not implemented")
            continue
        if op in (1, 15, 3):
            if len(stack) == STACK_CAPACITY or (op == 3 and not stack):
                raise ProgramError("ATX_STACK")
            stack.append(arg if op == 1 else locals_[arg] if op == 15 else stack[-1])
        elif op in (2, 10, 14, 16, 17):
            if not stack:
                raise ProgramError("ATX_STACK")
            a = stack.pop()
            if op == 10:
                stack.append(a ^ 0xffff)
            elif op == 14 and a == 0:
                pc = arg
            elif op == 16:
                locals_[arg] = a
            elif op == 17:
                if not (a == 10 or 32 <= a <= 126) or len(output) == OUTPUT_CAPACITY:
                    raise ProgramError("ATX_OUTPUT")
                output.append(a)
        elif op == 13:
            pc = arg
        else:
            if len(stack) < 2:
                raise ProgramError("ATX_STACK")
            b, a = stack.pop(), stack.pop()
            if op == 4:
                stack.extend((b, a))
                continue
            if op == 5:
                result = a + b
            elif op == 6:
                result = a - b
            elif op == 7:
                result = a & b
            elif op == 8:
                result = a | b
            elif op == 9:
                result = a ^ b
            elif op == 11:
                result = 0xffff if a == b else 0
            elif op == 12:
                result = 0xffff if _signed(a) < _signed(b) else 0
            else:
                raise AssertionError("validated opcode not implemented")
            stack.append(result & 0xffff)
