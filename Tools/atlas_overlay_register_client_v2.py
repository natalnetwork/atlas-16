"""Explicit ATB2 relative 32-bit client for ATO2/IR2; no physical access.

An exclusive trusted ordered, full-word register transport owns the
external lease. Reset requires the supervisor to drain stale traffic.
No automatic fallback to ATB1, and no retry of a submitted transaction.
"""
import re
from atlas_overlay_register_client import RegisterTransport,require,number,MAX32,GO,ACK
from atlas_overlay_host import (CAPABILITY2,HALT,BEGIN_LOAD,WRITE_WORD,CHECK_WORD,COMMIT,RUN,
    ABORT_LOAD,FAILED,RUNNING,OK,ZERO_DIGEST,Status,Request,Reply,OverlayLoadError)

ATB2=0x41544232
MAX_WORDS=90112
LEASE=1
OPEN=2
VISIBLE=4
BUS_ERROR=8
VERIFY_PENDING=1<<8
STORE_FAULT=1<<17
PENDING=1<<18
STAGE_MASK=0x1fff

def check_flags(flags):
    require(flags>>19==0 and (flags>>9)&15<=FAILED and (flags>>13)&15<=8,
            "reserved or out-of-range ATB2 status fields")
    require(not(flags&VISIBLE and (not flags&OPEN or flags&PENDING))
            and not(flags&PENDING and not flags&OPEN)
            and not(not flags&LEASE and flags&(OPEN|VISIBLE|PENDING)),
            "incoherent ATB2 live status")
    return flags

class RegisterTransportV2(RegisterTransport):
    """Separate logical adapter. Inherits only strict relative I/O and revoke."""
    def _identity(self,mask=False):
        bridge,protocol,flags,epoch,seq,*stage=self._read(0,2,1,3,4,*((14,) if mask else ()))
        require((bridge,protocol)==(ATB2,CAPABILITY2),"unknown ATB2/ATO2 capabilities")
        check_flags(flags)
        return (flags,epoch,seq,*stage)
    @staticmethod
    def _idle(flags,active=False):
        require(not flags&(OPEN|VISIBLE|PENDING|BUS_ERROR),"ATB2 register transport busy or faulted")
        if active:
            require(flags&LEASE and not flags&(STORE_FAULT|VERIFY_PENDING),"ATB2 active lease or store unavailable")
    def read_status(self):
        # Even stable live identity does not by itself certify two separately
        # read counters. Require two complete identical counter/digest reads
        # bracketed by three matching identity reads. Bounded and read-only.
        for _ in range(3):
            before=self._identity();self._idle(before[0])
            first=self._read(5,15,*range(6,14))
            middle=self._identity()
            second=self._read(5,15,*range(6,14))
            after=self._identity()
            if before==middle==after and first==second:break
        else:raise OverlayLoadError("unstable ATB2 status snapshot")
        flags,epoch,seq=after
        written,verified,*digest=second
        require(number(written,MAX_WORDS) and number(verified,written),
                "ATB2 split counter outside physical extent")
        return Status(CAPABILITY2,epoch,seq,(flags>>9)&15,bool(flags&16),bool(flags&32),bool(flags&64),
                      (flags>>13)&15,written,verified,"".join(f"{word:08x}" for word in digest),
                      bool(flags&LEASE),bool(flags&128),bool(flags&256))
    def exchange(self,request:Request)->Reply:
        require(type(request) is Request and all(number(v,maxv) for v,maxv in (
            (request.opcode,ABORT_LOAD),(request.epoch,MAX32),(request.sequence,MAX32),(request.pages,8),
            (request.address,MAX_WORDS-1),(request.word,65535))) and request.opcode>=HALT
            and type(request.digest) is str and re.fullmatch(r"[0-9a-f]{64}",request.digest) is not None,
            "bad ATB2 typed request")
        op=request.opcode
        if op==BEGIN_LOAD:
            require(request.pages>=1 and request.address==request.word==0,"bad ATB2 begin fields")
        elif op in (WRITE_WORD,CHECK_WORD):
            require(request.pages==0 and request.digest==ZERO_DIGEST,"bad ATB2 word fields")
        else:
            require(request.pages==request.address==request.word==0 and request.digest==ZERO_DIGEST,
                    "bad ATB2 control fields")
        require((request.epoch<MAX32 if op==HALT else request.sequence<MAX32),
                "ATB2 identity exhausted")
        flags,epoch,seq,mask=self._identity(mask=True);self._idle(flags,active=True)
        require(mask==0,"ATB2 nonempty initial staging")
        require((epoch,seq)==(request.epoch,request.sequence),"ATB2 request identity no longer current")
        pairs=[(16,op|(request.pages<<4)),(17,request.epoch),(18,request.sequence),(19,request.address)]
        pairs.extend((20+i,int(request.digest[i*8:(i+1)*8],16)) for i in range(8))
        pairs.append((36,request.word)) # word is mandatory even when zero
        self._write(*pairs)
        staged=self._identity(mask=True)
        require(staged==(flags,epoch,seq,STAGE_MASK),"ATB2 incomplete stage or changed live identity")
        self._write((28,GO))
        # Iterative SHA can extend response latency; no command retry after GO.
        for _ in range(256):
            f,=self._read(1);check_flags(f)
            require(f&LEASE and f&OPEN and not f&(BUS_ERROR|STORE_FAULT),
                    "ATB2 submitted request lost lease or faulted")
            if f&VISIBLE:
                require(not f&VERIFY_PENDING,"ATB2 response visible before readback drained")
                break
        else:raise OverlayLoadError("ATB2 reply timeout")
        ep=epoch+int(op==HALT);next_seq=0 if op==HALT else seq+1
        before=self._identity()
        require(before==(f,ep,next_seq),"ATB2 live reply identity changed")
        reply=self._read(30,31,32)
        again=self._read(30,31,32)
        require(reply==again and self._identity()==before,"ATB2 unstable response snapshot")
        reply_epoch,reply_seq,packed=reply
        code,observed=packed&15,packed>>16
        require(reply_epoch==ep and reply_seq==seq and packed&0xfff0==0 and code==OK,
                "ATB2 rejected or mismatched response before ACK")
        require(observed==(request.word if op==CHECK_WORD else 0),"ATB2 readback mismatch before ACK")
        self._write((33,reply_epoch),(34,reply_seq),(35,ACK))
        flags,actual_epoch,actual_seq,mask=self._identity(mask=True);self._idle(flags,active=True)
        require((actual_epoch,actual_seq,mask)==(ep,next_seq,0),"ATB2 acknowledgement not consumed")
        if op==RUN:
            require((flags>>9)&15==RUNNING and flags&64 and not flags&(16|32),
                    "ATB2 RUN acknowledgement did not release CPU")
        return Reply(reply_epoch,reply_seq,code,observed)
