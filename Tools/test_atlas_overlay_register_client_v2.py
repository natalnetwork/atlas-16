#!/usr/bin/env python3
"""ATB2 Python host through the actual wide register RTL and native CPU."""
import argparse,json,subprocess,tempfile
from pathlib import Path
from test_atlas_overlay_host2 import preflight
from test_atlas_overlay_register_client import RTLBus
from atlas_overlay_register_client_v2 import RegisterTransportV2
from atlas_overlay_host import load_pinned,OverlayLoadError,RUNNING,FAILED
from atlas_overlay_register_client import GO,ACK
ROOT=Path(__file__).resolve().parents[1]
TOP="atlas_overlay_reg2_cosim_top"
class WideBus(RTLBus):
    def __init__(self,exe):
        super().__init__(exe)
        self.go=0;self.high_words=0;self.high_checks=0;self.current_op=None;self.address=None
        self.fault=None;self.before_run_ack=None;self.lost_run=0;self.forged=0;self.ignore_revoke=False
        self.read_batches=0;self.write_batches=0;self.profile_reads=0
    def read_words(self,addresses):
        self.read_batches+=1;self.profile_reads+=0 in addresses and 2 in addresses
        vals=super().read_words(addresses)
        if self.fault=="epoch" and 30 in addresses:
            q=list(vals);q[addresses.index(30)]^=1;self.forged+=1;return tuple(q)
        if self.fault=="echo" and self.current_op==4 and self.address==90111 and 32 in addresses:
            q=list(vals);q[addresses.index(32)]^=1<<16;self.forged+=1;return tuple(q)
        return vals
    def write_words(self,pairs):
        self.write_batches+=1
        for a,v in pairs:
            if a==16:self.current_op=v&15
            if a==19:self.address=v
            if a==28 and v==GO:
                self.go+=1
                if self.address>=65536:
                    self.high_words+=1
                    if self.current_op==4:self.high_checks+=1
            if a==35 and v==ACK and self.current_op==6:
                self.before_run_ack=self.debug()
        super().write_words(pairs)
        if self.fault=="run_ack" and self.current_op==6 and (35,ACK) in pairs:
            self.lost_run+=1;raise TimeoutError("simulated lost RUN ACK delivery after actual register write")
    def debug(self):
        r=self.line("D")
        assert r[0]=="D" and len(r)==11,r
        return tuple(map(int,r[1:]))
    def revoke(self):
        if self.ignore_revoke:
            self.revokes+=1
        else:
            super().revoke()
    def reopen(self):
        self.fault=None;self.ignore_revoke=False
        assert self.line("L 1")==["L"]
    def load_metrics(self):
        return dict(reads=self.reads,writes=self.writes,acks=self.acks,go=self.go,
                    read_batches=self.read_batches,write_batches=self.write_batches,profile_reads=self.profile_reads,
                    high_addresses=self.high_words,high_checks=self.high_checks,ticks=self.debug()[-1])
