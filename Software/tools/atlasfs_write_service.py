"""DOS2b: private HPS-shaped staged-write lifecycle, POSIX host reference.

No guest-callable authorization, device access, native MMIO or FAT writer.
The trusted adapter must bind an authenticated owner and exact receipt.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib, math, re, threading, time
from atlasfs import NAME, parse_image
from atlasfs_generation import GenerationStore, Receipt, TransactionError

MAX_FILE=4*1024*1024
MAX_CHUNK=512
MAX_ID=(1<<32)-1
DIGEST=re.compile(r"[0-9a-f]{64}",re.ASCII)

MESSAGES={
    "STALE_GRANT":"The file session is no longer authorized. Reopen the volume.",
    "STALE_TRANSACTION":"This write transaction is no longer valid.",
    "STALE_GENERATION":"The volume changed since it was opened. Refresh it before writing.",
    "BUSY":"A file operation is already active.",
    "BAD_OWNER":"Invalid application owner.","BAD_RECEIPT":"Invalid volume receipt.",
    "BAD_NAME":"Invalid AtlasFS file name.","BAD_LENGTH":"File exceeds the write size limit.",
    "BAD_DIGEST":"Invalid expected payload digest.","BAD_REPLACE":"Invalid replacement policy.",
    "EXISTS":"File already exists. Confirm replacement before saving.",
    "BAD_OFFSET":"The data chunk is missing, out of order or differs from the accepted chunk.",
    "BAD_CHUNK":"Invalid data chunk size or remaining file length.",
    "INCOMPLETE":"The complete file has not arrived yet.","TERMINAL":"The transaction has already ended.",
    "EXPIRED":"The upload timed out before commit. Open a new file session.",
    "UNCERTAIN":"The write outcome is uncertain. Inspect the volume; do not retry.",
    "MANUAL_RECONCILIATION_REQUIRED":"The commit must be inspected by the storage administrator; do not retry.",
    "NO_UNCERTAIN":"No uncertain write needs reconciliation.",
    "IN_PROGRESS":"Abort or commit the staged file before release.",
    "ID_EXHAUSTED":"Write session identifiers are exhausted. Reinitialize the trusted service.",
    "CLOCK_FAULT":"The storage timeout clock is unavailable.",
    "DIGEST_MISMATCH":"Received file data does not match the expected digest.",
    "BLOCKED_WRITE":"A blocked logical sector prevents writing this file.",
    "BLOCKED_READ":"A blocked logical sector prevents reading the volume.",
    "VERIFY_MISMATCH":"The bytes read back differ from the staged image.",
    "WRITE_IO":"The storage device reported a write error.",
    "READ_IO":"The storage device reported a read error.",
    "ABORTED":"The staged write was cancelled.",
    "BACKEND_FAILURE":"The storage service failed during commit.",
    "BACKEND_OUTCOME_INVALID":"The storage service reported an invalid completion state.",
}

class ServiceError(RuntimeError):
    def __init__(self,code):
        self.code=code
        super().__init__(f"{code}: {MESSAGES.get(code, 'File operation rejected.')}")

@dataclass(frozen=True,eq=False)
class Grant:
    """Trusted adapter capability: identity, not just values, is checked."""
    epoch:int
    owner:int
    receipt:Receipt

@dataclass(frozen=True)
class Reply:
    txid:int
    name:str
    outcome:str
    code:str
    generation:int|None=None
    sha256:str|None=None
    lba:int|None=None
    phase:str|None=None
    attempts:int=0
    os_errno:int|None=None
    affected_file:str|None=None

    @property
    def message(self):
        # Only bounded protocol values, no host path or raw exception.
        if self.outcome=="COMMITTED":return f"{self.name}: Saved and verified. Remount to use the new volume generation."
        if self.outcome in ("PROPOSED_VISIBLE","PRIOR_VISIBLE","OTHER_GENERATION"):
            return f"{self.name}: Current generation inspected ({self.outcome}). This is not a durability guarantee."
        msg=f"{self.name}: "+MESSAGES.get(self.code,"Storage operation failed.")
        if self.lba is not None:msg+=f" LBA {self.lba}."
        if self.affected_file and self.affected_file!=self.name:msg+=f" Affected file: {self.affected_file}."
        if self.outcome=="UNKNOWN":msg+=" Inspect the volume; do not retry."
        elif self.outcome=="UNCHANGED":msg+=" No new generation was published by this operation."
        return msg

@dataclass(frozen=True)
class StageStatus:
    txid:int
    received:int
    expected:int
    state:str
    result:Reply|None=None

@dataclass
class _Staged:
    ident:int
    name:str
    length:int
    digest:str
    replace:bool
    data:bytearray
    deadline:float
    last:tuple[int,bytes]|None=None
    result:Reply|None=None
    failure:TransactionError|None=None
    resolved:bool=False
    received:int=0

class WriteService:
    def __init__(self,store:GenerationStore,*,clock=time.monotonic,timeout=30):
        if not isinstance(store,GenerationStore):raise TypeError("trusted GenerationStore required")
        if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 1<=timeout<=300:raise ValueError("timeout 1..300 seconds")
        self._store=store;self._clock=clock;self._timeout=timeout
        self._lock=threading.RLock();self._epoch=0;self._count=0
        self._grant=None;self._snapshot=None;self._files=None;self._tx=None;self._revoked=False

    def _time(self):
        v=self._clock()
        if type(v) not in (int,float) or not math.isfinite(v):raise ServiceError("CLOCK_FAULT")
        return v

    def _uncertain(self):
        return self._tx is not None and self._tx.result is not None and self._tx.result.outcome=="UNKNOWN" and not self._tx.resolved

    def _clear(self):
        # Drop all staged and pinned host data; no persistent mutation.
        self._tx=None;self._grant=None;self._snapshot=None;self._files=None;self._revoked=False

    def _expire(self):
        t=self._tx
        if t is not None and t.result is None and self._time()>=t.deadline:
            self._clear();return True
        return False

    def _owner(self,g):
        if g is not self._grant or g is None or self._revoked:raise ServiceError("STALE_GRANT")
        if self._expire():raise ServiceError("EXPIRED")

    def _lookup(self,g,ident):
        self._owner(g);t=self._tx
        if type(ident) is not int or t is None or t.ident!=ident:raise ServiceError("STALE_TRANSACTION")
        return t

    def bind(self,owner,receipt):
        """Trusted host admission only; synchronous verified current receipt."""
        with self._lock:
            self._expire()
            if self._uncertain():raise ServiceError("UNCERTAIN")
            if self._grant is not None:raise ServiceError("BUSY")
            if type(owner) is not int or not 1<=owner<=65535:raise ServiceError("BAD_OWNER")
            if type(receipt) is not Receipt:raise ServiceError("BAD_RECEIPT")
            current=self._store.read()
            if current.receipt!=receipt:raise ServiceError("STALE_GENERATION")
            if self._epoch==MAX_ID:raise ServiceError("ID_EXHAUSTED")
            files=frozenset(r.name for r in parse_image(current.image).entries)
            self._epoch+=1;g=Grant(self._epoch,owner,receipt)
            self._grant=g;self._snapshot=current;self._files=files
            return g

    def begin(self,g,name,length,digest,*,replace=False):
        with self._lock:
            self._owner(g)
            if self._tx is not None:raise ServiceError("BUSY")
            if type(name) is not str or not NAME.fullmatch(name):raise ServiceError("BAD_NAME")
            if type(length) is not int or not 0<=length<=MAX_FILE:raise ServiceError("BAD_LENGTH")
            if type(digest) is not str or not DIGEST.fullmatch(digest):raise ServiceError("BAD_DIGEST")
            if type(replace) is not bool:raise ServiceError("BAD_REPLACE")
            if name in self._files and not replace:raise ServiceError("EXISTS")
            if self._count==MAX_ID:raise ServiceError("ID_EXHAUSTED")
            deadline=self._time()+self._timeout
            self._count+=1
            self._tx=_Staged(self._count,name,length,digest,replace,bytearray(),deadline)
            return self._count

    def chunk(self,g,ident,offset,data):
        with self._lock:
            t=self._lookup(g,ident)
            if t.result is not None:raise ServiceError("TERMINAL")
            if type(offset) is not int or offset<0:raise ServiceError("BAD_OFFSET")
            if type(data) is not bytes or not 1<=len(data)<=MAX_CHUNK:raise ServiceError("BAD_CHUNK")
            pos=len(t.data)
            # Exact last accepted chunk ACK may be retransmitted without
            # any additional bytes or deadline renewal.
            if t.last==(offset,data):return pos
            if offset!=pos:raise ServiceError("BAD_OFFSET")
            if len(data)>t.length-pos:raise ServiceError("BAD_CHUNK")
            deadline=self._time()+self._timeout
            t.data.extend(data);t.last=(offset,data);t.deadline=deadline;t.received=len(t.data)
            return len(t.data)

    def status(self,g,ident):
        """Passive progress/terminal receipt: never issues an I/O write."""
        with self._lock:
            t=self._lookup(g,ident)
            return StageStatus(t.ident,t.received,t.length,
                               "TERMINAL" if t.result is not None else "STAGING",t.result)

    def expire_idle(self):
        """Trusted periodic idle check; cannot expire a terminal result."""
        with self._lock:return self._expire()

    @staticmethod
    def _backend_reply(t,f):
        if f.outcome not in ("UNCHANGED","UNKNOWN"):
            return Reply(t.ident,t.name,"UNKNOWN","BACKEND_OUTCOME_INVALID")
        return Reply(t.ident,t.name,f.outcome,f.kind,lba=f.lba,phase=f.phase,
                     attempts=f.attempts,os_errno=f.os_errno,affected_file=f.affected_file)

    def commit(self,g,ident):
        with self._lock:
            t=self._lookup(g,ident)
            if t.result is not None:return t.result
            if len(t.data)!=t.length:raise ServiceError("INCOMPLETE")
            blob=bytes(t.data)
            if hashlib.sha256(blob).hexdigest()!=t.digest:
                t.result=Reply(ident,t.name,"UNCHANGED","DIGEST_MISMATCH")
            else:
                # A latch BEFORE potentially irreversible work. Even
                # unexpected backend exceptions do not turn into retries.
                t.result=Reply(ident,t.name,"UNKNOWN","COMMIT_STARTED")
                try:
                    snap=self._store.update(g.receipt,{t.name:blob},replace=t.replace)
                    new=snap.receipt
                    t.result=Reply(ident,t.name,"COMMITTED","OK",new.generation,new.sha256)
                except TransactionError as f:
                    t.failure=f;t.result=self._backend_reply(t,f)
                except Exception:
                    t.result=Reply(ident,t.name,"UNKNOWN","BACKEND_FAILURE")
            t.data.clear();t.last=None
            return t.result

    def abort(self,g,ident):
        with self._lock:
            t=self._lookup(g,ident)
            if t.result is None:
                t.result=Reply(ident,t.name,"UNCHANGED","ABORTED");t.data.clear();t.last=None
            return t.result

    def release(self,g,ident):
        with self._lock:
            t=self._lookup(g,ident)
            if t.result is None:raise ServiceError("IN_PROGRESS")
            if self._uncertain():raise ServiceError("UNCERTAIN")
            self._clear()

    def revoke(self,g):
        """Trusted host operation. An uncertain terminal stays fenced."""
        with self._lock:
            if g is None or g is not self._grant:raise ServiceError("STALE_GRANT")
            if self._uncertain():self._revoked=True
            else:self._clear()

    def reconcile(self):
        """Trusted host read-only operation; never re-execute a commit."""
        with self._lock:
            t=self._tx
            if not self._uncertain():raise ServiceError("NO_UNCERTAIN")
            if t.failure is None or t.failure.outcome!="UNKNOWN" or t.failure.proposed is None:
                raise ServiceError("MANUAL_RECONCILIATION_REQUIRED")
            try:
                status,snap=self._store.reconcile(t.failure)
            except TransactionError as f:
                return self._backend_reply(t,f)
            t.resolved=True
            r=snap.receipt
            # Deliberately keep original UNKNOWN result; this is a
            # separate observation of current identity, not a successful
            # replay and not a claim of power-loss durability.
            result=Reply(t.ident,t.name,status,"RECONCILED",r.generation,r.sha256)
            if self._revoked:self._clear()
            return result
