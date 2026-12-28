"""Actual native event core: independent Python oracle and rollback checks.
Typed UI is deliberately rejected by this isolated stage.
"""
from pathlib import Path
import struct,random
from test_atx3_native_load import ROOT,first_pass,second_pass
from hack_ref import Hack
from atlas_app import AppMachine,AppError,encode,TEXT,GUI,BOTH,START,KEY,ACTION,MODE
from atlas_edit_app import editor_image
END=[(18,35),(18,39),(21,0)]
STATUS={"APP_STACK":3,"APP_PC":4,"APP_BUDGET":5,"APP_MEMORY":6,"APP_UI":7,"APP_MODE":8,"APP_EVENT":9}

class CPU(Hack):
    def read(self,a):
        a &= 32767
        assert a in (44,131) or 4096<=a<self.bound or 6144<=a<self.cbound or 9000<=a<9010 or 9100<=a<9150 or 9200<=a<9264 or any(b<=a<b+64+self.mem for b in (10000,12112)),(self.pc,a,"read")
        return super().read(a)
    def write(self,a,v):
        a &= 32767
        assert 9001<=a<9010 or (self.loading and 6144<=a<self.cbound) or (not self.loading and (9104<=a<9150 or 9200<=a<9264 or self.work<=a<self.work+64+self.mem)),(self.pc,a,"write")
        super().write(a,v)

def assembled():
    src=["(RETURN)","@RETURN","0;JMP"] + (ROOT/"Software/os/atx3_load.asm").read_text().splitlines()+(ROOT/"Software/os/atx3_event.asm").read_text().splitlines()
    labels=first_pass(src);return [int(w,2) for w in second_pass(src,labels.copy())],labels

class Native:
    def __init__(self,rom,labels,image):
        self.rom=rom;self.labels=labels;self.m=CPU();self.m.ram[:]=[0xdead]*16384
        self.m.loading=True;self.m.mem=struct.unpack_from("<H",image,16)[0]
        self.m.bound=4096+len(image)//2;self.m.cbound=6144+len(image)//2
        self.m.ram[44]=12;self.m.ram[131]=len(image)
        self.m.ram[4096:self.m.bound]=struct.unpack(f"<{len(image)//2}H",image)
        self.m.ram[9000]=labels["RETURN"]
        self.run("ATX3_LOAD")
        assert self.m.ram[9001]==1
        self.m.ram[4096:6144]=[0xdead]*2048 # validated copy is the only code source
        self.m.ram[9105:9107]=[0,0]
        self.m.loading=False;self.cycles=0
    def run(self,entry):
        self.m.pc=self.labels[entry]
        for c in range(2500000):
            self.m.step(self.rom[self.m.pc])
            if self.m.pc==self.labels["RETURN"]:return c+1
        raise AssertionError("bounded native event timeout")
    def event(self,kind,mode,value,expected,oracle=None):
        m=self.m;active=m.ram[9106]
        base=(10000,12112)[active];m.work=(12112,10000)[active]
        before=m.ram[:];m.ram[9100:9104]=[self.labels["RETURN"],kind,mode,value]
        c=self.run("ATX3_EVENT");self.cycles+=c
        assert m.ram[9104]==expected,(kind,mode,value,m.ram[9104],expected)
        assert before[base:base+64+m.mem]==m.ram[base:base+64+m.mem]
        if expected!=1 or (kind==MODE and mode==before[9105]):
            assert m.ram[9105:9107]==before[9105:9107]
        else:
            assert m.ram[9106]==1-active, "success must publish inactive bank"
        if expected==1 and oracle is not None:
            b=(10000,12112)[m.ram[9106]]
            assert m.ram[9105]==oracle.frame.mode
            assert tuple(m.ram[b:b+64])==oracle._locals
            assert tuple(m.ram[b+64:b+64+m.mem])==oracle.memory
        return c

