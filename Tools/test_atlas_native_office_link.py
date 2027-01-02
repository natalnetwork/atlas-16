"""End-to-end protected GUI ROM cold gate, instruction model + RTL AFSB + C.
The HPS scope callback observes the actual linked instruction model and
is a test fixture, not independently retired RTL or a board witness.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_link import build,addr,SCRATCH,PERSIST,BUSY,EV,PAGE
from atlas_native_office_identity import expected_image,ROOT
from atlas_app import AppMachine,TEXT,GUI
from test_atlas_atx3_file_stage import CPU
from test_atlas_native_document_lease import drive
from test_atlas_office_route import library,Job
from test_atlas_office_wire import Observed,Observe,Provider,frame,reply
from test_atlas_file_supervisor import Scenario,OK,FAULT
from test_atlas_file_transport import RTL,IDLE,FILL,QUEUED,READY,FENCED
from test_atlas_file_rpc import Ingress,CODE,OUT,rcp,build_image
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db

STOPS=('OFFICE_GATE_STOP','OFFW_STOP','FAIL','DOS_OWNER_STOP','DOS2R_LOADER_TRAP')
MODELS=('sheet','db','db2')
def stops(m):return tuple(k for k in STOPS if k in m.labels)

def cpu(image,rom,labels,owner=8):
    m=CPU(rom,labels);m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(image);m.ram[9664]=1;m.ram[3611]=owner-1
    m.ram[93]=10;m.ram[94:99]=struct.unpack('<5H',b'WRITER.ATX') # filename does not authorize Office
    m.ram[4096:6144]=struct.unpack('<2048H',image.ljust(4096,b'\0'))
    rawread=m.read;m.read=lambda a:0 if (a&32767)==25098 else rawread(a)
    ret,n=drive(m,'SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR')+stops(m),limit=3000000)
    assert ret=='SHELL_APP_STARTED' and m.ram[2804]==1 and m.ram[3610]==owner,(ret,n,m.ram[2804],m.ram[3610])
    m.ram[3527]=owner;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
    ret,q=drive(m,'SHELL_APP_RENDER_OK',('KEY_POLL',)+stops(m));assert ret=='KEY_POLL' and m.ram[155]==14
    return m,n+q

def gui_cpu(image,raw,labels,font,profile):
    from test_atlas_protected_direct_launch import Native
    from atlas_atx3_gui_font import encode_font
    from atlasfs import build_image,parse_image
    from test_atx3_banked import frame_ddr
    class Window(Native):
        @property
        def data_sel(self):return self.bank
    name=('SHEET.ATX','DB.ATX','DB2.ATX')[profile-1]
    disk=build_image({name:image,'ATLAS.FNT':encode_font(font)})
    m=Window(raw,labels,disk,font);command='RUNGUI '+name
    m.ram[155]=1;m.ram[157]=len(command);m.ram[158]=0;m.ram[160:160+len(command)]=list(map(ord,command));m.ram[43]=0;m.ram[44]=8;m.ram[189]=1
    z=m.advance('SHELL_DISPATCH',('KEY_POLL','CONSOLE_STEP','SHELL_START_OUTPUT','DOS_OWNER_STOP','SHELL_APP_ERROR','DOS2R_LOADER_TRAP'));assert z=='KEY_POLL'
    for _ in range(25000):
        if m.ram[155]==14 and m.ram[2785]==1 and m.mode:break
        m.poll()
    else:raise AssertionError('GUI launch timeout')
    entry=next(e for e in parse_image(disk).entries if e.name==name)
    assert all(j in m.requests for j in range(entry.first_lba,entry.first_lba+entry.sectors)) and m.ram[2805]==GUI and m.ram[3610]==8
    assert frame_ddr(m,m.ram[2806])==AppMachine(image,GUI).frame
    # This mirrors the existing explicit already-qualified publication
    # fixture; no actual HPS mount/grant is manufactured by the program.
    m.ram[3527]=8;m.ram[3529]=GUI;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
    return m,m.steps

def gui_edit(m,k):
    begin=m.steps;m.keyboard=k;m.poll();m.keyboard=0;m.poll()
    for _ in range(50):
        if m.ram[155]==14 and m.ram[2804]==1:return m.steps-begin
        m.poll()
    raise AssertionError(('GUI event timeout',k,m.ram[155],m.ram[2804]))

def edit(m,k):
    m.ram[24]+=1;m.ram[25]=k
    z,n=drive(m,'SHELL_APP_KEY',('SHELL_APP_KEY_DONE',)+stops(m),limit=3000000);assert z=='SHELL_APP_KEY_DONE' and m.ram[2804]==1,(z,n,k,m.ram[2804])
    z,q=drive(m,'SHELL_APP_RENDER_OK',('KEY_POLL',)+stops(m));assert z=='KEY_POLL'
    return n+q

def projected(m,image,app):
    n=64+struct.unpack_from('<H',image,16)[0]
    real=tuple(m.banks[208+m.ram[2806]][:n]);expect=tuple(app._locals)+tuple(app._memory)
    assert real[70:]==expect[70:] and len(expect)==n
    out=(0,)*70+expect[70:]
    return image+struct.pack('<'+'H'*n,*out),out

class LinkCase:
    def __init__(self,m,labels,profile,image,app,lib,dir,cmd,pin,case):
        self.m=m;self.labels=labels;self.profile=profile;self.lib=lib;self.case=case;self.pin=pin
        self.raw,state=projected(m,image,app);self.total=len(self.raw)
        self.kind=1 if profile==1 else 2;self.name=('SHEET.ASH','DB.ADB','DB2.ADB')[profile-1]
        self.payload=sheet.encode_sheet(sheet.snapshot(image,state)) if self.kind==1 else db.encode_db(db.snapshot(image,state))
        self.version=m.ram[3764]+1;self.session=self.version;self.freeze=self.version
        self.mode=m.ram[2805];self.bank=m.ram[2806];self.flags=self.mode+4*self.bank
        self.c=Scenario(lib,dir,RTL(cmd));self.g=Ingress(self.c.boot,1,m.ram[3610]);self.rr=rcp(self.c.old.receipt);self.c.g=self.g;self.c.a.allow(self.g,self.c.old.receipt)
        self.actual=self.c.a.rtl.op;self.read_orig=m.read;self.write_orig=m.write
        self.req=[];self.replies=[];self.reply_word=0;self.words=[];self.latch=None;self.scrub_reads=[];self.delivered=False;self.released=False;self.error=[];self.witness_calls=[]
        self.select=m.sel;self.bank_sel=m.data_sel;self.before=m.ram[:];self.banks={k:v[:] for k,v in m.banks.items()}
        @Observe
        def obs(_,out):
            try:
                x=self.observe();self.witness_calls.append(x.scope);out[0]=x;return 0
            except Exception as e:self.error.append(e);return -1
        self.cb=obs;self.provider=Provider(None,obs);self.route=lib.atlas_office_route_create(profile,pin,C.byref(self.provider));assert self.route
        assert lib.atlas_office_route_attach(self.route,self.c.s)==OK and self.c.finish()==OK
        ep=C.c_uint32();why=C.c_uint16();assert lib.atlas_sup_bind(self.c.s,C.byref(self.g),C.byref(self.rr),0,C.byref(ep),C.byref(why))==OK;self.ep=ep.value
        assert lib.atlas_office_job_select(self.route,1,C.byref(self.g),C.byref(self.rr),self.ep,self.version,self.session,self.freeze,self.name.encode(),0)==0
        m.read=self.read;m.write=self.write
    def in_pc(self,start,end):
        m=self.m;return m.sel==PAGE and self.labels[start][1]<=m.pc<self.labels[end][1]
    def exclusive(self):return (self.m.ram[3526],self.m.ram[3525])==(BUSY,EV)
    def get(self,a):return self.m.ram[addr(a)]
    def scrubbed(self):return self.scrub_reads==list(range(5500,6012)) and not any(self.m.ram[5500:6012])
    def observe(self):
        m=self.m;assert m.ram[3610]==m.ram[3611]==self.g.owner and m.ram[3764]==self.version and m.ram[3765]==0 and m.ram[3766]==self.g.owner
        assert m.ram[2805]==self.mode and m.ram[2806]==self.bank
        if self.delivered:
            assert m.pc==self.labels['OFFICE_GATE_DELIVERED'][1] and m.sel==self.select and not self.exclusive() and not any(m.ram[i] for i in SCRATCH) and self.scrubbed()
            scope=3;off=self.total;count=0;marker=frozen=exclusive=0;scrubbed=1
        elif self.released:
            assert self.exclusive() and self.scrubbed() and not (self.get(3738) or self.get(3732) or self.get(3780));scope=4;off=self.total;count=marker=frozen=0;exclusive=scrubbed=1
        else:
            assert self.exclusive() and self.in_pc('OFFW_TX_BEGIN','OFFW_TX_END')
            assert (self.get(3814),self.get(3815),self.get(3816),self.get(3817),self.get(3818),self.get(3812),self.get(3813))==(self.version,0,self.session,self.freeze,self.profile,self.flags,self.total)
            if self.get(3810)==1:
                assert self.get(3738)==self.get(3732)==self.get(3780)==1 and self.get(3765)==1
                scope=1;off=self.get(3811);count=2*self.get(3776);marker=frozen=exclusive=1;scrubbed=0
            else:
                assert self.get(3810)==2 and self.scrubbed() and not (self.get(3738) or self.get(3732) or self.get(3780))
                scope=2;off=self.total;count=marker=frozen=0;exclusive=scrubbed=1
        return Observed(self.g,self.rr,self.pin,self.ep,self.version,off,self.session,self.freeze,self.total,count,self.profile,scope,self.mode,self.bank,marker,frozen,exclusive,scrubbed)
    def read(self,a):
        a&=32767;m=self.m
        if m.sel==PAGE and m.pc==self.labels['OFFW_SCRUB_READ'][1]:
            self.scrub_reads.append(a);assert a==5500+len(self.scrub_reads)-1
        if 26320<=a<=26327:
            assert self.exclusive() and self.in_pc('OFFW_ECHO_BEGIN','OFFW_ECHO_END') and self.get(3738)==1
            return (1,self.g.owner,*struct.unpack('<4H',struct.pack('<Q',self.g.boot)),*struct.unpack('<2H',struct.pack('<I',self.ep)))[a-26320]
        if a==26305:
            r=self.actual(10)
            if r['state']==QUEUED:
                self.c.a.reads.clear();self.c.a.writes.clear();x=self.c.pump();assert x==OK,(x,self.error)
                assert bytes(self.c.a.reads)==self.req[-1]
                self.replies.append(bytes(self.c.a.writes));self.reply_word=0;r=self.actual(10)
            return (8 if r['armed'] else 0)+r['state']+(16 if self.latch is not None else 0)
        if a==26309:return self.actual(10)['cwords']
        if a==26308:assert self.latch is not None;v=self.latch;self.latch=None;return v
        return self.read_orig(a)
    def write(self,a,v):
        a&=32767;v&=65535;m=self.m
        if a==26304:
            assert self.exclusive() and (self.in_pc('OFFW_TX_BEGIN','OFFW_TX_END') or self.in_pc('OFFW_FAIL','OFFW_STOP'))
            if v==1:self.words=[]
            if v==2:
                assert len(self.words)==282
                q=struct.pack('<282H',*self.words);off=self.get(3811);op=self.get(3810)
                expected=frame(self.g,self.ep,self.version,self.flags,self.total,off,self.session,self.freeze,self.profile,self.raw[off:off+512] if op==1 else b'',op)
                assert q==expected,(len(self.req),q[:48].hex(),expected[:48].hex());self.req.append(q)
            if v==3:
                assert self.latch is None
                if self.get(3810)==2:self.released=True
            r=self.actual(1,v);assert not r['crej'] or v==4;return
        if a==26306:self.words.append(v);r=self.actual(2,v);assert not r['crej'];return
        if a==26307:
            assert v==0 and self.latch is None;r=self.actual(3);assert r['cvalid'] and not r['crej'];self.latch=r['cdata']
            if self.case=='crc' and len(self.req)==2 and self.reply_word==0:self.latch^=1
            self.reply_word+=1
            return
        # Cold routine may only touch named scratch, gate token, version
        # highwater, file slots, stage, and the existing linker D scratch.
        if self.exclusive() and a<16384:
            assert a in SCRATCH or a in PERSIST or a in (3523,3524,3525,3526,9998) or 4096<=a<4378 or 4380<=a<4442 or 4500<=a<4520 or 5500<=a<6012,(m.pc,a,v)
        return self.write_orig(a,v)
    def run(self):
        m=self.m;l=self.lib;c=self.c
        z,steps=drive(m,'OFFICE_GATE_ENTRY',('OFFW_SUCCESS',)+STOPS,limit=5000000)
        if self.case=='crc':
            assert z=='OFFW_STOP' and len(self.req)==2 and self.actual(10)['state']==FENCED and c.store.read()==c.old and self.exclusive()
            assert c.pump()==FAULT and not self.error;return steps,0
        assert z=='OFFW_SUCCESS' and len(self.req)==len(self.replies)==10 and self.released and self.scrubbed() and self.exclusive(),(z,steps,len(self.req))
        assert self.actual(10)['state']==IDLE and l.atlas_office_job_run(self.route,1,c.t+1)==CODE['INCOMPLETE'] and c.store.read()==c.old
        z,n=drive(m,None,('OFFICE_GATE_DELIVERED',)+STOPS);assert z=='OFFICE_GATE_DELIVERED' and m.d==1 and m.sel==self.select and m.data_sel==self.bank_sel
        self.delivered=True;assert l.atlas_office_job_run(self.route,1,c.t+2)==0 and not self.error and not c.a.errors
        j=Job();assert l.atlas_office_job_result(self.route,1,C.byref(j))==0 and j.result.outcome==OUT['COMMITTED']
        assert c.store.read().image==build_image({'OLD.TXT':b'a',self.name:self.payload}) and c.store.read_retained(c.old.receipt)==c.old
        assert l.atlas_office_job_run(self.route,1,c.t+3)==CODE['TERMINAL'] and l.atlas_office_job_ack(self.route,1)==OK and c.j.snapshot()['phase']==0
        dig=hashlib.sha256(self.payload).digest()
        for i,out in enumerate(self.replies):
            final=i>=8;off=min(512*(i+1),self.total)
            reply(out,self.g,self.rr,self.ep,self.version,self.flags,self.total,off,self.session,self.freeze,self.profile,3 if i==9 else 2 if i==8 else 1,self.kind if final else 0,len(self.payload) if final else 0,dig if final else bytes(32),2 if i==9 else 1)
        assert m.banks==self.banks and all(m.ram[i]==0 for i in SCRATCH) and m.ram[3764]==self.version
        allowed=set(SCRATCH)|set(PERSIST)|{3523,3524,3525,3526,9998}|set(range(4096,4378))|set(range(4380,4442))|set(range(4500,4520))|set(range(5500,6012))
        assert all(m.ram[i]==v for i,v in enumerate(self.before) if i not in allowed)
        return steps+n,len(self.witness_calls)
    def close(self):
        self.m.read=self.read_orig;self.m.write=self.write_orig;self.c.close();self.lib.atlas_office_route_destroy(self.route)

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--profile',choices=MODELS,default='db');p.add_argument('--case',choices=('normal','repeat','crc','guards'),default='normal');p.add_argument('--gui',action='store_true');p.add_argument('--with-open',action='store_true');p.add_argument('--mutation',choices=('drop-owner','drop-busy'));a=p.parse_args()
    if a.mutation:
        import atlas_native_office_link as link
        from atlas_dos_metadata import branch_equal
        if a.mutation=='drop-owner':
            original=link.context
            def changed(tag):
                x=original(tag);needle=branch_equal(3610,3527,link.TRAP);assert x.count(needle)==1;return x.replace(needle,'')
            link.context=changed
        else:
            original=link.common
            def changed():
                x=original();needle='@3526\nD=M\n@3525\nD=D|M\n';assert x.count(needle)==1;return x.replace(needle,'@3525\nD=M\n')
            link.common=changed
    selected_build=build
    if a.with_open:
        if a.mutation:raise ValueError('with-open uses exact pinned predecessor')
        from atlas_native_office_open_link import build as selected_build
    base,new=selected_build(a.font);rom=struct.unpack('<90112H',new[0]);old=struct.unpack('<90112H',base[0]);labels=new[2];bl=base[2];pin=(C.c_uint8*32).from_buffer_copy(hashlib.sha256(new[0]).digest());profile=MODELS.index(a.profile)+1;image=expected_image(a.profile)
    if a.case=='guards':
        from atlas_native_writer_identity import expected_image as writer_image
        for field,value in ((3527,9),(3611,9),(3529,2),(155,13),(20,1),(3254,0),(3639,1),(9926,1),(3526,2),(3832,1),(14104,1),(2806,2),(3764,32767),(3765,1),(3766,9),(3776,1)):
            m,_=cpu(image,rom,labels);m.ram[field]=value
            if field==3764:m.ram[3766]=m.ram[3610]
            m.ram[5500:6012]=[0xface]*512;before=m.ram[:];bank=m.banks.copy()
            z,n=drive(m,'OFFICE_GATE_ENTRY',('OFFICE_GATE_DELIVERED','OFFW_ENTRY')+STOPS);assert z=='OFFICE_GATE_STOP' and m.ram[5500:6012]==before[5500:6012] and m.banks==bank,(field,z)
        m,_=cpu(writer_image(),rom,labels);m.ram[5500:6012]=[0xface]*512;before=m.ram[:];z,n=drive(m,'OFFICE_GATE_ENTRY',('OFFICE_GATE_DELIVERED',)+STOPS);assert z=='OFFICE_GATE_DELIVERED' and m.d==0 and m.ram[5500:6012]==before[5500:6012] and m.ram[3764]==0
        print('PASS 16 context/exhaustion refusals and ordinary Writer shape denial preserve stage');return
    if a.gui:
        from atlas_graphics_font import import_font
        f=import_font(a.font,size=14,codepoints=range(32,127));m,n=gui_cpu(image,new[0],labels,f,profile);prior,q=gui_cpu(image,base[0],bl,f,profile)
    else:m,n=cpu(image,rom,labels);prior,q=cpu(image,old,bl)
    assert n==q and m.banks==prior.banks
    app=AppMachine(image,GUI if a.gui else TEXT);edits='E7\n' if profile==1 else 'E4\nTR1\nE7\n'
    def key(k):
        app.key(k);op=gui_edit if a.gui else edit;x=op(m,k);y=op(prior,k);assert x==y and m.banks==prior.banks
        if a.gui:
            from test_atx3_banked import frame_ddr
            assert frame_ddr(m,m.ram[2806])==app.frame and m.writes==prior.writes
        return x
    ordinary=sum(key(ord(k)) for k in edits)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=library(d);iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';exe=d/'rtl'
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(h/'atlas_file_transport.sv'),str(h/'tb_atlas_file_transport_cosim.sv')],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
        for j in range(2 if a.case=='repeat' else 1):
            surface=m.writes.copy() if a.gui else None
            c=LinkCase(m,labels,profile,image,app,lib,d/f'job{j}',cmd,pin,a.case)
            try:steps,calls=c.run();print('PASS linked office',a.profile,a.case,j+1,'version',c.version,'native retires',steps,'witness calls',calls,'ordinary retires',ordinary,'ROM',bytes(pin).hex(),flush=True)
            finally:c.close()
            if a.gui:assert m.writes==surface and m.mode
            if a.case!='crc':ordinary+=sum(key(ord(k)) for k in ('E8\n' if profile==1 else 'E9\n'))
        if a.case=='repeat' and not a.gui:
            z,_=drive(m,'SHELL_APP_RESTORE',('DOS_OWNER_AFTER_RESTORE',)+STOPS);assert z=='DOS_OWNER_AFTER_RESTORE' and m.ram[3610]==0 and not any(m.ram[i] for i in PERSIST)
            m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(image);m.ram[9664]=1;m.ram[93]=10;m.ram[94:99]=struct.unpack('<5H',b'WRITER.ATX');m.ram[4096:6144]=struct.unpack('<2048H',image.ljust(4096,b'\0'))
            z,_=drive(m,'SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR')+STOPS,limit=3000000);assert z=='SHELL_APP_STARTED' and m.ram[3610]==9
            m.ram[3527]=9;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
            z,_=drive(m,'SHELL_APP_RENDER_OK',('KEY_POLL',)+STOPS);assert z=='KEY_POLL'
            c=LinkCase(m,labels,profile,image,AppMachine(image,TEXT),lib,d/'new-owner',cmd,pin,'normal')
            try:steps,calls=c.run();assert c.version==1 and c.g.owner==9;print('PASS actual revoke/new owner',c.g.owner,'version',c.version,'retires',steps,'witness',calls,flush=True)
            finally:c.close()
    print('ROM budget',new[3]['common_linked_words'],new[3]['page4_words'])
if __name__=='__main__':main()
