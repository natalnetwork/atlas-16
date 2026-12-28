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
    def _emit(self,op,arg=0):
        if self._halted or len(self._ins)>=1020:raise ValueError("program ended or instruction limit")
        self._ins.append((op,arg))
    def push(self,value):
        if type(value) is not int or not 0<=value<=65535:raise ValueError("16-bit word required")
        self._emit(1,value)
    def load(self,index):
        if not 0<=index<64:raise ValueError("local variable limit")
        self._emit(15,index)
    def store(self,index):
        if not 0<=index<64:raise ValueError("local variable limit")
        self._emit(16,index)
    def add(self):self._emit(5)
    def sub(self):self._emit(6)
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
    def halt(self):
        self._emit(0);self._halted=True
    def to_bytes(self):
        if not self._halted:raise ValueError("explicit HALT required")
        return struct.pack('<4s6H',b'ATX2',2,16,len(self._ins),0,4096,0)+b''.join(
            struct.pack('<HH',op,arg) for op,arg in self._ins)
    def save(self,path):
        data=self.to_bytes()
        with Path(path).open('xb') as f:f.write(data)