def run_cases(rom,labels,factory=Native):
    count=cycles=0
    # Arithmetic and stack/local/memory operations; exact comparison across
    # opposite signs prevents using only wrapped difference for signed LT.
    rng=random.Random(163)
    pairs=[(0,0),(0,65535),(32767,32768),(32768,32767),(65535,1),(0,32768)]+[(rng.randrange(65536),rng.randrange(65536)) for _ in range(24)]
    for op in (4,5,6,7,8,9,11,12):
        for a,b in pairs:
            ops=[(1,0),(1,a),(1,b),(op,0)]
            if op==4:ops += [(16,63)] # preserve remaining swapped word
            ops += [(20,0),(1,0),(19,0),(3,0),(16,0),(10,0),(16,1)]+END
            raw=encode(ops,TEXT,0,65535,1,100)
            n=factory(rom,labels,raw);oracle=AppMachine(raw,TEXT);cycles+=n.event(START,TEXT,0,1,oracle);count+=1
    # Both profiles share state, event kind/value/mode, memory/locals and
    # conditional jumps. Mode same no-op; invalid keys/mode/actions rejected.
    ops=[(1,0),(1,0),(19,0),(1,1),(5,0),(20,0),(18,32),(16,0),(18,33),(16,1),(18,34),(16,2),(1,0),(14,15),(13,14)]+END
    raw=encode(ops,BOTH,0,0,4,50);n=factory(rom,labels,raw);a=AppMachine(raw,TEXT)
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for kind,mode,val in [(KEY,TEXT,ord("A")),(KEY,TEXT,261),(MODE,GUI,0),(KEY,GUI,262),(MODE,GUI,0),(MODE,TEXT,0)]:
        a.key(val) if kind==KEY else a.switch(mode)
        cycles+=n.event(kind,mode,val,1,a);count+=1
    for kind,mode,val,want in [(KEY,GUI,65,9),(KEY,TEXT,127,9),(KEY,TEXT,65535,9),(ACTION,TEXT,1,9),(START,TEXT,0,9),(MODE,2,1,9),(MODE,3,0,8)]:
        cycles+=n.event(kind,mode,val,want);count+=1
    # Write speculative state before triggering fault on mode switch.
    for bad,want in [
        ([(1,0),(1,7),(20,0),(2,0)],3),
        ([(1,0),(1,9),(20,0),(1,4),(19,0)],6),
        ([(1,0),(1,9),(20,0),(1,65535),(19,0)],6),
        ([(1,0),(1,9),(20,0),(1,4),(1,3),(20,0)],6),
        ([(1,0),(1,9),(20,0),(13,6)],5),
        ([(1,0),(1,9),(20,0)],4),
        ([(1,0),(1,9),(20,0),(21,0)],7),
        ([(1,0),(1,9),(20,0),(18,39),(21,0)],7),
        ([(1,0),(1,9),(20,0),(18,35),(18,35)],7),
        ([(1,0),(1,9),(20,0),(18,35),(18,39),(18,39)],7),
        ([(1,0),(1,9),(20,0),(18,35),(18,39),(1,1),(21,0)],3),
        ([(1,1)]*65,3),
        ([(1,1)]*64+[(3,0)],3),
        ([(18,35),(18,36)],10),([(18,37)],10),([(18,38)],10)]:
        raw=encode(END+bad,BOTH,0,3,4,100)
        n=factory(rom,labels,raw);a=AppMachine(raw,TEXT)
        cycles+=n.event(START,TEXT,0,1,a);count+=1
        if want!=10:
            try:a.switch(GUI)
            except AppError as e:assert STATUS[e.code]==want,(e.code,want,bad)
            else:raise AssertionError(bad)
        cycles+=n.event(MODE,GUI,0,want);count+=1
        cycles+=n.event(KEY,TEXT,10,1,a);count+=1
    for mode in (TEXT,GUI):
        raw=encode(END,mode,0 if mode==TEXT else 65535,0 if mode==GUI else 65535,2048,3)
        n=factory(rom,labels,raw);a=AppMachine(raw,mode)
        cycles+=n.event(START,mode,0,1,a);count+=1
        cycles+=n.event(MODE,GUI if mode==TEXT else TEXT,0,8);count+=1
    # Last valid local and memory address; full state copy on two events.
    raw=encode([(1,2047),(18,33),(20,0),(1,2047),(19,0),(16,63)]+END,BOTH,0,0,2048,50)
    n=factory(rom,labels,raw);a=AppMachine(raw,TEXT)
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    a.key(262);cycles+=n.event(KEY,TEXT,262,1,a);count+=1
    a.switch(GUI);cycles+=n.event(MODE,GUI,0,1,a);count+=1
    raw=editor_image();n=factory(rom,labels,raw)
    cycles+=n.event(START,TEXT,0,10);count+=1
    return count,cycles

def main():
    rom,labels=assembled();count,cycles=run_cases(rom,labels)
    print(f"PASS native ATX3 event subset {count} events, {cycles} Hack instructions, combined isolated ROM {len(rom)-2} words")
if __name__=="__main__":main()
