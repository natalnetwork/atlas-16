"""Actual native dual-snapshot transport, independent AES2b object oracle."""
import argparse,json
from atlas_atx3_banked import first_pass,second_pass
from hack_ref import Hack
from test_atx3_gui_font import run
from test_atlas_aes_window_drag import Oracle,fixtures,request
from atlas_aes_window_drag import source as core

BANK=0x6430;WP=0x4000;B=(220,221);START=28672;N=67
def checksum(words):return sum(words)&65535
def data(model):
    a=model.table()+[model.last,model.active];return a+[checksum(a)]
def assembled(src=None,red=False):
    if src is None:
        if red:src=core()+'\n(AES_WINDOW_BANK_INIT)\n@RETURN\n0;JMP\n(AES_WINDOW_BANK_CALL)\n@RETURN\n0;JMP\n'
        else:
            from atlas_aes_window_transport import source
            src=source()
    text=['(RETURN)','@RETURN','0;JMP']+src.splitlines();l=first_pass(text);sym=l.copy();r=[int(w,2) for w in second_pass(text,sym)];assert sym==l
    return r,l

class Fixture(Hack):
    def __init__(self):
        super().__init__();self.ram[:]=[0xdead]*len(self.ram);self.ram[148:150]=[0,0];self.ram[64:80]=[0]*16
        self.bank=WP|17;self.original=self.bank;self.banks={b:[0xdead]*N for b in B};self.reads=[];self.writes=[];self.selects=[]
        self.fail_select=None;self.fail_restore=False;self.corrupt_write=None;self.corrupt_read=None
    def read(self,a):
        a&=32767
        if a==BANK:return self.bank
        if START<=a<START+N:
            b=self.bank&0x3fff;assert b in B and self.bank&WP,(self.pc,a,self.bank,'protected read')
            i=a-START;self.reads.append((b,i));return self.banks[b][i]^(1 if self.corrupt_read==(b,i) else 0)
        assert 32<=a<=99 or 110<=a<=119 or 148<=a<=161 or 512<=a<=575,(self.pc,a,'read')
        return super().read(a)
    def write(self,a,v):
        a&=32767;v&=65535
        if a==BANK:
            self.selects.append(v)
            if self.fail_select==v:self.fail_select=None;return
            if self.fail_restore and v==self.original:return
            self.bank=v;return
        if START<=a<START+N:
            b=self.bank&0x3fff;assert b in B and not self.bank&WP,(self.pc,a,self.bank,'write')
            i=a-START;self.writes.append((b,i));self.banks[b][i]=v^(1 if self.corrupt_write==(b,i) else 0);return
        assert 41<=a<=61 or 64<=a<=99 or 111<=a<=119 or 148<=a<=161 or 512<=a<=575,(self.pc,a,'write')
        if a==41 and v in range(1,9):assert self.bank==self.original,'result before selector restore'
        super().write(a,v)
    def setup(self,last,active,rows,cap):
        m=Oracle(last,active,rows,cap);self.banks[B[0]]=data(m);self.ram[148:150]=[1,0];self.ram[64:80]=cap
    def call(self,rom,l,req):
        self.ram[32:41]=req[:9];self.ram[62:64]=req[9:11];self.ram[110]=req[11]
        self.ram[512:576]=[0xbeef]*64;self.ram[60:62]=[0xcafe]*2
        self.reads=[];self.writes=[];self.selects=[];cycles=run(self,rom,l,'AES_WINDOW_BANK_CALL',20000)
        return self.ram[41:60],cycles
