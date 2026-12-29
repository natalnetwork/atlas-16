"""Independent executable transaction model, randomized multi-boot traces."""
from dataclasses import dataclass
from pathlib import Path
import argparse,random,subprocess,tempfile,shutil
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
LIMIT=15
FIRST=0x1111000000000001
MASK=(1<<64)-1
@dataclass
class Source:
    reset:bool=False
    fenced:bool=True
    valid:bool=False
    offer:bool=False
    boot:int=FIRST
    session:int=0
    offer_boot:int=0
    offer_last:int=0
    offer_session:int=0
    def line(self):
        flag=(int(self.reset)<<3)|(int(self.fenced)<<2)|(int(self.valid)<<1)|int(self.offer)
        return ' '.join(f'{v:x}' for v in (flag,self.boot,self.session,self.offer_boot,self.offer_last,self.offer_session))
class Model:
    def __init__(self):
        self.boot=FIRST;self.next_id=1;self.id=0;self.owned_session=0
        self.high_session=0;self.sample=None;self.phase="idle";self.armed=False;self.fault=False
        self.grants=self.revokes=self.faults=0
    def inspect(self,s):
        fault=self.fault or not s.boot or s.boot!=self.boot or (s.valid and not 0<s.session>=self.high_session)
        eligible=not(s.reset or s.fenced or fault) and s.valid
        live=eligible and s.session==self.owned_session
        ready=eligible and self.sample==s.session and self.phase=="idle" and self.armed and self.next_id<=LIMIT and (s.offer_boot,s.offer_last,s.offer_session)==(self.boot,self.next_id-1,s.session)
        active=self.phase=="live" and live
        return ready,fault,active,eligible,live
    def result(self,s):
        ready,fault,active,_,_=self.inspect(s)
        flag=int(ready)*16+int(fault)*8+int(self.next_id>LIMIT)*4+int(not active)*2+int(active)
        return ' '.join(f'{v:x}' for v in (flag,self.boot,self.id,self.owned_session,self.next_id-1))
    def advance(self,s):
        ready,fault,active,eligible,live=self.inspect(s)
        if s.reset:
            self.boot=s.boot;self.next_id=1;self.id=0;self.owned_session=0
            self.high_session=0;self.sample=None;self.phase="idle";self.armed=False;self.fault=not s.boot
            return
        old_phase=self.phase
        if fault and not self.fault:self.faults+=1
        self.fault=fault
        if s.valid:self.high_session=max(s.session,self.high_session)
        self.armed=eligible and self.sample==s.session and old_phase=="idle" and not s.offer
        self.sample=s.session if s.valid else None
        if ready and s.offer:
            self.id=self.next_id;self.next_id+=1;self.owned_session=s.session;self.phase="settling";self.grants+=1
        elif not live:
            if old_phase!="idle":self.revokes+=1
            self.phase="idle"
        elif old_phase=="settling":self.phase="live"
def generate(path):
    rng=random.Random(1612);m=Model();s=Source()
    with path.open('w') as f:
        # Many independent boots. Weighted state-aware changes avoid
        # spending the whole trace in a sticky fault state.
        for n in range(6000):
            s.reset=False
            if (m.fault and rng.random()<.30) or n%83==0:
                s.reset=True;s.boot=(FIRST+n+1)&MASK;s.valid=False;s.fenced=True;s.offer=False
                s.session=(1<<40)+n
                if rng.random()<.03:s.boot=0
            elif rng.random()<.12:
                # independently revoke/fence (same identity), move session
                # or restore validity; keep high-width test values.
                choice=rng.randrange(7)
                if choice==0:s.fenced=not s.fenced
                elif choice==1:s.valid=not s.valid
                elif choice==2:s.session=max(s.session,m.high_session)+1
                elif choice==3:s.session=max(0,m.high_session-1);s.valid=True
                elif choice==4:s.boot^=1<<41
                elif choice==5:s.session=0;s.valid=True
                else:s.fenced=False;s.valid=True;s.session=max(1,s.session,m.high_session)
            elif m.phase=="idle" and not m.fault and rng.random()<.35:
                s.fenced=False;s.valid=True;s.session=max(1,s.session,m.high_session)
            if not s.reset:
                if rng.random()<.52:s.offer=False
                elif rng.random()<.72:
                    s.offer=True
                    s.offer_boot,s.offer_last,s.offer_session=(s.boot,m.next_id-1,s.session)
                    if rng.random()<.2:
                        which=rng.randrange(3)
                        if which==0:s.offer_boot^=1<<37
                        if which==1:s.offer_last^=1<<39
                        if which==2:s.offer_session^=1<<43
            f.write(s.line()+"\n"+m.result(s)+"\n")
            m.advance(s)
            f.write(m.result(s)+"\n")
    assert m.grants>100 and m.revokes>80 and m.faults>40,(m.grants,m.revokes,m.faults)
    print("model:",m.grants,"allocations,",m.revokes,"revocations,",m.faults,"sticky faults")
def main():
    with tempfile.TemporaryDirectory(prefix="atlas-ne-auth-random-") as d:
        w=Path(d);trace=w/"trace";generate(trace)
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if (tool/"bin/iverilog").exists() else [shutil.which("iverilog") or "iverilog"]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if (tool/"bin/vvp").exists() else [shutil.which("vvp") or "vvp"]
        top="tb_ne2000_service_authority_random";out=w/"sim"
        subprocess.run([*cc,"-g2012","-s",top,"-o",str(out),str(HW/(top+".sv")),str(HW/"atlas_ne2000_service_authority.sv")],check=True)
        subprocess.run([*vm,str(out),f"+trace={trace}"],check=True,timeout=10)
if __name__=="__main__":main()
