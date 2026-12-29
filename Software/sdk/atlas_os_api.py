"""Host-side AtlasOS API code emitter. Builds ATX2 programs, never calls host I/O."""
import struct
from pathlib import Path

ABI_VERSION=0x0100
SYS_ABI_VERSION=1
SYS_OS_VERSION=2
SYS_CAPABILITIES=3
SYS_CONSOLE_PUTC=4
CAP_CONSOLE=1
# Opt-in graphics reference draft; existing released ROM accepts 1..4.
SYS_GFX_WIDTH=5
SYS_GFX_HEIGHT=6
SYS_GFX_CLEAR=7
SYS_GFX_FILL_RECT=8
SYS_GFX_PRESENT=9
CAP_GRAPHICS=2

class AtlasProgram:
    def __init__(self, *, graphics=False):
        self._graphics=graphics
        self._ins=[]
        self._output=0
        self._halted=False
        self._unpatched=set()
        self._used_locals=set()
        self._scratch_count=0
    def _emit(self,op,arg=0):
        if self._halted or len(self._ins)>=1020:raise ValueError("program ended or instruction limit")
        self._ins.append((op,arg))
    def push(self,value):
        if type(value) is not int or not 0<=value<=65535:raise ValueError("16-bit word required")
        self._emit(1,value)
    def _local(self,index,op):
        if type(index) is not int or not 0<=index<64-self._scratch_count:
            raise ValueError("local variable limit (numeric print reserves slots 61..63)")
        self._emit(op,index);self._used_locals.add(index)
    def load(self,index):self._local(index,15)
    def store(self,index):self._local(index,16)
    def drop(self):self._emit(2)
    def dup(self):self._emit(3)
    def swap(self):self._emit(4)
    def add(self):self._emit(5)
    def sub(self):self._emit(6)
    def bit_and(self):self._emit(7)
    def bit_or(self):self._emit(8)
    def xor(self):self._emit(9)
    def bit_not(self):self._emit(10)
    def compare(self,relation):
        """Compare two already-stacked signed words; result is FFFF or zero."""
        if relation in ("==","!="):
            self._emit(11)
            if relation=="!=":self._emit(10)
        elif relation in ("<",">","<=",">="):
            if relation in (">","<="):self._emit(4)
            self._emit(12)
            if relation in ("<=",">="):self._emit(10)
        else:raise ValueError("unknown comparison")
    def position(self):return len(self._ins)
    def _branch(self,op,target):
        position=len(self._ins)
        if target is None:
            self._emit(op,0xffff);self._unpatched.add(position)
        else:
            if type(target) is not int or not 0<=target<1020:raise ValueError("branch target out of range")
            self._emit(op,target)
        return position
    def jump(self,target=None):return self._branch(13,target)
    def jump_if_zero(self,target=None):return self._branch(14,target)
    def patch(self,position,target=None):
        if type(position) is not int or position not in self._unpatched:raise ValueError("invalid or already patched branch")
        if target is None:target=self.position()
        if type(target) is not int or not 0<=target<1020:raise ValueError("branch target out of range")
        op,_=self._ins[position];self._ins[position]=(op,target);self._unpatched.remove(position)
    def abi_version(self):self._emit(18,SYS_ABI_VERSION)
    def os_version(self):self._emit(18,SYS_OS_VERSION)
    def capabilities(self):self._emit(18,SYS_CAPABILITIES)
    def _graphics_sys(self,service):
        if not self._graphics:raise ValueError("graphics reference profile not enabled")
        self._emit(18,service)
    def gfx_width(self):self._graphics_sys(SYS_GFX_WIDTH)
    def gfx_height(self):self._graphics_sys(SYS_GFX_HEIGHT)
    def gfx_clear(self):self._graphics_sys(SYS_GFX_CLEAR)
    def fill_rect(self):self._graphics_sys(SYS_GFX_FILL_RECT)
    def present(self):self._graphics_sys(SYS_GFX_PRESENT)
    def console_putc(self):
        """Emit PUTC for one already-stacked guest word."""
        if self._output>=256:raise ValueError("output capacity")
        self._emit(18,SYS_CONSOLE_PUTC)
        self._output+=1
    def console_write(self,text):
        if not isinstance(text,str) or any(not(c=='\n' or 32<=ord(c)<=126) for c in text):
            raise ValueError("printable ASCII or LF required")
        if self._halted or self._output+len(text)>256 or len(self._ins)+2*len(text)>1020:
            raise ValueError("output or program capacity")
        for c in text:
            self.push(ord(c));self._emit(18,SYS_CONSOLE_PUTC)
        self._output+=len(text)
    def console_print_word(self,*,signed=True):
        """Format a stacked word as signed or unsigned decimal plus LF.

        Inline ATX routine, no new SYS ID. Scratch 61..63 hold residue,
        current digit and leading-digit flag. Powers of ten make the
        subtraction loop bounded even for 65535.
        """
        if type(signed) is not bool:raise ValueError("signed flag required")
        if self._halted or self._output+(7 if signed else 6)>256 or any(i>=61 for i in self._used_locals):
            raise ValueError("numeric print requires three private slots and output capacity")
        checkpoint=(len(self._ins),self._output,self._scratch_count,set(self._unpatched))
        self._scratch_count=3
        residue,digit,started=61,62,63
        def load(i):self._emit(15,i)
        def store(i):self._emit(16,i)
        try:
            store(residue)
            if signed:
                load(residue);self.push(0);self.compare("<");positive=self.jump_if_zero()
                self.push(45);self.console_putc()
                self.push(0);load(residue);self.sub();store(residue)
                self.patch(positive)
            self.push(0);store(started)
            for power in (10000,1000,100,10,1):
                self.push(0);store(digit)
                loop=self.position()
                # Unsigned comparison by flipping bit 15 before signed LT.
                load(residue);self.push(0x8000);self.xor()
                self.push(power^0x8000);self.compare(">=")
                done=self.jump_if_zero()
                load(residue);self.push(power);self.sub();store(residue)
                load(digit);self.push(1);self.add();store(digit)
                self.jump(loop);self.patch(done)
                skip=None
                if power!=1:
                    load(started);load(digit);self._emit(8);skip=self.jump_if_zero()
                load(digit);self.push(48);self.add();self.console_putc()
                self.push(1);store(started)
                if skip is not None:self.patch(skip)
            self.push(10);self.console_putc()
        except ValueError:
            pos,self._output,self._scratch_count,self._unpatched=checkpoint
            del self._ins[pos:]
            raise
    def halt(self):
        self._emit(0);self._halted=True
    def to_bytes(self):
        if not self._halted:raise ValueError("explicit HALT required")
        if self._unpatched or any(op in (13,14) and arg>=len(self._ins) for op,arg in self._ins):
            raise ValueError("unresolved or invalid branch target")
        return struct.pack('<4s6H',b'ATX2',2,16,len(self._ins),0,4096,0)+b''.join(
            struct.pack('<HH',op,arg) for op,arg in self._ins)
    def save(self,path):
        data=self.to_bytes()
        with Path(path).open('xb') as f:f.write(data)
