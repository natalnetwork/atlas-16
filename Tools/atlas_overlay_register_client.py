"""ATB1 relative 32-bit adapter for ATO1; no physical access implementation.

The backend is a trusted ordered, full-word, relative register transport.
The register indices are NOT physical HPS addresses. One client owns the
outer lease; the caller must flush stale bus traffic on cold reset.
"""
import re
from typing import Protocol
from atlas_overlay_host import CAPABILITY,HALT,CHECK_WORD,OK,Status,Request,Reply,OverlayLoadError

ATB1=0x41544231
GO=0x474f2121
CLEAR=0x434c5221
ACK=0x41434b21
MAX32=0xffffffff

class RegisterBus(Protocol):
    def read_words(self,addresses:tuple[int,...])->tuple[int,...]:...
    def write_words(self,pairs:tuple[tuple[int,int],...])->None:...
    def revoke(self)->None:...

def require(ok,why):
    if not ok:raise OverlayLoadError(why)
def number(v,high):
    return type(v) is int and 0<=v<=high

class RegisterTransport:
    def __init__(self,bus:RegisterBus):
        self.bus=bus
    def _read(self,*addresses):
        values=self.bus.read_words(addresses)
        require(type(values) is tuple and len(values)==len(addresses) and all(number(v,MAX32) for v in values),
                "malformed relative register response")
        return values
    def _write(self,*pairs):
        self.bus.write_words(pairs)
    def read_status(self):
        bridge,protocol=self._read(0,2)
        require((bridge,protocol)==(ATB1,CAPABILITY),"unknown ATB1/ATO1 capabilities")
        # No concurrent owner; bracket the live data with actual state and
        # identity. A lease change or in-flight result cannot silently make
        # a mixed status snapshot. Never treat a partial snapshot as valid.
        for _ in range(3):
            before=self._read(1,3,4)
            count,*digest=self._read(5,*range(6,14))
            after=self._read(1,3,4)
            if before==after:break
        else:raise OverlayLoadError("unstable ATB1 status snapshot")
        flags,epoch,seq=after
        require(flags>>18==0,"reserved ATB1 status bits")
        return Status(protocol,epoch,seq,(flags>>9)&15,bool(flags&16),bool(flags&32),bool(flags&64),
                      (flags>>13)&7,count&65535,count>>16,"".join(f"{word:08x}" for word in digest),
                      bool(flags&1),bool(flags&128),bool(flags&256))
    def exchange(self,request:Request)->Reply:
        require(type(request) is Request and all(number(v,maxv) for v,maxv in (
            (request.opcode,15),(request.epoch,MAX32),(request.sequence,MAX32),(request.pages,7),
            (request.address,65535),(request.word,65535))) and type(request.digest) is str
            and re.fullmatch(r"[0-9a-f]{64}",request.digest) is not None,"bad ATB1 typed request")
        flags,epoch,seq=self._read(1,3,4)
        require(flags&1 and not flags&(2|4|8|(1<<17)) and flags>>18==0,
                "ATB1 bus unavailable, busy or faulted")
        require((epoch,seq)==(request.epoch,request.sequence),"ATB1 request identity no longer current")
        pairs=[(16,request.opcode|(request.pages<<4)),(17,request.epoch),(18,request.sequence),
               (19,request.address|(request.word<<16))]
        pairs.extend((20+i,int(request.digest[i*8:(i+1)*8],16)) for i in range(8))
        self._write(*pairs)
        require(self._read(14)==(0xfff,),"incomplete ATB1 staging")
        self._write((28,GO))
        # SHA compression is iterative. Bounded polling reads do not
        # acknowledge a response, and no retry of a submitted command.
        for _ in range(256):
            flags,=self._read(1)
            require(flags&1 and not flags&8 and flags&2,"ATB1 submitted request lost lease or faulted")
            if flags&4:break
        else:raise OverlayLoadError("ATB1 reply timeout")
        ep,sq,packed=self._read(30,31,32)
        code,observed=packed&15,packed>>16
        expected_epoch=request.epoch+int(request.opcode==HALT and code==OK)
        require(ep==expected_epoch and sq==request.sequence and packed&0xfff0==0,
                "ATB1 reply identity or reserved bits mismatch before ACK")
        expected_word=request.word if request.opcode==CHECK_WORD and code==OK else 0
        require(observed==expected_word,"ATB1 readback mismatch before ACK")
        # Exact response identity must be independently read and matched
        # *before* explicit ACK; a RUN reply read alone cannot release CPU.
        self._write((33,ep),(34,sq),(35,ACK))
        flags,=self._read(1)
        require(flags&1 and not flags&(2|4|8|(1<<17)),"ATB1 acknowledgement not consumed")
        return Reply(ep,sq,code,observed)
    def revoke(self):
        self.bus.revoke()
