"""Actual linked ROM, retired inverse OPEN witness and real AFSB -> C route.
Cold PC, initial admitted application state, bank backend and grant are
fixtures. No board boot, physical authority or asynchronous witness yet.
"""
import argparse,ctypes as C,errno,hashlib,os,struct,subprocess,tempfile,zlib
from pathlib import Path
from atlas_native_office_open_link import build,addr,SCRATCH,PAGE
from test_atlas_native_office_link import cpu,gui_cpu
from test_atlas_native_office_link_rtl import LinkedLive,READ,WRITE,CODE_PROOF,Io,LIFE,LifeIo,Lifetime
from test_atlas_file_supervisor import Transport
from test_atlas_file_rpc import Rcp
from test_atlas_office_open_route import bind,Job,Guard,HOOK
from test_atlas_office_route import library
from test_atlas_office_open_wire import Observed,Observe,Provider,request
from test_atlas_office_projection_store import samples
from test_atlas_file_supervisor import Scenario,OK,FAULT
from test_atlas_file_rpc import ROOT,Ingress,CODE,OUT,rcp
from atlas_app import AppMachine,TEXT,GUI,MODE
from test_atx3_banked import BankNative
from atlas_atx3_banked import assembled,STATE_BANKS,FRAME_BANKS

def main():
    p=argparse.ArgumentParser()
    for x in ('sheet','db','db2'):p.add_argument(x,type=Path)
    p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path)
    p.add_argument('--profile',type=int,choices=(1,2,3),default=1);p.add_argument('--gui',action='store_true');p.add_argument('--timer-irqs',action='store_true')
    p.add_argument('--hot-fixture',action='store_true');p.add_argument('--cdc',action='store_true');p.add_argument('--repeat',action='store_true');p.add_argument('--case',choices=('normal','bad-crc','witness-loss','post-commit-scrub'),default='normal')
    a=p.parse_args();pr=a.profile;assert a.case!='post-commit-scrub' or a.cdc;assert not a.repeat or (a.cdc and a.case=='normal' and a.gui)
    _,image,state,payload,kind=list(samples((a.sheet,a.db,a.db2)))[pr-1]
    if a.hot_fixture:
        from atlas_native_office_dialog_hot_link import build as hot_build
        _,new=hot_build(a.font)
    else:_,new=build(a.font)
    raw,_,labels,_,_=new;rom=struct.unpack('<90112H',raw)
    expected_pin='8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02' if a.hot_fixture else '07d551942327dc7a998f78cbc0df73733c4eaf343799f13027c44e70c3d4b57a'
    assert hashlib.sha256(raw).hexdigest()==expected_pin
    if a.gui:
        from atlas_graphics_font import import_font
        m,_=gui_cpu(image,raw,labels,import_font(a.font,size=14,codepoints=range(32,127)),pr)
    else:m,_=cpu(image,rom,labels)
    name=('SHEET.ASH','DB.ADB','DB2.ADB')[pr-1]
    bank=m.ram[2806];mode=m.ram[2805];flags=mode+4*bank;version=m.ram[3764]+1;total=len(state);crc=zlib.crc32(state)
    pin=(C.c_uint8*32).from_buffer_copy(hashlib.sha256(raw).digest())
    words=struct.unpack('<'+'H'*(total//2),state)
    # Independent native mode-event renderer, checked against AppMachine,
    # updates only the inactive state/frame pair. Preserve the original
    # publication in the expected complete bank snapshot.
    r,l=assembled()
    def expected_after(banks,active):
        n=BankNative(r,l,image);ap=AppMachine(image,mode)
        n.m.banks={b:banks[b][:] for b in STATE_BANKS+FRAME_BANKS}
        n.m.ram[2806]=active;n.m.banks[STATE_BANKS[active]][:len(words)]=words
        ap._locals=words[:64];ap._memory=words[64:];ap._dispatch(mode,MODE,0)
        n.m.ram[2805]=GUI if mode==TEXT else TEXT;n.event(MODE,mode,0,1,ap)
        return {b:(banks[b] if b in (208+active,210+active) else n.m.banks[b]) for b in STATE_BANKS+FRAME_BANKS}
    expected=expected_after(m.banks,bank)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom))
        def hw(v):return ' '.join(f'{w:04x}' for w in v)+'\n'
        (d/'fixture').write_text(f'{bank} {len(words)} {m.sel} {m.data_sel} {pr}\n'+hw(m.ram)+''.join(hw(m.banks[b]) for b in range(208,212))+''.join(hw(expected[b]) for b in range(208,212))+(''.join(hw(expected_after(expected,1-bank)[b]) for b in range(208,212)) if a.repeat else ''))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';top='tb_native_office_open_link_live_cosim';exe=d/'rtl'
        params={'P_ENTRY':'OPEN_LINK_ENTRY','P_DONE':'OPEN_LINK_DELIVERED','P_STOP':'OPN_STOP','P_GATE_STOP':'OPEN_LINK_TRAP','P_INNER_ENTRY':'OPN_ENTRY','P_INNER_DONE':'OPN_SUCCESS',
                'P_TX_START':'OPN_TX_BEGIN','P_TX_END':'OPN_TX_END','P_FAIL':'OPN_FAIL','P_ECHO_START':'OPN_ECHO_BEGIN','P_ECHO_END':'OPN_ECHO_END','P_SCRUB_START':'OPN_SCRUB_READ','P_SCRUB_READ':'OPN_SCRUB_WORD','P_SCRUB_END':'OPN_SCRUB_DONE','P_STAGE_READY':'OPN_STAGE_READY','P_STAGE_WRITE':'OPN_STAGE_WRITE','P_CRC_OK':'OPN_CRC_VERIFIED'}
        for k,v in params.items():assert labels[v][0]==(None if k in ('P_ENTRY','P_DONE','P_GATE_STOP') else PAGE),(k,labels[v])
        mask=sum(1<<(x-3732) for x in SCRATCH)
        files=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_office_open_scope.sv','atlas_ne2000_cdc_mailbox.sv','atlas_native_office_open_witness_cdc.sv','atlas_native_office_open_witness_window.sv',top+'.sv')
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s',top,*(f'-P{top}.{k}={labels[v][1]}' for k,v in params.items()),f'-P{top}.P_COUNT_ADDR={addr(3834)}',f"-P{top}.P_SCRATCH_MASK=98'h{mask:x}",'-o',str(exe),*(str(h/f) for f in files)],check=True)
        cmd=[str(tool/'bin/vvp'),'-M',str(libs),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}',*(f'+{arg}={labels[k][1]}' for arg,k in [('entry','OPEN_LINK_ENTRY'),('done','OPEN_LINK_DELIVERED'),('stop','OPN_STOP'),('scrub_begin','OPN_SCRUB_READ'),('timer','TIMER_ISR')])]
        if a.timer_irqs:cmd.append('+timer-irqs')
        if a.repeat:cmd.append('+repeat')
        if a.case in ('normal','post-commit-scrub'):cmd.append('+'+a.case)
        live=LinkedLive(cmd,a.case);lib=bind(library(d,('atlas_office_open_wire.c','atlas_office_open_route.c','atlas_native_office_open_witness_client.c')))
        c=Scenario(lib,d/'volume',live,files={name:payload,'OLD.TXT':b'a'})
        g=Ingress(c.boot,1,m.ram[3610]);rr=rcp(c.old.receipt);c.g=g;c.a.allow(g,c.old.receipt)
        path=d/'volume'/'store';fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);ident=os.fstat(fd)
        @Guard
        def guard(_,f):
            try:
                x=os.fstat(f);y=os.stat(path,follow_symlinks=False)
                return 0 if (x.st_dev,x.st_ino)==(y.st_dev,y.st_ino)==(ident.st_dev,ident.st_ino) else errno.EACCES
            except OSError:return errno.EACCES
        store=C.c_void_p();assert lib.atlas_store_open_guarded(fd,3,None,0,None,0,HOOK(),None,guard,None,C.byref(store))==0
        ep=C.c_uint32();why=C.c_uint16();calls=[];errors=[]
        @Observe
        def obs(_,out):
            try:
                v=live.op(10);calls.append(v['scope'])
                if a.case=='witness-loss' and len(calls)==3:return -1
                assert v['witness_id']==v['id'] and (v['boot'],v['lease'],v['owner'])==(g.boot,g.lease,g.owner),v
                out[0]=Observed(Ingress(v['boot'],v['lease'],v['owner']),rr,pin,ep.value,v['version'],v['offset'],v['aow'],v['session'],v['freeze'],v['total'],v['count'],v['profile'],v['scope'],v['flags']&3,(v['flags']>>2)&1,(v['flags']>>3)&1,v['exclusive'],v['marker'],v['scrubbed'],v['frozen'])
                return 0
            except Exception as e:errors.append(e);return -1
        provider=Provider(None,obs);client=None;queries=[];expected_epoch=1
        if a.cdc:
            @READ
            def read(_,off,out):
                try:
                    if a.case=='witness-loss' and len(queries)==3 and off==8:return -1
                    out[0]=live.op(16,off)['aow'];return 0
                except Exception as e:errors.append(e);return -1
            @WRITE
            def write(_,off,val):
                try:
                    if off==2:queries.append(val)
                    live.op(17,off,val);return 0
                except Exception as e:errors.append(e);return -1
            @CODE_PROOF
            def proof(_,pinptr,profile,epoch):return int(bytes(pinptr[:32])==bytes(pin) and profile==pr and epoch==ep.value and c.a.enabled)
            io=Io(None,read,write,proof)
            factory=getattr(lib,'atlas_office_open_witness_client_create_hot_fixture' if a.hot_fixture else 'atlas_office_open_witness_client_create')
            factory.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];factory.restype=C.c_void_p
            lib.atlas_office_open_witness_client_provider.argtypes=[C.c_void_p,C.POINTER(Provider)];lib.atlas_office_open_witness_client_provider.restype=C.c_int
            lib.atlas_office_open_witness_client_destroy.argtypes=[C.c_void_p];lib.atlas_office_open_witness_client_destroy.restype=None
            if a.repeat:
                @LIFE
                def life(_,out):
                    try:
                        v=live.op(19)['aow'];withdrawn=(v>>3)&1
                        out[0]=Lifetime(1,(v>>1)&1,(v>>2)&1,withdrawn,((v>>4)&1)&withdrawn);return 0
                    except Exception as e:errors.append(e);return -1
                lifeio=LifeIo(None,life);c.a.enabled=False
                managed_factory=getattr(lib,'atlas_office_open_witness_client_create_managed_hot_fixture' if a.hot_fixture else 'atlas_office_open_witness_client_create_managed')
                managed_factory.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(LifeIo),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];managed_factory.restype=C.c_void_p
                lib.atlas_office_open_witness_client_rebind.argtypes=[C.c_void_p,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32];lib.atlas_office_open_witness_client_rebind.restype=C.c_int
                client=managed_factory(C.byref(io),C.byref(c.a.transport),C.byref(lifeio),C.byref(g),C.byref(rr),expected_epoch,pr,128);assert client
            else:client=factory(C.byref(io),C.byref(c.a.transport),C.byref(g),C.byref(rr),expected_epoch,pr,128);assert client
            provider=Provider();assert lib.atlas_office_open_witness_client_provider(client,C.byref(provider))==0
        route=lib.atlas_office_open_route_create(pr,pin,image,len(image),store,C.byref(provider));assert route
        try:
            assert lib.atlas_office_open_route_attach(route,c.s)==OK and c.finish()==OK
            c.a.allow(g,c.old.receipt)
            for job in range(1,3 if a.repeat else 2):
                if job==2:
                    c.a.enabled=False
                    for attempt in range(128):
                        if live.op(19)['aow']&0x2e==0x2e:break
                    else:raise AssertionError('joint OPEN witness drain not observed')
                    live.op(20);g=Ingress(c.boot,2,m.ram[3610]);expected_epoch=2;version+=1;bank=1-bank;flags=mode+4*bank
                    assert lib.atlas_office_open_witness_client_rebind(client,C.byref(g),C.byref(rr),expected_epoch)==0
                    c.g=g;c.a.allow(g,c.old.receipt);c.t+=4
                assert lib.atlas_sup_bind(c.s,C.byref(g),C.byref(rr),c.t,C.byref(ep),C.byref(why))==OK and ep.value==expected_epoch
                assert lib.atlas_office_open_job_select(route,job,C.byref(g),C.byref(rr),ep.value,version,version,version,name.encode())==0
                live.op(15,ep.value);checked=0
                for j in range(6 if a.case in ('normal','post-commit-scrub') else 2):
                    v=live.op(14);assert v['event']==1 and v['scope']==(2 if j==5 else 1),v
                    c.a.reads.clear();c.a.writes.clear()
                    pump=c.pump();want=FAULT if a.case=='witness-loss' and j==1 else OK
                    assert pump==want,(pump,want,c.a.errors,errors,live.last)
                    off=60*j if j<5 else total;op=1 if j<5 else 2
                    assert bytes(c.a.reads)==request(g,ep.value,pr,version,version,version,total,off,flags,op,crc if op==2 else 0);checked+=282
                    if want==OK:
                        q=bytes(c.a.writes)
                        assert q[60:120]==(state[off:off+60] if op==1 else b'').ljust(60,b'\0')
                        assert zlib.crc32(q[:120])==struct.unpack_from('<I',q,120)[0];checked+=62
                v=live.op(14)
                if a.case in ('normal','post-commit-scrub'):
                    assert v['event']==2 and v['scope']==4 and v['state']==0,v
                    assert lib.atlas_office_open_job_run(route,job)==CODE['INCOMPLETE'] and c.store.read()==c.old
                    v=live.op(14)
                    if a.case=='post-commit-scrub':
                        assert v['event']==4 and v['scope']==0,v
                        assert lib.atlas_office_open_job_run(route,job)==CODE['UNCERTAIN']
                        z=Job();assert lib.atlas_office_open_job_result(route,job,C.byref(z))==0 and z.result.code==CODE['UNCERTAIN'] and z.result.outcome==OUT['NONE']
                    else:
                        assert v['event']==3 and v['scope']==3 and v['delivered_id']==6*job,v
                        assert lib.atlas_office_open_job_run(route,job)==0
                        z=Job();assert lib.atlas_office_open_job_result(route,job,C.byref(z))==0 and z.result.outcome==OUT['NONE'] and z.delivery.current_bank==1-bank
                    assert c.store.read()==c.old and lib.atlas_office_open_job_ack(route,job)==OK and c.j.snapshot()['phase']==0
                else:
                    assert v['event']==4 and v['scope']==0,v
                    if a.case=='bad-crc':assert c.pump()==FAULT
                    z=Job();assert lib.atlas_office_open_job_result(route,job,C.byref(z))==0 and z.result.code==CODE['STALE_GRANT']
                    assert c.store.read()==c.old and lib.atlas_office_open_job_ack(route,job)==OK
                if a.repeat:print('PASS actual managed OPEN',job,'version',version,'epoch',ep.value,'queries',len(queries),'clocks',v['clocks'],flush=True)
            assert not errors and not c.a.errors,(errors,c.a.errors)
            if a.cdc:assert queries==list(range(1,len(queries)+1)),queries
            print('PASS actual overlay inverse OPEN + independent retired witness + C route',pr,'GUI' if a.gui else 'TEXT',a.case,checked,'AFSB words',v['checks'],'bank/scrub checks',len(queries) if a.cdc else len(calls),'coherent HPS queries' if a.cdc else 'observations',v['irqs'],'timer IRQs',v['clocks'],'modeled clocks; ROM SHA',bytes(pin).hex(),flush=True)
        finally:
            c.close();lib.atlas_office_open_route_destroy(route);lib.atlas_store_close(store);os.close(fd)
            if client:lib.atlas_office_open_witness_client_destroy(client)
            live.close()
if __name__=='__main__':main()
