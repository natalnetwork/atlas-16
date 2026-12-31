"""ATB2 RegisterBus over the existing protected C client.
The caller owns one established, exclusive client and its kernel FD.
No device discovery, fcntl/Python automatic EINTR retry, mmap, or reset.
"""
import ctypes as C
from atlas_overlay_host import OverlayLoadError
ATB2_PORT=1

def number(v,hi):return type(v) is int and 0<=v<=hi
class KioRegisterBus:
    def __init__(self,lib,client):
        if not client:raise ValueError('existing protected client required')
        self.lib=lib;self.client=client;self.dead=False
        lib.atlas_kio_client_read32.argtypes=[C.c_void_p,C.c_uint,C.c_uint,C.POINTER(C.c_uint32)]
        lib.atlas_kio_client_read32.restype=C.c_int
        lib.atlas_kio_client_write32.argtypes=[C.c_void_p,C.c_uint,C.c_uint,C.c_uint32]
        lib.atlas_kio_client_write32.restype=C.c_int
        lib.atlas_kio_client_revoke.argtypes=[C.c_void_p];lib.atlas_kio_client_revoke.restype=None
    def revoke(self):
        if not self.dead:self.dead=True;self.lib.atlas_kio_client_revoke(self.client)
    def _fail(self,message):
        self.revoke();raise OverlayLoadError(message+'; reset/recovery required, no retry')
    def read_words(self,addresses):
        if self.dead:raise OverlayLoadError('protected loader transport fenced')
        if type(addresses) is not tuple or not 1<=len(addresses)<=32 or not all(number(a,63) for a in addresses):
            self._fail('invalid protected loader read batch')
        out=[]
        for a in addresses:
            value=C.c_uint32()
            if self.lib.atlas_kio_client_read32(self.client,ATB2_PORT,a,C.byref(value)):
                self._fail('ambiguous protected ATB2 read')
            out.append(value.value)
        return tuple(out)
    def write_words(self,pairs):
        if self.dead:raise OverlayLoadError('protected loader transport fenced')
        # Validate the entire batch before performing the first effect.
        if type(pairs) is not tuple or not 1<=len(pairs)<=16 or not all(
            type(p) is tuple and len(p)==2 and number(p[0],63) and number(p[1],0xffffffff) for p in pairs):
            self._fail('invalid protected loader write batch')
        for a,v in pairs:
            if self.lib.atlas_kio_client_write32(self.client,ATB2_PORT,a,v):
                self._fail('ambiguous protected ATB2 write')
