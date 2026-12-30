"""Transport-independent, pinned instruction image loader for logical simulation.

No physical transport is implemented. An adapter is trusted to present the
explicitly selected ATO1 or ATO2 logical protocol, supply atomic status snapshots and synchronously
revoke its external lease on failure. SHA-256 integrity is not a signature;
the caller must independently authenticate the expected image digest.
"""
from dataclasses import dataclass
import hashlib
import re
import struct
from typing import Protocol
from atlas_instruction_image import verify_image, require_profile, COMMON, PAGE

CAPABILITY=0x41544f31
CAPABILITY2=0x41544f32
HALT,BEGIN_LOAD,WRITE_WORD,CHECK_WORD,COMMIT,RUN,ABORT_LOAD=range(1,8)
EMPTY,WRITING,VERIFYING,HASHED,COMMITTED,RUNNING,FAILED=range(7)
OK=0
MAX32=0xffffffff
ZERO_DIGEST="0"*64

class OverlayLoadError(RuntimeError):
    """The logical load cannot be claimed successful."""

@dataclass(frozen=True)
class Status:
    capability:int
    epoch:int
    sequence:int
    phase:int
    host_hold:bool
    cpu_blocked:bool
    image_ready:bool
    pages:int
    written:int
    verified:int
    digest:str
    lease_active:bool
    load_active:bool
    verify_pending:bool

@dataclass(frozen=True)
class Request:
    opcode:int
    epoch:int
    sequence:int
    pages:int=0
    address:int=0
    word:int=0
    digest:str=ZERO_DIGEST

@dataclass(frozen=True)
class Reply:
    epoch:int
    sequence:int
    code:int
    word:int

class Transport(Protocol):
    def read_status(self)->Status:...
    def exchange(self,request:Request)->Reply:...
    def revoke(self)->None:...

@dataclass(frozen=True)
class Receipt:
    epoch:int
    next_sequence:int
    pages:int
    words:int
    digest:str
    running:bool
    physical_access_allowed:bool=False

def _require(condition,message):
    if not condition:raise OverlayLoadError(message)
def _number(value,maximum):
    return type(value) is int and 0<=value<=maximum
def _digest(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}",value) is not None
def _read(transport,profile):
    s=transport.read_status()
    _require(type(s) is Status and s.capability==(CAPABILITY if profile==4 else CAPABILITY2) and type(s.capability) is int,
             "unknown logical loader capability")
    _require(_number(s.epoch,MAX32) and _number(s.sequence,MAX32) and _number(s.phase,FAILED)
             and all(type(v) is bool for v in (s.host_hold,s.cpu_blocked,s.image_ready,s.lease_active,s.load_active,s.verify_pending))
             and _number(s.pages,profile) and _number(s.written,COMMON+PAGE*profile) and _number(s.verified,s.written)
             and _digest(s.digest),"invalid typed loader status")
    return s

def load_pinned(transport:Transport,image:bytes,manifest:dict,expected_sha256:str,*,run:bool=False,profile:int=4)->Receipt:
    """Verify immutable image before any command, stage, verify and commit.

    Profile 4 is ATO1/IR1; explicit profile 8 is ATO2/IR2.
    No discovery, automatic upgrade or fallback.
    Default is held after COMMIT. Explicit run=True consumes a matching RUN
    acknowledgement and checks actual post-release state. One process must
    exclusively own the trusted transport lease, not merely a guest lock.
    """
    if not _digest(expected_sha256) or type(run) is not bool:
        raise ValueError("externally pinned lowercase SHA-256 and explicit boolean run required")
    require_profile(profile)
    meta=verify_image(image,manifest,expected_sha256,profile=profile)
    count=meta["published_pages"];total=meta["physical_words"]
    words=struct.unpack(f"<{total}H",image)
    initial=_read(transport,profile) # no device mutation for invalid image/capability
    _require(initial.lease_active,"trusted outer logical lease is not active")
    if initial.epoch==MAX32:raise OverlayLoadError("epoch exhausted: fresh supervised board session required")
    epoch,seq=initial.epoch,initial.sequence
    def send(op,*,pages=0,address=0,word=0,digest=ZERO_DIGEST,echo=0):
        nonlocal epoch,seq
        r=transport.exchange(Request(op,epoch,seq,pages,address,word,digest))
        new_epoch=epoch+1 if op==HALT else epoch
        _require(type(r) is Reply and all(_number(v,b) for v,b in (
            (r.epoch,MAX32),(r.sequence,MAX32),(r.code,15),(r.word,65535))),
            "malformed logical acknowledgement")
        _require(r.epoch==new_epoch and r.sequence==seq,f"stale acknowledgement for opcode {op}")
        _require(r.code==OK,f"loader rejected opcode {op}, code {r.code}")
        _require(r.word==echo,f"unexpected readback at instruction word {address}")
        epoch=new_epoch;seq=0 if op==HALT else seq+1
        return r.word
    def expect(phase,*,ready=False,pages=0,written=None,verified=None,digest=ZERO_DIGEST,held=True):
        s=_read(transport,profile)
        _require((s.epoch,s.sequence,s.phase)==(epoch,seq,phase),"loader state/identity changed")
        _require(s.host_hold==held and s.cpu_blocked==held and s.image_ready==ready
                 and s.pages==pages and s.digest==digest and s.lease_active
                 and s.load_active==(phase in (WRITING,VERIFYING,HASHED)) and not s.verify_pending,
                 "loader lease, hold, image or digest status mismatch")
        if written is not None:_require(s.written==written,"wrong exact write extent")
        if verified is not None:_require(s.verified==verified,"wrong exact verified extent")
        return s

    try:
        send(HALT);expect(EMPTY)
        send(BEGIN_LOAD,pages=count,digest=expected_sha256);expect(WRITING,written=0,verified=0)
        for i,w in enumerate(words):send(WRITE_WORD,address=i,word=w)
        expect(VERIFYING,written=total,verified=0)
        # Each actual word is independently echoed by the RTL, compared above,
        # and the device computes SHA-256 on the observed readback. The host
        # keeps a second digest on validated readback, not a mutable file.
        actual=hashlib.sha256()
        for i,w in enumerate(words):
            observed=send(CHECK_WORD,address=i,word=w,echo=w)
            actual.update(struct.pack("<H",observed))
        _require(actual.hexdigest()==expected_sha256,"host readback SHA-256 mismatch")
        expect(HASHED,written=total,verified=total,digest=expected_sha256)
        send(COMMIT);expect(COMMITTED,ready=True,pages=count,written=total,verified=total,digest=expected_sha256)
        if run:
            send(RUN)
            expect(RUNNING,ready=True,pages=count,written=total,verified=total,digest=expected_sha256,held=False)
        return Receipt(epoch,seq,count,total,expected_sha256,run)
    except (Exception,KeyboardInterrupt) as exc:
        # Even a timeout after RUN may mean the hardware received it. No
        # unsafe retry; revoke the *outer* lease and inspect actual hold.
        try:
            transport.revoke()
            s=_read(transport,profile)
            _require(not s.lease_active and s.host_hold and s.cpu_blocked and not s.image_ready
                     and not s.load_active and not s.verify_pending and s.phase in (EMPTY,FAILED)
                     and s.digest==ZERO_DIGEST,
                     "revocation did not establish inactive lease and held/unpublished/drained state")
        except Exception as cleanup:
            raise OverlayLoadError(f"load failed ({exc}); revocation unconfirmed ({cleanup})") from exc
        if isinstance(exc,KeyboardInterrupt):raise
        raise OverlayLoadError(f"load failed; held/unpublished state confirmed: {exc}") from exc
