#!/usr/bin/env python3
"""Pinned host API through actual relative register RTL and native Atlas16."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_instruction_image import pack_image
from test_atlas_instruction_overlay_top import fixture
from atlas_overlay_host import load_pinned,OverlayLoadError,RUNNING,FAILED
from atlas_overlay_register_client import RegisterTransport
ROOT=Path(__file__).resolve().parents[1]
class RTLBus:
    def __init__(self,exe):
        self.p=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.reads=self.writes=self.revokes=0;self.mutate_epoch=False;self.acks=0
    def line(self,text):
        self.p.stdin.write(text+"\n");self.p.stdin.flush();r=self.p.stdout.readline().split()
        if not r:raise RuntimeError("offline register bus ended")
        return r
    def read_words(self,addresses):
        r=self.line("R "+str(len(addresses))+" "+" ".join(map(str,addresses)))
        assert r[0]=="R" and len(r)==len(addresses)+1
        self.reads+=len(addresses);values=list(map(int,r[1:]))
        if self.mutate_epoch and 30 in addresses:values[addresses.index(30)]^=1
        return tuple(values)
    def write_words(self,pairs):
        self.writes+=len(pairs);self.acks+=sum(a==35 for a,_ in pairs)
        assert self.line("W "+str(len(pairs))+" "+" ".join(str(x) for pair in pairs for x in pair))==["W"]
    def revoke(self):
        self.revokes+=1;assert self.line("L 0")==["L"]
    def close(self):
        self.p.stdin.write("Q\n");self.p.stdin.flush();self.p.stdin.close()
        assert self.p.wait(timeout=10)==0
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--verilator",type=Path,required=True);opt=a.parse_args()
    words=fixture();raw=struct.pack(f"<{len(words)}H",*words);image,m=pack_image(raw[:65536],[raw[65536:81920],raw[81920:]])
    pin=hashlib.sha256(raw).hexdigest();assert image==raw
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);hw=ROOT/"Hardware";exp=hw/"experimental"
        subprocess.run([str(opt.verilator.resolve()),"--cc","--exe","--build","-Wno-fatal","--top-module","atlas_overlay_reg_cosim_top","--Mdir",str(path/"obj"),"-j","2","-I"+str(hw),"-y",str(hw),"-y",str(exp),str(exp/"atlas_overlay_reg_cosim_top.sv"),str(ROOT/"Tools/atlas_overlay_register_cosim.cpp")],check=True,timeout=300)
        b=RTLBus(path/"obj/Vatlas_overlay_reg_cosim_top");t=RegisterTransport(b)
        try:
            receipt=load_pinned(t,image,m,pin,run=True);s=t.read_status()
            assert receipt.running and s.phase==RUNNING and s.digest==pin and not s.cpu_blocked
            assert b.line("T 70000")==["T"]
            debug=list(map(int,b.line("D")[1:]))
            assert debug[4:8]==[101,202,303,1] and debug[1]>=3 and debug[2:4]==[1,1] and debug[-1]==0,debug
            # A corrupted bus response identity must be detected before the
            # explicit register ACK, not merely by the higher-level client.
            b.mutate_epoch=True;acks=b.acks
            try:load_pinned(t,image,m,pin,run=True)
            except OverlayLoadError as exc:assert "held/unpublished state confirmed" in str(exc),str(exc)
            else:raise AssertionError("wrong identity accepted")
            assert b.acks==acks and b.revokes==1
            s=t.read_status();assert s.phase==FAILED and s.cpu_blocked and not s.lease_active and not s.image_ready
            print(f"PASS ATB1 pinned real native host: {b.reads} relative reads, {b.writes} writes, {b.acks} acknowledgements, genuine signatures/IRQ, bad identity never ACKed")
        finally:b.close()
if __name__=="__main__":main()