def main(out=None,red=False,src=None):
    rom,l=assembled(src,red);m=Fixture();m.ram[64:80]=[0xdead]*16;c=run(m,rom,l,'AES_WINDOW_BANK_INIT',20000)
    assert m.ram[41]==1 and m.ram[148:150]==[1,0] and m.banks[220]==[0]*N and m.bank==m.original and m.ram[64:80]==[0]*16,'native cold init'
    assert m.writes==[(220,i) for i in range(N)] and m.reads==[(220,i) for i in range(N)]
    calls=cycles=writes=reads=commits=0;by_op={}
    for last,active,rows,cap,seq in fixtures():
        d=Fixture();d.setup(last,active,rows,cap);o=Oracle(last,active,rows,cap)
        for q in seq:
            before=data(o);want=o.call(q);after=data(o);changed=before!=after
            prev=d.ram[149];other=d.banks[B[1-prev]][:];got,n=d.call(rom,l,q)
            assert got==want,(q,got,want)
            assert d.ram[64:80]==o.capture and d.ram[148]==1 and d.bank==d.original
            assert d.ram[149]==(1-prev if changed else prev),(q,d.ram[149],prev,changed)
            assert d.banks[B[d.ram[149]]]==after,(q,'table snapshot mismatch')
            if changed:
                assert d.writes==[(B[1-prev],i) for i in range(N)],(q,d.writes)
                assert d.reads==[(B[prev],i) for i in range(N)]+[(B[1-prev],i) for i in range(N)]
            else:
                assert not d.writes and d.banks[B[1-prev]]==other and d.reads==[(B[prev],i) for i in range(N)]
            b=by_op.setdefault(q[0],dict(calls=0,total=0,max=0));b['calls']+=1;b['total']+=n;b['max']=max(b['max'],n)
            calls+=1;cycles+=n;writes+=len(d.writes);reads+=len(d.reads);commits+=changed
    # Failures before publish preserve prior authoritative bank and clear
    # result, never authorize use of partial inactive snapshot.
    cases=[]
    q=request(1,flags=15,rect=(20,40,400,300),mins=(120,80))
    for label,config in [
        ('source select',dict(fail_select=WP|220)),('source checksum read',dict(corrupt_read=(220,0))),
        ('inactive write select',dict(fail_select=221)),('inactive proof select',dict(fail_select=WP|221)),
        ('inactive first write',dict(corrupt_write=(221,0))),('inactive checksum write',dict(corrupt_write=(221,66))),
        ('inactive readback',dict(corrupt_read=(221,5)))]:
        d=Fixture();d.setup(0,0,[[0]*16 for _ in range(4)],[0]*16)
        for k,v in config.items():setattr(d,k,v)
        got,n=d.call(rom,l,q);assert got==[8]+[0]*18 and d.ram[148:150]==[2,0] and d.banks[220]==[0]*N and d.bank==d.original,(label,got,d.ram[148:150])
        old=d.banks[221][:];got,n2=d.call(rom,l,q);assert got==[8]+[0]*18 and not d.writes and d.banks[221]==old
        cases.append(dict(name=label,cycles=n,refused=n2))
    # Uncertain selector restoration must trap, not return to caller.
    d=Fixture();d.setup(0,0,[[0]*16 for _ in range(4)],[0]*16);d.fail_restore=True
    d.ram[32:41]=q[:9];d.ram[62:64]=q[9:11];d.ram[110]=q[11];d.pc=l['AES_WINDOW_BANK_CALL']
    for i in range(20000):
        d.step(rom[d.pc])
        if d.pc==l['AWT_HALT']:break
    else:raise AssertionError('missing native restoration trap')
    assert d.ram[41]==9 and d.ram[148:150]==[2,0] and d.banks[220]==[0]*N and not d.writes
    cases.append(dict(name='unrestorable selector native failstop',cycles=i+1))
    # Caller cannot enter from either private bank; no selector mutation.
    for alias in (220,221,WP|220,WP|221):
        d=Fixture();d.setup(0,0,[[0]*16 for _ in range(4)],[0]*16);d.bank=d.original=alias
        got,n=d.call(rom,l,q);assert got==[8]+[0]*18 and d.bank==alias and not d.reads and not d.writes and not d.selects
        cases.append(dict(name='reserved prior selector '+str(alias),cycles=n))
    d=Fixture();d.corrupt_write=(220,0);n=run(d,rom,l,'AES_WINDOW_BANK_INIT',20000)
    assert d.ram[41:60]==[8]+[0]*18 and d.ram[148]==2 and d.bank==d.original
    cases.append(dict(name='cold init readback failure',cycles=n))
    selectors=[]
    for prior in (0,17,16383,32767):
        d=Fixture();d.setup(0,0,[[0]*16 for _ in range(4)],[0]*16);d.bank=d.original=prior
        got,n=d.call(rom,l,q);o=Oracle();expected=o.call(q)
        assert got==expected and d.bank==prior and d.ram[149]==1 and d.banks[221]==data(o)
        selectors.append(dict(selector=prior,cycles=n))
    print('PASS native bank transport',calls,'calls',commits,'commits',cycles,'cycles',reads,'reads',writes,'writes',len(cases),'faults')
    result=dict(calls=calls,commits=commits,guest_retirements=cycles,reads=reads,writes=writes,init_cycles=c,rom_words=len(rom)-2,by_op=by_op,faults=cases,additional_selectors=selectors)
    if out:out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--red',action='store_true');p.add_argument('--out',type=__import__('pathlib').Path);a=p.parse_args();main(a.out,a.red)
