"""Actual Hack code banked workspace against independent ATX3 oracle."""
import struct
from hack_ref import Hack
from atlas_app import AppMachine,encode,TEXT,GUI,BOTH,START,KEY,ACTION,MODE
from test_atx3_native_event import run_cases,frame_from_ram,FRAME_WORDS
from test_atx3_native_ui import run_ui_cases
from test_atlas_basic_app import run_basic_cases
from test_atx3_native_load import cases,expect
from atlas_atx3_banked import assembled,LOCAL,STATE_BANKS,FRAME_BANKS

L=LOCAL;W=28672
class BankCPU(Hack):
    def __init__(self):
        super().__init__();self.ram[:]=[0xdead]*16384
        self.bank=0x4567;self.initial=self.bank;self.banks={b:[0xdead]*4096 for b in STATE_BANKS+FRAME_BANKS}
        self.loading=True;self.bounds=0;self.mem=0;self.active=0;self.fail_select=None;self.window_reads=0;self.window_writes=0
    def code_range(self,a):
        return L["code0"]<=a<L["code0"]+min(self.bounds,1632) or L["code1"]<=a<L["code1"]+max(self.bounds-1632,0)
    def read(self,a):
        a &= 32767
        if a==0x6430:return self.bank
        if W<=a<W+4096:
            assert not self.loading
            b=self.bank&0x3fff;offset=a-W;assert b in self.banks
            cap=64+self.mem if b in STATE_BANKS else FRAME_WORDS
            assert offset<cap,(self.pc,b,offset,cap)
            if b in (STATE_BANKS[self.active],FRAME_BANKS[self.active]):assert self.bank&0x4000
            self.window_reads+=1;return self.banks[b][offset]
        assert (self.loading and (a in (20,44,131) or 4096<=a<4096+self.bounds or L["loader"]<=a<L["loader"]+10)) or (not self.loading and (a==20 or a==L["loader"]+1 or self.code_range(a) or L["event"]<=a<L["event"]+50 or L["stack"]<=a<L["stack"]+64 or L["bank"]<=a<L["bank"]+3 or 256<=a<256+64+self.mem)),(self.pc,a,"read")
        return super().read(a)
    def write(self,a,v):
        a &= 32767;v &=65535
        if a==0x6430:
            assert not self.loading and (v==self.initial or (v&0x3fff) in self.banks),(self.pc,v)
            if self.fail_select==v:self.fail_select=None;return
            self.bank=v&0x7fff;return
        if W<=a<W+4096:
            assert not self.loading and not self.bank&0x4000
            b=self.bank&0x3fff;offset=a-W
            assert b in (STATE_BANKS[1-self.active],FRAME_BANKS[1-self.active]),(self.pc,b,self.active)
            assert offset<(64+self.mem if b in STATE_BANKS else FRAME_WORDS)
            self.window_writes+=1;self.banks[b][offset]=v;return
        assert (self.loading and (L["loader"]+1<=a<L["loader"]+10 or self.code_range(a))) or (not self.loading and (L["event"]+4<=a<L["event"]+50 or L["stack"]<=a<L["stack"]+64 or L["bank"]<=a<L["bank"]+3 or 256<=a<256+64+self.mem)),(self.pc,a,"write")
        super().write(a,v)

def run(cpu,rom,labels,entry,limit=3500000):
    cpu.pc=labels[entry]
    for c in range(limit):
        cpu.step(rom[cpu.pc])
        if cpu.pc==labels["RETURN"]:return c+1
    raise AssertionError(("banked timeout",entry,cpu.pc))

def loader_case(rom,labels,m,raw,n,s,classic=False):
    m.loading=True;m.ram[20]=1 if classic else 2;m.ram[44]=s;m.ram[131]=n
    m.bounds=min(n,len(raw),4096)//2
    m.ram[4096:6144]=struct.unpack("<2048H",raw[:4096].ljust(4096,b"\x00"))
    m.ram[L["loader"]]=labels["RETURN"]
    before=m.ram[:];bank=m.bank
    cycles=run(m,rom,labels,"ATX3_LOAD",200000)
    assert m.ram[L["loader"]+1]==(2 if classic else expect(raw,n,s))
    assert m.bank==bank
    if not classic and expect(raw,n,s)==1:
        image=before[4096:4096+m.bounds]
        split=min(m.bounds,1632)
        assert m.ram[L["code0"]:L["code0"]+split]==image[:split]
        assert m.ram[L["code1"]:L["code1"]+max(m.bounds-1632,0)]==image[split:]
    else:
        assert m.ram[L["code0"]:L["code0"]+1632]==before[L["code0"]:L["code0"]+1632]
        assert m.ram[L["code1"]:L["code1"]+416]==before[L["code1"]:L["code1"]+416]
    assert m.ram[4096:6144]==before[4096:6144]
    return cycles

