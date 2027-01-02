"""Exact linked ROM loaded/readback in actual overlay RTL -> live C Office.
Initial live RAM/PC, bank backend and grant are fixtures. No physical
boot, external master, asynchronous HPS witness or actual media access.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_link import build,SCRATCH
from atlas_native_office_identity import expected_image,ROOT
from atlas_app import AppMachine,TEXT,GUI
from test_atlas_native_office_link import cpu,gui_cpu,edit,gui_edit,projected,MODELS
from test_atlas_office_wire import Observed,Observe,Provider,frame,reply
from test_atlas_office_route import library,Job
from test_atlas_file_rpc import Ingress,CODE,OUT,rcp,build_image
from test_atlas_file_supervisor import Scenario,OK,FAULT
from test_atlas_file_transport import IDLE,FENCED,FIELDS
from test_atlas_office_wire_live_rtl import Live
from test_atlas_file_supervisor import Transport
from test_atlas_file_rpc import Rcp
P=C.c_void_p
READ=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.c_uint32)
CODE_PROOF=C.CFUNCTYPE(C.c_int,P,C.POINTER(C.c_uint8),C.c_uint8,C.c_uint32)
class Io(C.Structure):_fields_=[('context',P),('read',READ),('write',WRITE),('code_live',CODE_PROOF)]
class Lifetime(C.Structure):_fields_=[('reset_generation',C.c_uint64),('host_drained',C.c_uint8),('cpu_drained',C.c_uint8),('withdrawn',C.c_uint8),('fresh_reset',C.c_uint8)]
LIFE=C.CFUNCTYPE(C.c_int,P,C.POINTER(Lifetime))
class LifeIo(C.Structure):_fields_=[('context',P),('observe',LIFE)]
class LinkedLive(Live):
    def op(self,op,a=0,b=0,c=0,d=0):
        if op==4:self.host_id=c
        if op==5 and a==2:self.word_index=0
        if op==7:
            if self.case=='bad-crc' and self.host_id==2 and self.word_index==61:a^=1
            self.word_index+=1
        self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x} {d:x}\n');self.p.stdin.flush()
        line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read())
        fields=FIELDS+'scope event pc clocks checks version session freeze profile flags offset count total marker frozen exclusive scrubbed witness_id delivered_id aow irqs irq_returns'.split()
        vals=[int(x,16) for x in line.split()[1:]];assert len(vals)==len(fields),(line,len(vals),len(fields))
        self.last=dict(zip(fields,vals));self.count+=1;return self.last
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--profile',choices=MODELS,default='db');p.add_argument('--case',choices=('normal','bad-crc','witness-loss','scope-deny'),default='normal');p.add_argument('--gui',action='store_true');p.add_argument('--timer-irqs',action='store_true');p.add_argument('--cdc',action='store_true');p.add_argument('--repeat',action='store_true');a=p.parse_args();assert not a.repeat or (a.cdc and a.case=='normal')
    base,new=build(a.font);raw,_,labels,_,_=new;rom=struct.unpack('<90112H',raw);pnum=MODELS.index(a.profile)+1;image=expected_image(a.profile)
    name=('SHEET.ASH','DB.ADB','DB2.ADB')[pnum-1];kind=1 if pnum==1 else 2
    if a.gui:
        from atlas_graphics_font import import_font
        m,_=gui_cpu(image,raw,labels,import_font(a.font,size=14,codepoints=range(32,127)),pnum)
    else:m,_=cpu(image,rom,labels)
    app=AppMachine(image,GUI if a.gui else TEXT)
    for k in ('E7\n' if pnum==1 else 'E4\nTR1\nE7\n'):
        app.key(ord(k));(gui_edit if a.gui else edit)(m,ord(k))
    witness,words=projected(m,image,app)
    payload=sheet.encode_sheet(sheet.snapshot(image,words)) if kind==1 else db.encode_db(db.snapshot(image,words))
    bank=m.ram[2806];mode=m.ram[2805];flags=mode+4*bank;version=m.ram[3764]+1;pin=(C.c_uint8*32).from_buffer_copy(hashlib.sha256(raw).digest())
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom))
        def hw(v):return ' '.join(f'{w:04x}' for w in v)+'\n'
        (d/'fixture').write_text(f'{bank} {len(words)} {m.sel} {m.data_sel} {pnum%3+1 if a.case=='scope-deny' else pnum}\n'+hw(m.ram)+hw(m.banks[208])+hw(m.banks[209]))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';top='tb_native_office_link_live_cosim';exe=d/'rtl'
        params={'P_ENTRY':'OFFICE_GATE_ENTRY','P_DONE':'OFFICE_GATE_DELIVERED','P_STOP':'OFFW_STOP','P_GATE_STOP':'OFFICE_GATE_STOP','P_TX_START':'OFFW_TX_BEGIN','P_TX_END':'OFFW_TX_END','P_FAIL':'OFFW_FAIL','P_ECHO_START':'OFFW_ECHO_BEGIN','P_ECHO_END':'OFFW_ECHO_END','P_SCRUB_START':'OFFW_SCRUB_BEGIN','P_SCRUB_READ':'OFFW_SCRUB_READ','P_SCRUB_END':'OFFW_SCRUB_END'}
        for param,key in params.items():assert labels[key][0]==(None if param in ('P_ENTRY','P_DONE','P_GATE_STOP') else 4),(param,labels[key])
        mask=sum(1<<(x-3732) for x in SCRATCH)
        files=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_office_link_scope.sv','atlas_ne2000_cdc_mailbox.sv','atlas_native_office_witness_cdc.sv','atlas_native_office_witness_window.sv',top+'.sv')
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s',top,*(f'-P{top}.{k}={labels[v][1]}' for k,v in params.items()),f"-P{top}.P_SCRATCH_MASK=98'h{mask:x}",'-o',str(exe),*(str(h/f) for f in files)],check=True)
        cmd=[str(tool/'bin/vvp'),'-M',str(libs),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}',*(f'+{arg}={labels[k][1]}' for arg,k in [('entry','OFFICE_GATE_ENTRY'),('done','OFFICE_GATE_DELIVERED'),('stop','OFFW_STOP'),('scrub_begin','OFFW_SCRUB_BEGIN'),('timer','TIMER_ISR')])]
        if a.timer_irqs:cmd.append('+timer-irqs')
        if a.case=='normal':cmd.append('+normal')
        live=LinkedLive(cmd,a.case);lib=library(d,extra=('atlas_native_office_witness_client.c',));c=Scenario(lib,d/'volume',live);g=Ingress(c.boot,1,m.ram[3610]);rr=rcp(c.old.receipt);c.g=g;c.a.allow(g,c.old.receipt)
        ep=C.c_uint32();why=C.c_uint16();calls=[];errors=[]
        @Observe
        def obs(_,out):
            try:
                v=live.op(10);calls.append(v['scope'])
                if a.case=='witness-loss' and len(calls)==3:return -1
                assert v['witness_id']==v['id'] and (v['boot'],v['lease'],v['owner'])==(g.boot,g.lease,g.owner)
                out[0]=Observed(Ingress(v['boot'],v['lease'],v['owner']),rr,pin,ep.value,v['version'],v['offset'],v['session'],v['freeze'],v['total'],v['count'],v['profile'],v['scope'],v['flags']&3,v['flags']>>2,v['marker'],v['frozen'],v['exclusive'],v['scrubbed']);return 0
            except Exception as e:errors.append(e);return -1
        provider=Provider(None,obs);client=None;queries=[]
        # This fresh reset fixture expects first epoch 1; independently
        # compare the actual supervisor result before installing the grant.
        expected_epoch=1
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
            def proof(_,rp,profile,epoch):return int(bytes(rp[:32])==bytes(pin) and profile==pnum and epoch==ep.value and c.a.enabled)
            io=Io(None,read,write,proof)
            lib.atlas_office_witness_client_create.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];lib.atlas_office_witness_client_create.restype=P
            lib.atlas_office_witness_client_provider.argtypes=[P,C.POINTER(Provider)];lib.atlas_office_witness_client_provider.restype=C.c_int
            lib.atlas_office_witness_client_destroy.argtypes=[P];lib.atlas_office_witness_client_destroy.restype=None
            if a.repeat:
                @LIFE
                def life(_,out):
                    try:
                        v=live.op(19)['aow'];withdrawn=(v>>3)&1
                        out[0]=Lifetime(1,(v>>1)&1,(v>>2)&1,withdrawn,((v>>4)&1)&withdrawn);return 0
                    except Exception as e:errors.append(e);return -1
                lifeio=LifeIo(None,life);c.a.enabled=False
                lib.atlas_office_witness_client_create_managed.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(LifeIo),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];lib.atlas_office_witness_client_create_managed.restype=P
                lib.atlas_office_witness_client_rebind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32];lib.atlas_office_witness_client_rebind.restype=C.c_int
                client=lib.atlas_office_witness_client_create_managed(C.byref(io),C.byref(c.a.transport),C.byref(lifeio),C.byref(g),C.byref(rr),expected_epoch,pnum,128);assert client
            else:client=lib.atlas_office_witness_client_create(C.byref(io),C.byref(c.a.transport),C.byref(g),C.byref(rr),expected_epoch,pnum,128);assert client
            provider=Provider();assert lib.atlas_office_witness_client_provider(client,C.byref(provider))==0
        route=lib.atlas_office_route_create(pnum,pin,C.byref(provider));assert route
        try:
            assert lib.atlas_office_route_attach(route,c.s)==OK and c.finish()==OK
            c.a.allow(g,c.old.receipt)
            for job_id in range(1,3 if a.repeat else 2):
                before=c.store.read();begin_clocks=live.last['clocks']
                if job_id==2:
                    c.a.enabled=False
                    for attempt in range(128):
                        if live.op(19)['aow']&0x2e==0x2e:break
                    else:raise AssertionError('joint witness drain not observed')
                    live.op(20);g=Ingress(c.boot,2,m.ram[3610]);rr=rcp(before.receipt);expected_epoch=2;version+=1
                    assert lib.atlas_office_witness_client_rebind(client,C.byref(g),C.byref(rr),expected_epoch)==0
                    c.g=g;c.a.allow(g,before.receipt);c.t+=4
                assert lib.atlas_sup_bind(c.s,C.byref(g),C.byref(rr),c.t,C.byref(ep),C.byref(why))==OK and ep.value==expected_epoch
                assert lib.atlas_office_job_select(route,job_id,C.byref(g),C.byref(rr),ep.value,version,version,version,name.encode(),int(job_id==2))==0
                live.op(15,ep.value)
                if a.case=='scope-deny':
                    # A trusted wrong-profile fixture must not produce a
                    # real AFSB request or C durable effect, even though
                    # the exact linked app reaches its transport code.
                    v=live.op(14);assert v['event']==4 and v['scope']==0 and v['id']==0 and c.store.read()==before and not queries and not calls,v
                    print('PASS linked scope denies mismatched independently supplied profile: no request, no storage',flush=True)
                    return
                dig=hashlib.sha256(payload).digest();total=len(witness);checked=0
                for j in range(10 if a.case=='normal' else 2):
                    v=live.op(14);assert v['event']==1 and v['scope']==(2 if j==9 else 1),v
                    c.a.reads.clear();c.a.writes.clear();pump=c.pump();want=FAULT if a.case=='witness-loss' and j==1 else OK
                    assert pump==want,(pump,want,c.a.errors,errors,live.last)
                    off=512*j if j<9 else total;part=witness[off:off+512] if j<9 else b''
                    assert bytes(c.a.reads)==frame(g,ep.value,version,flags,total,off,version,version,pnum,part,1 if j<9 else 2);checked+=282
                    if want==OK:
                        done=j>=8;phase=3 if j==9 else 2 if j==8 else 1
                        reply(bytes(c.a.writes),g,rr,ep.value,version,flags,total,off+len(part),version,version,pnum,phase,kind if done else 0,len(payload) if done else 0,dig if done else bytes(32),1 if j<9 else 2);checked+=62
                v=live.op(14)
                if a.case=='normal':
                    assert v['event']==2 and v['scope']==4 and v['state']==IDLE,v
                    assert lib.atlas_office_job_run(route,job_id,c.t+1)==CODE['INCOMPLETE'] and c.store.read()==before
                    v=live.op(14);assert v['event']==3 and v['scope']==3 and v['delivered_id']==10*job_id,v
                    assert lib.atlas_office_job_run(route,job_id,c.t+2)==0
                    z=Job();assert lib.atlas_office_job_result(route,job_id,C.byref(z))==0 and z.result.outcome==OUT['COMMITTED']
                    expected_image_bytes=build_image({'OLD.TXT':b'a',name:payload});after=c.store.read()
                    assert after.image==expected_image_bytes and c.store.read_retained(before.receipt)==before and after.receipt.generation==before.receipt.generation+int(expected_image_bytes!=before.image),(job_id,after.receipt.generation,before.receipt.generation)
                    assert lib.atlas_office_job_run(route,job_id,c.t+3)==CODE['TERMINAL'] and lib.atlas_office_job_ack(route,job_id)==OK and c.j.snapshot()['phase']==0
                else:
                    assert v['event']==4 and v['scope']==0 and v['state']==FENCED,v
                    if a.case=='bad-crc':assert c.pump()==FAULT
                    z=Job();assert lib.atlas_office_job_result(route,job_id,C.byref(z))==0 and z.result.code==CODE['STALE_GRANT']
                    assert c.store.read()==before and lib.atlas_office_job_ack(route,job_id)==OK
                if a.repeat:print('PASS actual managed job',job_id,'version',version,'epoch',ep.value,'queries',len(queries),'clocks',v['clocks']-begin_clocks,flush=True)
            assert not errors and not c.a.errors,(errors,c.a.errors)
            if a.cdc:assert queries==list(range(1,len(queries)+1)),queries
            print('PASS exact protected GUI ROM overlay/CPU/AFSB/retired witness -> C route',a.profile,'GUI' if a.gui else 'TEXT',a.case,'timer IRQs' if a.timer_irqs else 'no injected IRQ',checked,'wire word checks',v['checks'],'scrub/lifetime checks',len(queries) if a.cdc else len(calls),'coherent HPS queries' if a.cdc else 'witness reads',v['irqs'],'precise timer IRQs',v['clocks'],'modeled clocks; ROM SHA',bytes(pin).hex(),flush=True)
        finally:
            c.close();lib.atlas_office_route_destroy(route)
            if client:lib.atlas_office_witness_client_destroy(client)
            live.close()
if __name__=='__main__':main()
