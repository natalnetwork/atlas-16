"""Full protected GUI ROM cold OPEN: instruction model + real AFSB + C route.
Native scope callback is a model fixture; no active hardware/board authority.
"""
import argparse, ctypes as C, errno, hashlib, os, struct, subprocess, tempfile, zlib
from pathlib import Path
from atlas_native_office_open_link import build,addr,SCRATCH,PERSIST,BUSY,EV,PAGE
from test_atlas_native_office_link import cpu,gui_cpu,gui_edit,edit,drive,STOPS
from test_atlas_office_open_route import bind,Job,Guard,HOOK
from test_atlas_office_route import library
from test_atlas_office_open_wire import Observed,Observe,Provider,request
from test_atlas_office_projection_store import samples
from test_atlas_file_supervisor import Scenario,OK
from test_atlas_file_transport import RTL,IDLE,QUEUED
from test_atlas_file_rpc import ROOT,Ingress,CODE,OUT,rcp
from atlas_app import AppMachine,TEXT,GUI,MODE
from test_atx3_banked import frame_ddr
class Case:
    def __init__(self,m,labels,profile,image,payload,state,lib,root,cmd,pin):
        self.m=m;self.labels=labels;self.profile=profile;self.lib=lib;self.pin=pin;self.state=state;self.total=len(state);self.crc=zlib.crc32(state)
        self.name=('SHEET.ASH','DB.ADB','DB2.ADB')[profile-1];self.version=m.ram[3764]+1
        self.mode=m.ram[2805];self.bank=m.ram[2806];self.flags=self.mode+4*self.bank
        self.c=Scenario(lib,root,RTL(cmd),files={self.name:payload,'OLD.TXT':b'a'})
        self.g=Ingress(self.c.boot,1,m.ram[3610]);self.rr=rcp(self.c.old.receipt);self.c.g=self.g;self.c.a.allow(self.g,self.c.old.receipt)
        path=root/'store';self.fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);ident=os.fstat(self.fd)
        @Guard
        def guard(_,fd):
            try:
                x=os.fstat(fd);y=os.stat(path,follow_symlinks=False)
                return 0 if (x.st_dev,x.st_ino)==(y.st_dev,y.st_ino)==(ident.st_dev,ident.st_ino) else errno.EACCES
            except OSError:return errno.EACCES
        self.guard=guard;self.store=C.c_void_p();assert lib.atlas_store_open_guarded(self.fd,3,None,0,None,0,HOOK(),None,guard,None,C.byref(self.store))==0
        self.actual=self.c.a.rtl.op;self.read_orig=m.read;self.write_orig=m.write
        self.req=[];self.replies=[];self.words=[];self.latch=None;self.scrub_reads=[];self.delivered=False;self.acked=False;self.errors=[];self.calls=[]
        self.sel=m.sel;self.bank_sel=m.data_sel;self.before=m.ram[:];self.banks={k:v[:] for k,v in m.banks.items()}
        @Observe
        def observe(_,out):
            try:
                x=self.observe();self.calls.append(x.scope);out[0]=x;return 0
            except Exception as e:self.errors.append(e);return -1
        self.cb=observe;self.provider=Provider(None,observe)
        self.route=lib.atlas_office_open_route_create(profile,pin,image,len(image),self.store,C.byref(self.provider));assert self.route
        assert lib.atlas_office_open_route_attach(self.route,self.c.s)==OK and self.c.finish()==OK
        ep=C.c_uint32();why=C.c_uint16();assert lib.atlas_sup_bind(self.c.s,C.byref(self.g),C.byref(self.rr),0,C.byref(ep),C.byref(why))==OK;self.ep=ep.value
        assert lib.atlas_office_open_job_select(self.route,1,C.byref(self.g),C.byref(self.rr),self.ep,self.version,self.version,self.version,self.name.encode())==0
        m.read=self.read;m.write=self.write
    def get(self,a):return self.m.ram[addr(a)]
    def exclusive(self):return (self.m.ram[3526],self.m.ram[3525])==(BUSY,EV)
    def in_pc(self,start,end):return self.m.sel==PAGE and self.labels[start][1]<=self.m.pc<self.labels[end][1]
    def observe(self):
        m=self.m;assert m.ram[3610]==m.ram[3611]==self.g.owner and m.ram[3764]==self.version and m.ram[3765]==0 and m.ram[3766]==self.g.owner
        assert m.ram[2805]==self.mode
        if self.delivered:
            assert m.pc==self.labels['OPEN_LINK_DELIVERED'][1] and m.sel==self.sel and not self.exclusive() and not any(m.ram[i] for i in SCRATCH)
            assert m.ram[2806]==1-self.bank and self.scrub_reads==list(range(5500,5649)) and not any(m.ram[5500:5649])
            scope=3;off=self.total;count=0;exclusive=receiving=0;scrubbed=verified=1;crc=self.crc
        elif self.acked:
            assert self.exclusive();scope=4;off=self.total;count=0;exclusive=1;receiving=int(self.get(3786)==3);scrubbed=0;verified=1;crc=self.crc
        else:
            assert self.exclusive() and self.in_pc('OPN_TX_BEGIN','OPN_TX_END') and m.ram[2806]==self.bank
            assert (self.get(3814),self.get(3815),self.get(3816),self.get(3817),self.get(3818),self.get(3812),self.get(3813))==(self.version,0,self.version,self.version,self.profile,self.flags,self.total)
            assert self.get(3786)==3
            exclusive=receiving=1;scrubbed=0;off=self.get(3811);count=self.get(3834)
            if self.get(3810)==1:scope=1;verified=crc=0
            else:
                assert self.get(3810)==2 and self.get(3808)==2 and self.get(3826)+(self.get(3827)<<16)==self.crc
                assert struct.pack('<'+'H'*(self.total//2),*m.ram[5500:5500+self.total//2])==self.state
                scope=2;verified=1;crc=self.crc
        return Observed(self.g,self.rr,self.pin,self.ep,self.version,off,crc,self.version,self.version,self.total,count,self.profile,scope,self.mode,self.bank,m.ram[2806],exclusive,receiving,scrubbed,verified)
    def read(self,a):
        a&=32767;m=self.m
        if m.sel==PAGE and m.pc==self.labels['OPN_SCRUB_WORD'][1]:
            self.scrub_reads.append(a);assert a==5500+len(self.scrub_reads)-1
        if 26320<=a<=26327:
            assert self.exclusive() and self.in_pc('OPN_ECHO_BEGIN','OPN_ECHO_END') and self.get(3786)==3
            return (1,self.g.owner,*struct.unpack('<4H',struct.pack('<Q',self.g.boot)),*struct.unpack('<2H',struct.pack('<I',self.ep)))[a-26320]
        if a==26305:
            r=self.actual(10)
            if r['state']==QUEUED:
                self.c.a.reads.clear();self.c.a.writes.clear();x=self.c.pump();assert x==OK,(x,self.errors)
                assert bytes(self.c.a.reads)==self.req[-1];self.replies.append(bytes(self.c.a.writes));r=self.actual(10)
            return (8 if r['armed'] else 0)+r['state']+(16 if self.latch is not None else 0)
        if a==26309:return self.actual(10)['cwords']
        if a==26308:assert self.latch is not None;v=self.latch;self.latch=None;return v
        return self.read_orig(a)
    def write(self,a,v):
        a&=32767;v&=65535;m=self.m
        if a==26304:
            assert self.exclusive() and (self.in_pc('OPN_TX_BEGIN','OPN_TX_END') or self.in_pc('OPN_FAIL','OPN_STOP'))
            if v==1:self.words=[]
            if v==2:
                assert len(self.words)==282
                q=struct.pack('<282H',*self.words);off=self.get(3811);op=self.get(3810)
                want=request(self.g,self.ep,self.profile,self.version,self.version,self.version,self.total,off,self.flags,op,self.crc if op==2 else 0)
                assert q==want,(len(self.req),q[:48].hex(),want[:48].hex());self.req.append(q)
            if v==3 and self.get(3810)==2:self.acked=True
            r=self.actual(1,v);assert not r['crej'] or v==4;return
        if a==26306:self.words.append(v);r=self.actual(2,v);assert not r['crej'];return
        if a==26307:assert v==0 and self.latch is None;r=self.actual(3);assert r['cvalid'] and not r['crej'];self.latch=r['cdata'];return
        if self.exclusive() and a<16384:
            import_work=self.get(3808)==3 and (256<=a<256+self.total//2 or 2800<=a<2917)
            assert a in SCRATCH or a in PERSIST or a in (3523,3524,3525,3526,9998) or 4096<=a<4378 or 4380<=a<4442 or 4500<=a<4520 or 5500<=a<5649 or import_work,(m.pc,a,v)
        return self.write_orig(a,v)
    def run(self,image):
        m=self.m;l=self.lib;c=self.c
        z,steps=drive(m,'OPEN_LINK_ENTRY',('OPN_SUCCESS','OPN_STOP','OPEN_LINK_TRAP','OPEN_LINK_DELIVERED')+STOPS,limit=6000000)
        assert z=='OPN_SUCCESS' and len(self.req)==len(self.replies)==6 and self.acked and self.exclusive(),(z,steps,len(self.req),self.errors,m.ram[2804])
        assert self.actual(10)['state']==IDLE and l.atlas_office_open_job_run(self.route,1)==CODE['INCOMPLETE'] and c.store.read()==c.old
        z,n=drive(m,None,('OPEN_LINK_DELIVERED','OPEN_LINK_TRAP')+STOPS);assert z=='OPEN_LINK_DELIVERED' and m.d==1 and m.sel==self.sel and m.data_sel==self.bank_sel,(z,m.d)
        self.delivered=True;assert l.atlas_office_open_job_run(self.route,1)==0 and not self.errors and not c.a.errors
        j=Job();assert l.atlas_office_open_job_result(self.route,1,C.byref(j))==0 and j.result.outcome==OUT['NONE'] and j.delivery.current_bank==1-self.bank
        assert c.store.read()==c.old and l.atlas_office_open_job_ack(self.route,1)==OK and c.j.snapshot()['phase']==0
        assert m.banks[208+self.bank]==self.banks[208+self.bank] and m.banks[210+self.bank]==self.banks[210+self.bank]
        ap=AppMachine(image,self.mode);words=struct.unpack('<'+'H'*(self.total//2),self.state)
        ap._locals=words[:64];ap._memory=words[64:];ap._dispatch(self.mode,MODE,0)
        assert tuple(m.banks[208+m.ram[2806]][:len(words)])==tuple(ap._locals)+tuple(ap.memory)
        assert frame_ddr(m,m.ram[2806])==ap.frame
        return steps+n,len(self.calls)
    def close(self):
        self.m.read=self.read_orig;self.m.write=self.write_orig;self.c.close();self.lib.atlas_office_open_route_destroy(self.route);self.lib.atlas_store_close(self.store);os.close(self.fd)
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path)
    p.add_argument('--font',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--profile',type=int,choices=(1,2,3),default=1);p.add_argument('--gui',action='store_true');p.add_argument('--guards',action='store_true');p.add_argument('--repeat',action='store_true');a=p.parse_args()
    _,image,state,payload,kind=list(samples((a.sheet,a.db,a.db2)))[a.profile-1]
    old,new=build(a.font);raw=new[0];labels=new[2];pin=(C.c_uint8*32).from_buffer_copy(hashlib.sha256(raw).digest())
    if a.guards:
        rom=struct.unpack('<90112H',raw)
        for field,value in ((3527,9),(3611,9),(3529,2),(155,13),(20,1),(3254,0),(3639,1),(9926,1),(3526,2),(3832,1),(14104,1),(2806,2),(3764,32767),(3765,1),(3766,9),(addr(3786),1)):
            m,_=cpu(image,rom,labels);m.ram[field]=value
            if field==3764:m.ram[3766]=m.ram[3610]
            m.ram[5500:5649]=[0xface]*149;old_state=m.ram[5500:5649];banks={k:v[:] for k,v in m.banks.items()}
            z,n=drive(m,'OPEN_LINK_ENTRY',('OPEN_LINK_TRAP','OPN_ENTRY','OPEN_LINK_DELIVERED')+STOPS)
            assert z=='OPEN_LINK_TRAP' and m.ram[5500:5649]==old_state and m.banks==banks,(field,z)
        for entry in ('OPEN_IMPORT_COMMON_RETURN','OPN_NATIVE_IMPORT'):
            m,_=cpu(image,rom,labels);m.ram[5500:5649]=[0xface]*149;banks={k:v[:] for k,v in m.banks.items()}
            if entry=='OPN_NATIVE_IMPORT':m.sel=PAGE
            z,n=drive(m,entry,('OPEN_LINK_TRAP','OPN_ENTRY','OPEN_LINK_DELIVERED')+STOPS)
            assert z=='OPEN_LINK_TRAP' and m.ram[5500:5649]==[0xface]*149 and m.banks==banks,(entry,z)
        print('PASS 18 context/exhaustion/direct-return refusals preserve stage and published banks');return
    if a.gui:
        from atlas_graphics_font import import_font
        font=import_font(a.font,size=14,codepoints=range(32,127));m,n=gui_cpu(image,raw,labels,font,a.profile);prior,q=gui_cpu(image,old[0],old[2],font,a.profile)
    else:
        m,n=cpu(image,struct.unpack('<90112H',raw),labels);prior,q=cpu(image,struct.unpack('<90112H',old[0]),old[2])
    assert n==q and m.banks==prior.banks
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=bind(library(d,('atlas_office_open_wire.c','atlas_office_open_route.c')))
        iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';exe=d/'rtl'
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(h/'atlas_file_transport.sv'),str(h/'tb_atlas_file_transport_cosim.sv')],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
        if a.repeat and not a.gui:raise ValueError('repeat requires real GUI scheduler fixture')
        for i in range(2 if a.repeat else 1):
            c=Case(m,labels,a.profile,image,payload,state,lib,d/f'job{i}',cmd,pin)
            surface=m.writes.copy() if a.gui else None
            try:
                steps,calls=c.run(image);assert c.version==i+1
                print('PASS linked native OPEN',a.profile,'GUI' if a.gui else 'TEXT','version',c.version,steps,'retires',calls,'observations; six real AFSB frames; ROM',bytes(pin).hex(),new[3],flush=True)
            finally:c.close()
            assert m.ram[155]==13 # normal redraw queued, exclusive gate released
            if a.gui:
                for _ in range(100):
                    m.poll()
                    if m.ram[155]==14:break
                assert m.ram[155]==14 and m.mode and (i or m.writes!=surface) and 0 not in m.mode_requests
                print('PASS normal GUI raster redraw after OPEN; no TEXT fallback',flush=True)
if __name__=='__main__':main()
