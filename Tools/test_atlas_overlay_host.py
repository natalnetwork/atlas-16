#!/usr/bin/env python3
"""Real Python client -> typed subprocess adapter -> actual Atlas16 RTL."""
import argparse, dataclasses, hashlib, subprocess, struct, tempfile
from pathlib import Path
from atlas_instruction_image import pack_image
from test_atlas_instruction_overlay_top import fixture
from atlas_overlay_host import (Status,Request,Reply,load_pinned,OverlayLoadError,
    HALT,BEGIN_LOAD,WRITE_WORD,CHECK_WORD,COMMIT,RUN,EMPTY,COMMITTED,RUNNING,FAILED)
ROOT=Path(__file__).resolve().parents[1]
class RTL:
    def __init__(self,exe):
        self.p=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.requests=[];self.revocations=0;self.extra=[];self.inject=None;self.ignore_revoke=False
    def line(self,text):
        self.p.stdin.write(text+"\n");self.p.stdin.flush()
        out=self.p.stdout.readline().split()
        if not out:raise RuntimeError("offline RTL adapter ended")
        return out
    def read_status(self,cmd="S"):
        r=self.line(cmd);assert r[0]=="S" and len(r)==24,r
        self.extra=list(map(int,r[15:]))
        values=list(map(int,r[1:11]))
        for i in (4,5,6):values[i]=bool(values[i])
        return Status(*values,r[11],*map(lambda v:bool(int(v)),r[12:15]))
    def exchange(self,request):
        self.requests.append(request)
        r=self.line(f"R {request.opcode} {request.epoch} {request.sequence} {request.pages} {request.address} {request.word} {request.digest}")
        assert r[0]=="R" and len(r)==5,r
        ans=Reply(*map(int,r[1:]))
        if self.inject:ans=self.inject(request,ans)
        return ans
    def revoke(self):
        self.revocations+=1
        if not self.ignore_revoke:self.read_status("L 0")
    def reopen(self):
        self.read_status("L 1")
    def close(self):
        self.p.stdin.write("Q\n");self.p.stdin.flush();self.p.stdin.close()
        if self.p.wait(timeout=10)!=0:raise RuntimeError("RTL process failed")
def reject(call):
    try:call()
    except (ValueError,OverlayLoadError):return
    raise AssertionError("unexpected accepted invalid load")
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--verilator",type=Path,required=True);opt=a.parse_args()
    words=fixture();raw=struct.pack(f"<{len(words)}H",*words)
    image,m=pack_image(raw[:65536],[raw[65536:81920],raw[81920:]])
    pin=hashlib.sha256(raw).hexdigest();assert image==raw
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);hw=ROOT/"Hardware";exp=hw/"experimental"
        subprocess.run([str(opt.verilator.resolve()),"--cc","--exe","--build","-Wno-fatal","--top-module","atlas_overlay_cosim_top","--Mdir",str(path/"obj"),"-j","2","-I"+str(hw),"-y",str(hw),"-y",str(exp),str(exp/"atlas_overlay_cosim_top.sv"),str(ROOT/"Tools/atlas_overlay_cosim.cpp")],check=True,timeout=300)
        t=RTL(path/"obj/Vatlas_overlay_cosim_top")
        try:
            s=t.read_status();assert s.phase==EMPTY and s.host_hold and s.cpu_blocked and not s.image_ready
            reject(lambda:load_pinned(t,image,m,"0"*64,run=True))
            reject(lambda:load_pinned(t,image,m,None,run=True))
            reject(lambda:load_pinned(t,bytearray(image),m,pin,run=True))
            reject(lambda:load_pinned(t,image,{**m,"physical_access_allowed":True},pin,run=True))
            reject(lambda:load_pinned(t,image,m,pin,run=1))
            assert not t.requests and not t.revocations
            r=load_pinned(t,image,m,pin)
            s=t.read_status("T 100")
            assert r.digest==pin and r.words==len(words) and r.pages==3 and not r.running
            assert s.phase==COMMITTED and s.host_hold and s.cpu_blocked and s.image_ready and s.digest==pin and t.extra[0]==0
            assert len(t.requests)==2*len(words)+3 and t.requests[-1].opcode==COMMIT
            r=load_pinned(t,image,m,pin,run=True)
            s=t.read_status("T 70000")
            assert r.running and s.phase==RUNNING and not s.host_hold and not s.cpu_blocked
            assert t.extra[4:8]==[101,202,303,1] and t.extra[1]>=3 and t.extra[2:4]==[1,1] and not t.extra[-1],t.extra
            print("native probe execution:",t.extra)
            # Forged acknowledgement cannot silently be treated as success.
            t.inject=lambda q,r:dataclasses.replace(r,epoch=r.epoch-1) if q.opcode==WRITE_WORD and q.address==0 else r
            reject(lambda:load_pinned(t,image,m,pin,run=True))
            s=t.read_status();assert s.phase==FAILED and s.cpu_blocked and not s.image_ready and not s.lease_active and not s.load_active and not s.verify_pending and t.revocations==1
            t.reopen()
            # Mutated real readback response (transport tampering, not a mock store).
            t.inject=lambda q,r:dataclasses.replace(r,word=r.word^1) if q.opcode==CHECK_WORD and q.address==0 else r
            reject(lambda:load_pinned(t,image,m,pin,run=True))
            s=t.read_status();assert s.phase==FAILED and s.cpu_blocked and not s.image_ready and not s.lease_active and not s.load_active and not s.verify_pending and t.revocations==2
            t.reopen()
            # Timeout after actual RUN acknowledgement: client cannot claim success,
            # must revoke through trusted lease; no further native retirement.
            def lost(q,r):
                if q.opcode==RUN:raise TimeoutError("simulated lost RUN acknowledgement")
                return r
            t.inject=lost
            reject(lambda:load_pinned(t,image,m,pin,run=True))
            s=t.read_status();retired=t.extra[0]
            assert s.phase==FAILED and s.cpu_blocked and not s.image_ready and not s.lease_active and not s.load_active and not s.verify_pending and t.revocations==3
            t.read_status("T 100");assert t.extra[0]==retired
            # A malfunctioning outer adapter must not be declared safely revoked
            # merely because a partially uploaded candidate happens to be held.
            t.reopen();t.ignore_revoke=True
            t.inject=lambda q,r:dataclasses.replace(r,epoch=r.epoch-1) if q.opcode==WRITE_WORD and q.address==0 else r
            try:
                load_pinned(t,image,m,pin,run=True)
                raise AssertionError("incorrect success on injected forged epoch")
            except OverlayLoadError as exc:
                assert "revocation unconfirmed" in str(exc),str(exc)
            finally:
                t.ignore_revoke=False;t.revoke()
            before=len(t.requests);t.inject=None
            reject(lambda:load_pinned(t,image,m,pin,run=True))
            assert len(t.requests)==before,"disconnected typed lease must not issue a command"
            print(f"PASS pinned host client on real logical top: {len(t.requests)} typed requests, three verified lease revocations, one detected unconfirmed revocation, exact bank/IRQ signatures")
        finally:t.close()
if __name__=="__main__":main()
