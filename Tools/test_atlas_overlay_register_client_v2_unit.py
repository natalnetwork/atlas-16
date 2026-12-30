"""ATB2 host contract tests (fault injection at the relative bus boundary)."""
from atlas_overlay_register_client_v2 import RegisterTransportV2
from atlas_overlay_host import Request,Reply,OverlayLoadError,HALT,BEGIN_LOAD,WRITE_WORD,CHECK_WORD,COMMIT,RUN,FAILED,CAPABILITY2,ZERO_DIGEST
from atlas_overlay_register_client import GO,ACK

ATB2=0x41544232
PIN="12345678"*8
class FaultBus:
    def __init__(self):
        self.r={i:0 for i in range(64)}
        self.r.update({0:ATB2,2:CAPABILITY2,1:1|16|32,3:9,4:7})
        self.reads=[];self.writes=[];self.revokes=0;self.mutate=None;self.after_stage=None;self.after_go=None;self.after_ack=None;self.on_read=None
    def read_words(self,addresses):
        self.reads.append(addresses)
        if self.on_read:self.on_read(self,addresses)
        vals=tuple(self.r[a] for a in addresses)
        return self.mutate(addresses,vals) if self.mutate else vals
    def write_words(self,pairs):
        self.writes.extend(pairs)
        for a,v in pairs:
            self.r[a]=v
            if a in (*range(16,28),36):
                index=12 if a==36 else a-16
                self.r[14]|=1<<index
            if a==28 and v==GO:
                self.r[14]=0;self.r[1]|=6
                op=self.r[16]&15
                if op==HALT:self.r[3]+=1;self.r[4]=0
                else:self.r[4]+=1
                self.r[30]=self.r[3];self.r[31]=self.r[18]
                self.r[32]=self.r[36]<<16 if op==CHECK_WORD else 0
                if self.after_go:self.after_go(self)
            if a==35 and v==ACK:
                self.r[1]&=~6
                if self.after_ack:self.after_ack(self)
        if pairs and pairs[-1][0]==36 and self.after_stage:self.after_stage(self)
    def revoke(self):self.revokes+=1
    def count(self,a):return sum(x==a for x,_ in self.writes)

def reject(fn,needle=None):
    try:fn()
    except OverlayLoadError as exc:
        if needle:assert needle in str(exc),str(exc)
        return
    raise AssertionError("incorrectly accepted bus/request")

def status_tests():
    b=FaultBus();t=RegisterTransportV2(b)
    b.r[1]|=2<<9|128;b.r[5]=90112;b.r[15]=65536
    s=t.read_status()
    assert (s.capability,s.pages,s.written,s.verified,s.digest)==(CAPABILITY2,0,90112,65536,ZERO_DIGEST)
    assert any(5 in a and 15 in a for a in b.reads)
    b.r[1]=1|16|32|64|(4<<9)|(8<<13);b.r[15]=90112
    for i in range(6,14):b.r[i]=0x12345678
    s=t.read_status()
    assert (s.capability,s.pages,s.written,s.verified,s.digest)==(CAPABILITY2,8,90112,90112,PIN)
    # Strict rejection of busy and malformed status; no command is issued.
    for register,value in [(0,0x41544231),(2,0x41544f31),(1,1<<19),(1,9<<13|1),(1,7<<9|1),
                           (1,1|2|16|32),(1,1|4|16|32),(1,1|(1<<18)),(5,90113),(15,90113),(15,1<<17)]:
        b=FaultBus();b.r[register]=value
        if register==15:b.r[5]=90112
        reject(RegisterTransportV2(b).read_status);assert not b.writes
    b=FaultBus();b.r[5]=65536;b.r[15]=65535
    calls=0
    def torn(a,v):
        nonlocal calls
        if 5 in a:
            calls+=1
            q=list(v);q[a.index(5)]+=calls%2;return tuple(q)
        return v
    b.mutate=torn;reject(RegisterTransportV2(b).read_status,"unstable")
    assert calls==6 and not b.writes
    # Malformed ordered transport value shape/type.
    for vals in ([],(1,),tuple(True for _ in range(5)),tuple(1<<32 for _ in range(5))):
        b=FaultBus();b.mutate=lambda a,v:vals
        reject(RegisterTransportV2(b).read_status)
    # Revocation/FAILED state is readable, not confused with an active lease.
    b=FaultBus();b.r[1]=16|32|(FAILED<<9)|(1<<17)
    assert not RegisterTransportV2(b).read_status().lease_active
    return 19

