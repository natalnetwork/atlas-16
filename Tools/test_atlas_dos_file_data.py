"""Actual native staged file reader + existing storage.asm, modeled MMIO backend."""
import random,struct,unittest
from atlas_dos_file_data import *
from atlasfs import build_image,parse_image
from hack_ref import Hack
from test_atlas_dos_metadata import header
from test_atlas_dos_snapshot import DEFAULT_LEASE
from dataclasses import dataclass

def packed_words(raw):return list(struct.unpack(f'<{len(raw)//2}H',raw))

class Guest(Hack):
    def __init__(self,rom,labels,image):
        super().__init__();self.rom=rom;self.l=labels;self.image=image
        self.ram[LEASE:LEASE+5]=DEFAULT_LEASE;self.ram[45:50]=header(image);self.ram[20]=2;self.ram[31]=2;self.ram[ARM]=1
        self.selector=0x4567;self.bank=[0xbeef]*4096;self.lba=0;self.idx=0;self.dev=1;self.delay=0;self.mode=''
        self.reads=self.writes=self.retires=self.hal_words=0;self.requests=[];self.commits=[];self.fault_write=-1;self.flip_read=-1;self.flip_commit=False
        self.ram[44]=8;self.ram[110:115]=[0xface]*5;self.ram[131]=0x1234;self.ram[4096:6144]=[0xabcd]*2048
        self.legacy=self.ram[44:45],self.ram[110:115],self.ram[131],self.ram[4096:6144]
    def read(self,a):
        if a==0x6430:return self.selector
        if WINDOW<=a<WINDOW+4096:
            assert self.selector==WP and a<WINDOW+2048
            self.reads+=1
            if a-WINDOW==self.flip_read:self.flip_read=-1;self.ram[LEASE+3]^=1
            return self.bank[a-WINDOW]
        if a==0x6481:
            if self.dev==3 and self.delay and self.mode!='timeout':
                self.delay-=1
                if self.delay==0:self.dev=13 if self.mode=='device' else 21
            return self.dev
        if a==0x6485:
            assert self.dev==149 and 0<=self.idx<256
            self.hal_words+=1
            return struct.unpack_from('<H',self.image,self.lba*512+self.idx*2)[0]
        if a==0x6486:return int(self.mode=='device')
        if a<16384:
            assert a==20 or 21<=a<=42 or 45<=a<=49 or LEASE<=a<LEASE+5 or OP<=a<HEADER+5 or 3840<=a<4096,('foreign read',a,self.pc)
        return super().read(a)
    def write(self,a,v):
        if a==0x6430:
            assert v in (BANK,WP,0x4567);self.selector=v;return
        if WINDOW<=a<WINDOW+4096:
            assert self.selector==BANK and self.ram[STATE]==1 and a<WINDOW+2048
            self.writes+=1;self.bank[a-WINDOW]=v^(a-WINDOW==self.fault_write);return
        if a==0x6482:self.lba=v;return
        if a==0x6483:assert v==0;return
        if a==0x6480:
            if v==2:
                assert self.dev==1 and 0<self.lba<len(self.image)//512
                self.requests.append(self.lba);self.dev=3;self.delay=3;return
            if v==4:assert self.dev==3;self.dev=13;return
            if v==0:assert self.dev in (13,21,149);self.dev=1;return
            raise AssertionError(('illegal storage command',v))
        if a==0x6484:
            assert self.dev in (21,149) and v<256;self.idx=v;self.dev=149;return
        if a<16384:
            assert (27<=a<=42 or OUT<=a<HEADER+5 or 3840<=a<4096),('foreign write',a,self.pc)
            if a==OUT and v:
                assert self.selector==0x4567 and self.ram[BANK_BUSY]==0
                assert self.ram[STATE]!=1
                self.commits.append((v,*self.ram[OUT+1:OUT+5]))
            if a==OUT+2 and v and self.flip_commit:
                self.flip_commit=False;self.ram[LEASE+3]^=1
        return super().write(a,v)
    def until(self,entry,targets):
        self.pc=self.l[entry]
        for n in range(250000):
            if self.pc in [self.l[t] for t in targets]:
                self.retires+=n;return next(t for t in targets if self.pc==self.l[t])
            self.step(self.rom[self.pc])
        raise AssertionError(('timeout',entry,self.pc))
    def call(self,op,owner=7,token=0,index=0):
        self.ram[OP:INDEX+1]=[op,owner,token,index]
        dest=self.until('DATA_ENTRY',['DATA_RETURN','DATA_YIELD','DATA_TRAP'])
        assert self.legacy==(self.ram[44:45],self.ram[110:115],self.ram[131],self.ram[4096:6144])
        assert self.selector==0x4567 and self.ram[BANK_BUSY]==0
        if dest=='DATA_YIELD':assert self.ram[OUT:OUT+5]==[0]*5
        return dest
    def drain(self):
        for i in range(1000):
            if self.ram[27]==0 and self.ram[33]==0 and self.ram[31]!=1:return
            self.until('SECTOR_STEP',['DATA_HAL_RETURN'])
            if self.mode=='timeout' and self.dev==3:self.ram[21]=(self.ram[35]+1000)&65535
        raise AssertionError('HAL timeout')
    def open(self,e,owner=7,patch=None):
        self.ram[LB:SUM+1]=[e.first_lba,e.sectors,e.size_bytes&65535,e.size_bytes>>16,e.checksum]
        if patch:patch(self)
        return self.call(1,owner)
    def complete(self,action=None):
        count=0
        while self.ram[STATE]==1:
            assert count<8 and self.ram[OUT:OUT+5]==[0]*5
            self.drain()
            if action:action(self,count)
            self.call(2,owner=999,token=0,index=65535) # resume ignores request payload
            count+=1
        return count
    def output(self):return self.ram[OUT:OUT+5]