def main():
    arg=argparse.ArgumentParser(description=__doc__);arg.add_argument("--verilator",type=Path,required=True)
    arg.add_argument("--report",type=Path);arg.add_argument("--measure",action="store_true")
    opt=arg.parse_args()
    image,m,pin=preflight()
    assert len(image)==180224
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);hw=ROOT/"Hardware";exp=hw/"experimental"
        subprocess.run([str(opt.verilator.resolve()),"--cc","--exe","--build","-Wno-fatal",
            "--top-module",TOP,"--Mdir",str(path/"obj"),"-j","2","-I"+str(hw),"-y",str(hw),"-y",str(exp),
            str(hw/"hack_cpu.sv"),str(exp/(TOP+".sv")),str(ROOT/"Tools/atlas_overlay_register2_cosim.cpp")],check=True,timeout=300)
        exe=path/"obj"/("V"+TOP)
        b=WideBus(exe);t=RegisterTransportV2(b)
        def load(run=True):return load_pinned(t,image,m,pin,profile=8,run=run)
        def fail(expected,*,unconfirmed=False):
            try:load()
            except OverlayLoadError as exc:
                assert expected in str(exc),str(exc)
                assert ("revocation unconfirmed" if unconfirmed else "held/unpublished state confirmed") in str(exc),str(exc)
            else:raise AssertionError("invalid load accepted")
            if not unconfirmed:
                s=t.read_status();assert not s.lease_active and s.cpu_blocked and s.host_hold and not s.image_ready and s.phase==FAILED
                n=b.debug()[0];assert b.line("T 100")==["T"] and b.debug()[0]==n
        try:
            # One full image executes the actual CPU's descending selectors 7..0.
            s=t.read_status();assert s.capability==0x41544f32 and s.pages==0
            r=load();s=t.read_status()
            assert r.running and not r.physical_access_allowed and (r.pages,r.words,r.digest)==(8,90112,pin)
            assert s.phase==RUNNING and s.written==s.verified==90112 and s.pages==8 and not s.cpu_blocked
            assert b.before_run_ack[0]==0 and b.before_run_ack[1]==0,b.before_run_ack
            assert b.line("T 1000")==["T"]
            debug=b.debug()
            assert debug[1:8]==(8,0,0,255,255,0,0) and debug[8]==0 and debug[0]>0,debug
            assert b.go==b.acks==180228 and b.high_words==2*(90112-65536) and b.high_checks==90112-65536
            success=b.load_metrics();print("SUCCESS",success,"actual native signatures",debug,flush=True)
            # Forged response identity at first HALT never receives ACK.
            ack=b.acks;go=b.go;b.fault="epoch";fail("mismatched response")
            assert b.acks==ack and b.go==go+1 and b.forged==2 and b.revokes==1
            b.reopen()
            # Corrupt last actual check reply; no ACK, no RUN/COMMIT issued.
            ack=b.acks;go=b.go;forged=b.forged;b.fault="echo";fail("readback mismatch")
            assert b.go-go==180226 and b.acks-ack==180225 and b.forged-forged==2 and b.revokes==2
            print("REJECT final wide echo: exact last CHECK reply unacknowledged, lease revoked",flush=True)
            b.reopen()
            # Actual RUN ACK reaches RTL but the client loses its completion.
            # The higher-level loader must revoke, never retry RUN.
            ack=b.acks;go=b.go;b.fault="run_ack";fail("lost RUN ACK delivery")
            assert b.go-go==b.acks-ack==180228 and b.lost_run==1 and b.revokes==3
            print("REJECT lost RUN acknowledgement: real release revoked; no retry",flush=True)
            # If the outer supervisor fails to revoke, the client must
            # never turn the failed cleanup into a confirmed success.
            b.reopen();b.ignore_revoke=True;b.fault="epoch";ack=b.acks;go=b.go
            fail("mismatched response",unconfirmed=True)
            assert b.acks==ack and b.go==go+1 and b.revokes==4
            b.ignore_revoke=False;b.fault=None;b.revoke()
            s=t.read_status();assert not s.lease_active and s.cpu_blocked and not s.image_ready
            print("REJECT supervisor-revoke failure: unconfirmed until explicit actual revoke",flush=True)
            ledger=dict(schema="atlas-overlay-register-client-v2-v1",measurement="actual same-clock RTL relative bus + native ATO2 CPU; no physical timing",
                        fixture_sha256=pin,words=90112,success=success,final=b.load_metrics(),confirmed_failure_revokes=3,unconfirmed_failure_revokes=1,actual_manual_cleanup=1,total_revocation_calls=b.revokes,
                        forged_words=b.forged,lost_run=b.lost_run)
            if opt.report:opt.report.write_text(json.dumps(ledger,indent=2)+"\n")
            if not opt.measure:assert ledger==json.loads((ROOT/"Spec/atlas_overlay_register_client_v2_budget.json").read_text())
            print("PASS ATB2 native host",json.dumps(ledger),flush=True)
        finally:b.close()
if __name__=="__main__":main()