def exchange_tests():
    # Real wire shape must carry high address and data in separate registers.
    for addr in (0,65535,65536,90111):
        b=FaultBus();t=RegisterTransportV2(b)
        r=t.exchange(Request(CHECK_WORD,9,7,address=addr,word=0xace1))
        assert r==Reply(9,7,0,0xace1)
        assert (19,addr) in b.writes and (36,0xace1) in b.writes
        assert b.count(28)==b.count(35)==1 and len(b.writes)==17
    b=FaultBus();assert RegisterTransportV2(b).exchange(Request(BEGIN_LOAD,9,7,pages=8,digest=PIN))==Reply(9,7,0,0)
    assert (16,0x82) in b.writes and (36,0) in b.writes and b.count(36)==1
    b=FaultBus();assert RegisterTransportV2(b).exchange(Request(HALT,9,7))==Reply(10,7,0,0)
    # HALT may start a fresh epoch even at the last sequence, but the
    # irreversible 32-bit identity must never wrap.
    b=FaultBus();b.r[4]=0xffffffff
    assert RegisterTransportV2(b).exchange(Request(HALT,9,0xffffffff))==Reply(10,0xffffffff,0,0)
    b=FaultBus();b.r[3]=0xffffffff
    reject(lambda:RegisterTransportV2(b).exchange(Request(HALT,0xffffffff,7)));assert not b.writes
    b=FaultBus();b.r[4]=0xffffffff
    reject(lambda:RegisterTransportV2(b).exchange(Request(WRITE_WORD,9,0xffffffff)));assert not b.writes
    for q in (Request(0,9,7),Request(8,9,7),Request(WRITE_WORD,9,7,address=90112),Request(WRITE_WORD,9,7,address=True),
              Request(BEGIN_LOAD,9,7,pages=9),Request(BEGIN_LOAD,9,7,pages=0),Request(RUN,9,7,word=1),
              Request(CHECK_WORD,9,7,word=65536),Request(CHECK_WORD,9,7,digest=PIN),
              Request(HALT,9,7,digest="x"*64),Request(HALT,8,7),Request(HALT,9,6)):
        b=FaultBus();reject(lambda:RegisterTransportV2(b).exchange(q));assert not b.writes
    # Wrong profile or stale status at the start; no fallback to ATB1.
    for register,value in [(0,0x41544231),(2,0x41544f31),(1,0),(1,1|2),(1,1|1<<17),(1,1|256),(14,1)]:
        b=FaultBus();b.r[register]=value
        reject(lambda:RegisterTransportV2(b).exchange(Request(HALT,9,7)));assert not b.writes
    for field,val in [(14,0xfff),(0,0x41544231),(2,0x41544f31),(3,10),(1,0)]:
        b=FaultBus();b.after_stage=lambda b:b.r.__setitem__(field,val)
        reject(lambda:RegisterTransportV2(b).exchange(Request(HALT,9,7)));assert b.count(28)==b.count(35)==0
    for field,val in [(30,10),(31,8),(32,1<<4),(32,(123<<16)|1),(32,0xffff0000),(0,0x41544231),(2,0x41544f31),(1,0),(1,1|2|4|(1<<18)),(1,1|2|4|256),(4,99)]:
        b=FaultBus();b.after_go=lambda b:b.r.__setitem__(field,val)
        reject(lambda:RegisterTransportV2(b).exchange(Request(CHECK_WORD,9,7,word=123)));assert b.count(28)==1 and b.count(35)==0
    # Stable reply fields must stay stable even across two response reads.
    b=FaultBus();reads=0
    def torn(a,v):
        nonlocal reads
        if 30 in a:
            reads+=1
            if reads==2:
                q=list(v);q[a.index(31)]^=1;return tuple(q)
        return v
    b.mutate=torn;reject(lambda:RegisterTransportV2(b).exchange(Request(HALT,9,7)));assert not b.count(35)
    # Timeout after GO or ACK failure never resubmits.
    b=FaultBus();b.after_go=lambda b:b.r.__setitem__(1,1|2|16|32|(1<<18))
    reject(lambda:RegisterTransportV2(b).exchange(Request(HALT,9,7)),"timeout");assert b.count(28)==1 and not b.count(35)
    for field,val in [(1,0),(3,11),(4,1),(14,1)]:
        b=FaultBus();b.after_ack=lambda b:b.r.__setitem__(field,val)
        reject(lambda:RegisterTransportV2(b).exchange(Request(HALT,9,7)));assert b.count(35)==1 and b.count(28)==1
    # Valid RUN reply alone is not sufficient; post-ACK state must run.
    b=FaultBus();reject(lambda:RegisterTransportV2(b).exchange(Request(RUN,9,7)),"did not release")
    assert b.count(35)==1 and b.count(28)==1
    b=FaultBus();b.after_ack=lambda b:b.r.__setitem__(1,1|64|5<<9|8<<13)
    assert RegisterTransportV2(b).exchange(Request(RUN,9,7))==Reply(9,7,0,0)
    b=FaultBus();RegisterTransportV2(b).revoke();assert b.revokes==1
    return 53
if __name__=="__main__":
    n=status_tests()+exchange_tests();print(f"PASS ATB2 split status and staged request boundary fault scenarios ({n} groups)")
