#!/usr/bin/env python3
"""Explicit IR2/ATO2 host against eight-bank RTL; no physical access."""
import argparse, dataclasses, hashlib, subprocess, tempfile
from pathlib import Path
from atlas_instruction_linker import link
from atlas_instruction_image import pack_image
from test_atlas_instruction_linker import ADDR
from test_atlas_overlay_host import RTL, reject
from atlas_overlay_host import (load_pinned, OverlayLoadError, WRITE_WORD,
    CHECK_WORD, RUN, COMMIT, COMMITTED, RUNNING, FAILED, EMPTY, Status)
ROOT=Path(__file__).resolve().parents[1]

class WideRTL(RTL):
    status_inject=None
    def read_status(self,cmd="S"):
        r=self.line(cmd)
        assert len(r)==24 and r[0]=="S",r
        assert all(r[i] in ("0","1") for i in (5,6,7,12,13,14)),r
        self.extra=list(map(int,r[15:]))
        values=list(map(int,r[1:11]))
        for i in (4,5,6):values[i]=bool(values[i])
        s=Status(*values,r[11],*map(lambda v:bool(int(v)),r[12:15]))
        return self.status_inject(s) if self.status_inject else s

def fixture():
    common="@12345\nD=A\n@GO7\n0;JMP\n(FAIL)\n@FAIL\n0;JMP\n(DONE)\n@DONE\n0;JMP\n"
    pages=[f"(P{i})\n@{50+i}\nM=D\n@{100+i}\nD=A\n@{40+i}\nM=D\n@"+
           (f"GO{i-1}" if i else "DONE")+"\n0;JMP\n" for i in range(8)]
    return link(common,pages,{f"GO{i}":(i,f"P{i}") for i in range(8)},ADDR,
                "FAIL",profile=8,preserve_d_scratch=9998)

class NoAccess:
    def __init__(self,status=None):self.reads=0;self.status=status
    def read_status(self):
        self.reads+=1
        if self.status is None:raise AssertionError("unexpected status read")
        return self.status
    def exchange(self,q):raise AssertionError("unexpected command")
    def revoke(self):raise AssertionError("unexpected revoke")

def preflight():
    image,m,_=fixture();pin=hashlib.sha256(image).hexdigest()
    a=NoAccess()
    for profile in (True,False,3,7,9,8.0,"8",None,4):
        reject(lambda:load_pinned(a,image,m,pin,profile=profile))
    reject(lambda:load_pinned(a,image,m,pin))
    reject(lambda:load_pinned(a,image,m,"0"*64,profile=8))
    reject(lambda:load_pinned(a,image,{**m,"physical_words":65536},pin,profile=8))
    reject(lambda:load_pinned(a,image,m,pin,profile=8,run=1))
    assert a.reads==0
    old,om=pack_image(b"\0\0",[])
    op=hashlib.sha256(old).hexdigest()
    reject(lambda:load_pinned(a,old,om,op,profile=8))
    s=Status(0x41544f31,0,0,EMPTY,True,True,False,0,0,0,"0"*64,True,False,False)
    a=NoAccess(s)
    reject(lambda:load_pinned(a,image,m,pin,profile=8))
    assert a.reads==1
    s=dataclasses.replace(s,capability=0x41544f32)
    a=NoAccess(s)
    reject(lambda:load_pinned(a,old,om,op))
    assert a.reads==1
    for changes in ({"pages":9},{"written":90113},{"written":90112,"verified":90113},
                    {"pages":True},{"written":True},{"capability":float(s.capability)}):
        a=NoAccess(dataclasses.replace(s,**changes))
        reject(lambda:load_pinned(a,image,m,pin,profile=8))
        assert a.reads==1
    print("PASS strict profiles and typed preflight: 22 rejected cases")
    return image,m,pin

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--verilator",type=Path)
    opt=arg.parse_args()
    image,m,pin=preflight()
    if not opt.verilator:return
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);hw=ROOT/"Hardware";exp=hw/"experimental"
        subprocess.run([str(opt.verilator.resolve()),"--cc","--exe","--build","-Wno-fatal",
            "--top-module","atlas_overlay2_cosim_top","--Mdir",str(p/"obj"),"-j","2",
            "-I"+str(hw),"-y",str(hw),str(hw/"hack_cpu.sv"),str(exp/"atlas_overlay2_cosim_top.sv"),
            str(ROOT/"Tools/atlas_overlay2_cosim.cpp")],check=True,timeout=300)
        t=WideRTL(p/"obj/Vatlas_overlay2_cosim_top")
        def load(run=False):return load_pinned(t,image,m,pin,profile=8,run=run)
        def failed():
            s=t.read_status()
            assert s.phase==FAILED and s.cpu_blocked and not s.image_ready and not s.lease_active
            assert not s.load_active and not s.verify_pending
        try:
            assert t.read_status().capability==0x41544f32
            r=load();s=t.read_status("T 100")
            assert (r.words,r.pages,r.running)==(90112,8,False) and s.phase==COMMITTED
            assert s.written==s.verified==90112 and t.extra[0]==0
            assert len(t.requests)==180227 and t.requests[-1].opcode==COMMIT
            assert [q.address for q in t.requests if q.opcode==CHECK_WORD]==list(range(90112))
            r=load(True);s=t.read_status("T 1000")
            assert r.running and s.phase==RUNNING and not s.cpu_blocked
            assert t.extra[1]==8 and t.extra[4:8]==[255,255,0,0] and not t.extra[-1],t.extra
            print("native eight-bank signatures:",t.extra)
            t.inject=lambda q,r:dataclasses.replace(r,epoch=r.epoch-1) if q.opcode==WRITE_WORD and q.address==65536 else r
            reject(lambda:load(True));failed();t.reopen()
            t.inject=lambda q,r:dataclasses.replace(r,word=r.word^1) if q.opcode==CHECK_WORD and q.address==90111 else r
            reject(lambda:load(True));failed();t.reopen()
            def lost(q,r):
                if q.opcode==RUN:raise TimeoutError("simulated lost RUN acknowledgement")
                return r
            t.inject=lost
            reject(lambda:load(True));failed()
            retired=t.extra[0];t.read_status("T 100");assert t.extra[0]==retired
            t.reopen();t.inject=None
            t.status_inject=lambda s:dataclasses.replace(s,written=90113) if s.phase==2 else s
            reject(lambda:load(True));failed();t.status_inject=None
            t.reopen();t.ignore_revoke=True
            t.inject=lambda q,r:dataclasses.replace(r,epoch=r.epoch-1) if q.opcode==WRITE_WORD and q.address==65536 else r
            try:
                load(True);raise AssertionError("accepted stale wide ACK")
            except OverlayLoadError as exc:assert "revocation unconfirmed" in str(exc)
            finally:t.ignore_revoke=False;t.revoke()
            assert t.revocations==6
            assert len(t.requests)==942101, len(t.requests)
            print(f"PASS explicit ATO2 host: {len(t.requests)} typed requests, four confirmed revocations, one detected unconfirmed")
        finally:t.close()
if __name__=="__main__":main()