def frame_ddr(m,bank):
    # Reuse reference decoder's expected frame offsets, not native code.
    ram=[0]*16384
    base=(256,12416)[bank]
    ram[base:base+FRAME_WORDS]=m.banks[FRAME_BANKS[bank]][:FRAME_WORDS]
    return frame_from_ram(ram,bank)

class BankNative:
    def __init__(self,rom,labels,image):
        self.rom=rom;self.labels=labels;self.m=BankCPU();self.m.mem=struct.unpack_from("<H",image,16)[0]
        self.loadcycles=loader_case(rom,labels,self.m,image,len(image),12)
        assert self.m.ram[L["loader"]+1]==1
        self.m.ram[4096:6144]=[0xdead]*2048
        self.m.ram[L["event"]+5:L["event"]+7]=[0,0]
        self.m.loading=False;self.cycles=0
    def event(self,kind,mode,value,expected,oracle=None):
        m=self.m;active=m.ram[L["event"]+6];m.active=active
        prior_state=m.banks[STATE_BANKS[active]][:];prior_frame=m.banks[FRAME_BANKS[active]][:]
        before=m.ram[:];m.ram[L["event"]:L["event"]+4]=[self.labels["RETURN"],kind,mode,value]
        c=run(m,self.rom,self.labels,"ATX3_EVENT");self.cycles+=c
        assert m.ram[L["event"]+4]==expected,(kind,mode,value,m.ram[L["event"]+4],expected)
        assert m.bank==m.initial
        assert m.banks[STATE_BANKS[active]]==prior_state and m.banks[FRAME_BANKS[active]]==prior_frame
        if expected!=1 or (kind==MODE and mode==before[L["event"]+5]):
            assert m.ram[L["event"]+5:L["event"]+7]==before[L["event"]+5:L["event"]+7]
        else:assert m.ram[L["event"]+6]==1-active
        if expected==1 and oracle is not None:
            b=m.ram[L["event"]+6];state=m.banks[STATE_BANKS[b]]
            assert m.ram[L["event"]+5]==oracle.frame.mode
            assert tuple(state[:64])==oracle._locals and tuple(state[64:64+m.mem])==oracle.memory
            assert frame_ddr(m,b)==oracle.frame
        return c

def main():
    rom,labels=assembled()
    m=BankCPU();count=cycles=0
    for raw,n,s in cases():
        cycles+=loader_case(rom,labels,m,raw,n,s);count+=1
    raw=encode([(18,35),(18,39),(21,0)],TEXT,0,65535,1,100)
    cycles+=loader_case(rom,labels,m,raw,len(raw),12,classic=True)
    print(f"PASS banked split validated image {count+1} cases, {cycles} Hack instructions")
    results=[f(rom,labels,factory=BankNative) for f in (run_cases,run_ui_cases,run_basic_cases)]
    # Execute a two-word opcode at the last primary pair, next opcode at
    # the beginning of overflow, and an entry at end of max-length image.
    code=[(13,809)]+[(1,0)]*808+[(18,35),(18,39),(21,0)]
    code += [(1,0)]*(1015-len(code))+[(18,35),(18,39),(21,0)]
    raw=encode(code,BOTH,0,1015,2048,100);n=BankNative(rom,labels,raw);a=AppMachine(raw,TEXT)
    n.event(START,TEXT,0,1,a);a.switch(GUI);n.event(MODE,GUI,0,1,a)
    # Reject classic entry with no bank access; selector mismatch before
    # first frame write fails closed and leaves prior state intact.
    n.m.ram[20]=1;n.event(MODE,TEXT,0,2);n.m.ram[20]=2
    badbank=FRAME_BANKS[1-n.m.ram[L["event"]+6]]
    n.m.fail_select=badbank;n.event(MODE,TEXT,0,2)
    a.switch(TEXT);n.event(MODE,TEXT,0,1,a)
    print(f"PASS banked ATX3 {sum(x for x,_ in results)+5} events incl split max image, classic and failed select; {sum(y for _,y in results)+n.cycles} Hack instructions; ROM {len(rom)-2} words")
if __name__=="__main__":main()