def make_volume():
    sizes=(0,1,2,3,511,512,513,1023,1024,1025,2047,2048,2049,4095,4096,4097,65536)
    rng=random.Random(0xdd3)
    im=build_image({f'F{i:02}':rng.randbytes(n) for i,n in enumerate(sizes)})
    return im,{e.size_bytes:e for e in parse_image(im).entries}

def success(g,e,token=1):
    g.open(e);g.complete()
    assert g.output()==[OK,token,e.size_bytes,0,0],(e.size_bytes,g.output())
    want=packed_words(e.data.ljust(e.sectors*512,b'\0'))
    assert g.bank[:len(want)]==want
    assert g.bank[len(want):]==[0xbeef]*(4096-len(want))
    for j in sorted(set([0,max(0,(e.size_bytes+1)//2-1),256,257,1023])):
        g.call(3,token=token,index=j)
        if j<(e.size_bytes+1)//2:
            assert g.output()==[OK,token,e.size_bytes,want[j],min(2,e.size_bytes-2*j)]
        else:assert g.output()==[BAD_REQUEST,0,0,0,0]

def main():
    rom,l=assembled();im,es=make_volume()
    cases=0;ret=0;writes=0;reads=0;sectors=0;hal=0
    def done(g):
        nonlocal cases,ret,writes,reads,sectors,hal
        cases+=1;ret+=g.retires;writes+=g.writes;reads+=g.reads;sectors+=len(g.requests);hal+=g.hal_words
    for size,e in es.items():
        g=Guest(rom,l,im)
        if size<=4096:
            success(g,e)
            assert g.requests==list(range(e.first_lba,e.first_lba+e.sectors)) and g.hal_words==e.sectors*256
            assert g.writes==e.sectors*256
            for owner,token in [(8,1),(7,0),(7,2)]:
                g.call(3,owner,token);assert g.output()==[BAD_HANDLE,0,0,0,0]
            g.call(3,token=1,index=65535);assert g.output()==[BAD_REQUEST,0,0,0,0]
            g.call(4,token=1);assert g.output()==[OK,0,0,0,0]
            g.call(3,token=1);assert g.output()==[BAD_HANDLE,0,0,0,0]
        else:
            g.open(e);assert g.output()==[LARGE,0,0,0,0] and not g.requests and not g.writes
        done(g)
    for size,sector,off in [(1,0,1),(3,0,3),(511,0,511),(512,0,0),(513,1,2),(4095,7,511),(4096,7,0)]:
        e=es[size];bad=bytearray(im);bad[(e.first_lba+sector)*512+off]^=1
        g=Guest(rom,l,bytes(bad));g.open(e);g.complete();assert g.output()==[CORRUPT,0,0,0,0]
        assert g.ram[STATE]==0;g.call(3,token=1);assert g.output()==[BAD_HANDLE,0,0,0,0];done(g)
    for addr,val in [(LB,0),(LB,32768),(NS,1),(NS,9),(SUM,1),(SIZE,65535),(OWNER,0)]:
        e=es[513];g=Guest(rom,l,im)
        if addr==OWNER:g.open(e,0)
        else:g.open(e,patch=lambda m:setattr_val(m,addr,val))
        g.complete()
        assert g.output()[0] in (CORRUPT,LARGE,BAD_REQUEST)
        if addr!=SUM:assert not g.requests
        done(g)
    for mode in ('lease','header','arm','writeback','late','device','timeout','late_commit','early','busy','exhausted','active'):
        g=Guest(rom,l,im);e=es[513]
        if mode=='busy':
            g.ram[27]=1;g.open(e);assert g.output()[0]==BUSY and not g.requests;done(g);continue
        if mode=='exhausted':
            g.ram[HW]=65535;g.open(e);assert g.output()[0]==EXHAUSTED;done(g);continue
        if mode=='writeback':g.fault_write=4
        if mode=='late':g.flip_read=5
        if mode in ('device','timeout'):g.mode=mode
        if mode=='late_commit':g.flip_commit=True
        g.open(e)
        if mode=='early':
            g.call(2);assert g.ram[STATE]==1 and not g.requests
        if mode=='active':
            g.call(1,owner=99);assert g.ram[STATE]==1 and not g.requests
        def act(m,i):
            if i==0:
                if mode=='lease':m.ram[LEASE+3]^=1
                if mode=='header':m.ram[49]^=1
                if mode=='arm':m.ram[ARM]=0
        g.complete(act)
        expected=OK if mode in ('early','active') else IO if mode in ('device','timeout') else CORRUPT
        assert g.output()[0]==expected,(mode,g.output())
        if expected!=OK:assert g.output()[1:]==[0]*4 and len(g.requests)==(2 if mode=='late_commit' else 1)
        done(g)
    # Verify late FETCH lease change, stale token after reopened shorter file.
    g=Guest(rom,l,im);g.open(es[513]);g.complete();g.flip_read=0
    g.call(3,token=1);assert g.output()==[CORRUPT,0,0,0,0]
    g.ram[LEASE:LEASE+5]=DEFAULT_LEASE;g.open(es[1]);g.complete()
    assert g.output()==[OK,2,1,0,0]
    g.call(3,token=1);assert g.output()==[BAD_HANDLE,0,0,0,0]
    g.call(3,token=2,index=1);assert g.output()==[BAD_REQUEST,0,0,0,0]
    g.call(3,token=2);assert g.output()==[OK,2,1,es[1].data[0],1];done(g)
    # In-flight output and raw HAL metadata never authorize stale data.
    g=Guest(rom,l,im);g.open(es[513]);g.drain();g.ram[28]^=1
    g.call(2);assert g.output()==[CORRUPT,0,0,0,0] and g.writes==0;done(g)
    g=Guest(rom,l,im);g.open(es[1]);g.complete();g.bank[0]^=0x100
    g.call(3,token=1);assert g.output()==[CORRUPT,0,0,0,0];done(g)
    g=Guest(rom,l,im);g.ram[HW]=65534;g.open(es[1]);g.complete()
    assert g.output()==[OK,65535,1,0,0]
    g.open(es[513],owner=8);assert g.output()==[BUSY,0,0,0,0]
    g.call(3,token=65535);assert g.output()==[OK,65535,1,es[1].data[0],1]
    g.call(4,token=65535);g.open(es[1]);assert g.output()==[EXHAUSTED,0,0,0,0]
    assert len(g.requests)==1;done(g)
    g=Guest(rom,l,im);g.open(es[513])
    g.ram[LB:SUM+1]=[0xffff]*5;g.complete()
    assert g.output()==[OK,1,513,0,0]
    assert g.requests==[es[513].first_lba,es[513].first_lba+1];done(g)
    for busy_addr,busy_value in [(31,1),(33,1)]:
        g=Guest(rom,l,im);g.ram[busy_addr]=busy_value;g.open(es[1])
        assert g.output()==[BUSY,0,0,0,0] and g.ram[busy_addr]==busy_value and not g.requests;done(g)
    g=Guest(rom,l,im);g.ram[LEASE:LEASE+4]=[0]*4;g.open(es[1])
    assert g.output()==[CORRUPT,0,0,0,0] and not g.requests;done(g)
    # Explicitly kill representative contract mutations. Native program
    # executes each edited ROM, not a pure Python reimplementation.
    original=source()
    def mutant(code,media=im):
        lines=code.splitlines();syms=first_pass(lines);words=[int(x,2) for x in second_pass(lines,syms)]
        return Guest(words,syms,media)
    rejected=0
    for kind in ('checksum','odd_padding','word_padding','readback','owner','index','commit','lba','status_last'):
        code=original;media=im;e=es[513]
        if kind=='checksum':
            code=replace_once(code,branch_equal(TOTAL,EXPECT,'DATA_CORRUPT'),'')
            bad=bytearray(im);bad[e.first_lba*512]^=1;media=bytes(bad)
        elif kind in ('odd_padding','word_padding'):
            e=es[1];off=1 if kind=='odd_padding' else 2
            bad=bytearray(im);bad[e.first_lba*512+off]^=1;media=bytes(bad)
            if kind=='odd_padding':code=replace_once(code,f'@255\nD=!A\n@{VALUE}\nD=D&M\n@DATA_RESTORE_ERROR\nD;JNE\n','')
            else:code=replace_once(code,label('DATA_PAD_WORD')+f'@{VALUE}\nD=M\n@DATA_RESTORE_ERROR\nD;JNE\n',label('DATA_PAD_WORD'))
        elif kind=='readback':
            code=replace_once(code,f'@{DST}\nA=M\nD=D-M\n@DATA_RESTORE_ERROR\nD;JNE\n',f'@{DST}\nA=M\nD=D-M\n')
        elif kind=='owner':
            a=code.index(label('DATA_FETCH'));b=code.index(label('DATA_CLOSE'));code=code[:a]+replace_once(code[a:b],branch_equal(OWNER,OWN,'DATA_BAD_HANDLE'),'')+code[b:]
        elif kind=='index':
            code=replace_once(code,f'@{INDEX}\nD=M\nD=D+M\n@{LENGTH}\nD=D-M\n@DATA_BAD_REQUEST\nD;JGE\n','')
        elif kind=='commit':
            code=replace_once(code,move([HANDLE,LENGTH],[OUT+1,OUT+2])+ready()+status(OK),move([HANDLE,LENGTH],[OUT+1,OUT+2])+status(OK))
        elif kind=='lba':code=replace_once(code,branch_equal(NEXT,28,'DATA_CORRUPT'),'')
        elif kind=='status_last':
            code=replace_once(code,move([HANDLE,LENGTH],[OUT+1,OUT+2])+ready()+status(OK),setv(OUT,OK)+move([HANDLE,LENGTH],[OUT+1,OUT+2])+ready()+jump('DATA_RETURN'))
        g=mutant(code,media)
        if kind=='readback':g.fault_write=4
        if kind=='commit':g.flip_commit=True
        def fix_sum(m):
            # Keep checksum consistent with corrupt padding. Only the exact
            # odd/whole padding check can reject the resulting sector.
            m.ram[SUM]=sum(packed_words(media[e.first_lba*512:(e.first_lba+e.sectors)*512]))&65535
        if kind in ('odd_padding','word_padding'):
            baseline=Guest(rom,l,media);baseline.open(e,patch=fix_sum);baseline.complete()
            assert baseline.output()==[CORRUPT,0,0,0,0];done(baseline)
        try:
            g.open(e,patch=fix_sum if kind in ('odd_padding','word_padding') else None)
            if kind=='lba':g.drain();g.ram[28]^=1;g.call(2)
            else:g.complete()
            if kind=='owner':
                g.call(3,owner=8,token=1);assert g.output()[0]==BAD_HANDLE
            elif kind=='index':
                g.call(3,token=1,index=1024);assert g.output()[0]==BAD_REQUEST
            elif kind=='status_last':
                assert g.commits[-1]==(OK,1,e.size_bytes,0,0)
            else:assert g.output()==[CORRUPT,0,0,0,0]
        except AssertionError:rejected+=1
        else:raise AssertionError('mutant survived: '+kind)
    assert rejected==9
    print(f'PASS {rejected} targeted mutation checks')
    print(f'PASS {cases} actual assembled native file/HAL scenarios, {sectors} sector requests, {hal} actual indexed HAL reads, {ret} retires, {writes} staged writes, {reads} protected bank reads, ROM {len(rom)} words')

def setattr_val(m,a,v):m.ram[a]=v
if __name__=='__main__':main()
