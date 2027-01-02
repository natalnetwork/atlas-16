"""Native Office CPU -> actual AFSB RTL -> C OfficeRoute/durable store.
The independent provider consumes actual retired witness signals in
this synchronous simulation. No physical CDC/board boot authority.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass,assembled,STATE_BANKS
from atlas_app import AppMachine,TEXT,GUI,START,MODE
from test_atx3_banked import BankNative
from test_atlas_office_projection_store import samples
from test_atlas_office_wire import Observed,Observe,Provider,frame,reply
from test_atlas_office_route import library,Job
from test_atlas_file_rpc import Ingress,CODE,OUT,rcp,build_image
from test_atlas_file_supervisor import Scenario,OK,FAULT
from test_atlas_file_transport import RTL,FIELDS,IDLE,FENCED

class Live(RTL):
    def __init__(self,cmd,case):
        super().__init__(cmd);self.case=case;self.host_id=0;self.word_index=0;self.last=None
    def op(self,op,a=0,b=0,c=0,d=0):
        if op==4:self.host_id=c
        if op==5 and a==2:self.word_index=0
        if op==7:
            if self.case=='bad-crc' and self.host_id==2 and self.word_index==61:a^=1
            self.word_index+=1
        self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x} {d:x}\n');self.p.stdin.flush()
        line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read())
        fields=FIELDS+'scope event pc clocks checks version session freeze profile flags offset count total marker frozen exclusive scrubbed witness_id delivered_id'.split()
        vals=[int(x,16) for x in line.split()[1:]];assert len(vals)==len(fields),(line,len(vals),len(fields))
        self.last=dict(zip(fields,vals));self.count+=1;return self.last

def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--restore-dir',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--profile',choices=('sheet','db','db2'),default='db');p.add_argument('--case',choices=('normal','bad-crc','witness-loss'),default='normal');p.add_argument('--compact',action='store_true');a=p.parse_args()
    from atlas_native_office_wire import source
    profiles=('sheet','db','db2');index=profiles.index(a.profile);pnum=index+1
    name,image,state,payload,kind=list(samples((a.sheet,a.db,a.db2)))[index]
    restore=(a.restore_dir/(a.profile+'.state')).read_bytes()
    words=struct.unpack('<'+'H'*(len(restore)//2),restore);r,l=assembled();n=BankNative(r,l,image);app=AppMachine(image,TEXT);n.event(START,TEXT,0,1,app)
    active=n.m.ram[2806];n.m.banks[STATE_BANKS[active]][:len(words)]=words;app._locals=words[:64];app._memory=words[64:];app.switch(GUI);n.event(MODE,GUI,0,1,app)
    bank=n.m.ram[2806];mode=n.m.ram[2805];flags=mode+4*bank;actual=n.m.banks[STATE_BANKS[bank]][:len(words)]
    witness=image+struct.pack('<'+'H'*len(words),*([0]*70+actual[70:]));assert witness==image+state
    local=n.m.ram[:]
    for i in range(3732,3852):local[i]=0
    local[155]=14;local[3527]=77;local[3529]=mode;local[3610]=local[3611]=77;local[3733]=7;local[3734]=0;local[3774]=5;local[3782]=pnum
    asm=['@17767','D=A','@BANK_CTRL','M=D','@OFFW_ENTRY','0;JMP']+source(compact=a.compact).splitlines()+['(RETURN)','@RETURN','0;JMP']
    labels=first_pass(asm);sym=labels.copy();rom=[int(w,2) for w in second_pass(asm,sym)];assert sym==labels
    full=struct.pack('<32768H',*(rom+[0]*(32768-len(rom))));pin=(C.c_uint8*32).from_buffer_copy(hashlib.sha256(full).digest())
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<32768H',full)))
        def hw(v):return ' '.join(f'{w:04x}' for w in v)+'\n'
        (d/'fixture').write_text(f'{bank} {len(words)}\n'+hw(local)+hw(n.m.banks[208])+hw(n.m.banks[209]))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';top='tb_native_office_wire_live_cosim';exe=d/'rtl'
        params={'P_ENTRY':'OFFW_ENTRY','P_DONE':'OFFW_SUCCESS','P_STOP':'OFFW_STOP','P_TX_START':'OFFW_TX_BEGIN','P_TX_END':'OFFW_TX_END','P_FAIL':'OFFW_FAIL','P_ECHO_START':'OFFW_ECHO_BEGIN','P_ECHO_END':'OFFW_ECHO_END','P_SCRUB_START':'OFFW_SCRUB_BEGIN','P_SCRUB_READ':'OFFW_SCRUB_READ','P_SCRUB_END':'OFFW_SCRUB_END'}
        files=('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_office_wire_scope.sv',top+'.sv')
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s',top,*(f'-P{top}.{k}={labels[v]}' for k,v in params.items()),*(['-P'+top+'.P_CHUNK_START=5650','-P'+top+'.P_STAGE_END=6012'] if a.compact else []),'-o',str(exe),*(str(h/f) for f in files)],check=True)
        cmd=[str(tool/'bin/vvp'),'-M',str(libs),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}',*(f'+{arg}={labels[k]}' for arg,k in [('entry','OFFW_ENTRY'),('done','OFFW_SUCCESS'),('stop','OFFW_STOP'),('scrub_begin','OFFW_SCRUB_BEGIN')])]
        live=Live(cmd,a.case);lib=library(d);c=Scenario(lib,d/'volume',live);g=Ingress(c.boot,1,77);rr=rcp(c.old.receipt);c.g=g;c.a.allow(g,c.old.receipt)
        ep=C.c_uint32();why=C.c_uint16();calls=[];errors=[]
        @Observe
        def obs(_,out):
            try:
                v=live.op(10);calls.append(v['scope'])
                if a.case=='witness-loss' and len(calls)==3:return -1
                assert v['witness_id']==v['id'] and (v['boot'],v['lease'],v['owner'])==(g.boot,g.lease,g.owner)
                z=Observed(Ingress(v['boot'],v['lease'],v['owner']),rr,pin,ep.value,v['version'],v['offset'],v['session'],v['freeze'],v['total'],v['count'],v['profile'],v['scope'],v['flags']&3,v['flags']>>2,v['marker'],v['frozen'],v['exclusive'],v['scrubbed'])
                out[0]=z;return 0
            except Exception as e:errors.append(e);return -1
        provider=Provider(None,obs);route=lib.atlas_office_route_create(pnum,pin,C.byref(provider));assert route
        try:
            assert lib.atlas_office_route_attach(route,c.s)==OK and c.finish()==OK
            assert lib.atlas_sup_bind(c.s,C.byref(g),C.byref(rr),0,C.byref(ep),C.byref(why))==OK
            assert lib.atlas_office_job_select(route,1,C.byref(g),C.byref(rr),ep.value,7,6,6,name.encode(),0)==0
            live.op(15,ep.value)
            digest=hashlib.sha256(payload).digest();total=len(witness);checked=0
            for j in range(10 if a.case=='normal' else 2):
                v=live.op(14);assert v['event']==1 and v['scope']==(2 if j==9 else 1),v
                c.a.reads.clear();c.a.writes.clear()
                pump=c.pump();want=FAULT if a.case=='witness-loss' and j==1 else OK
                assert pump==want,(pump,want,c.a.errors,errors,live.last)
                off=512*j if j<9 else total;part=witness[off:off+512] if j<9 else b''
                assert bytes(c.a.reads)==frame(g,ep.value,7,flags,total,off,6,6,pnum,part,1 if j<9 else 2)
                checked+=282
                if want==OK:
                    done=j>=8;phase=3 if j==9 else 2 if j==8 else 1
                    reply(bytes(c.a.writes),g,rr,ep.value,7,flags,total,off+len(part),6,6,pnum,phase,kind if done else 0,len(payload) if done else 0,digest if done else bytes(32),1 if j<9 else 2)
                    checked+=62
            v=live.op(14)
            if a.case=='normal':
                assert v['event']==2 and v['scope']==4 and v['state']==IDLE,v
                assert lib.atlas_office_job_run(route,1,c.t+1)==CODE['INCOMPLETE'] and c.store.read()==c.old
                v=live.op(14);assert v['event']==3 and v['scope']==3 and v['delivered_id']==10,v
                assert lib.atlas_office_job_run(route,1,c.t+2)==0
                z=Job();assert lib.atlas_office_job_result(route,1,C.byref(z))==0 and z.result.outcome==OUT['COMMITTED']
                assert c.store.read().image==build_image({'OLD.TXT':b'a',name:payload}) and c.store.read_retained(c.old.receipt)==c.old
                assert lib.atlas_office_job_run(route,1,c.t+3)==CODE['TERMINAL'] and lib.atlas_office_job_ack(route,1)==OK and c.j.snapshot()['phase']==0
            else:
                assert v['event']==4 and v['scope']==0 and v['state']==FENCED,v
                if a.case=='bad-crc':assert c.pump()==FAULT
                z=Job();assert lib.atlas_office_job_result(route,1,C.byref(z))==0 and z.result.code==CODE['STALE_GRANT']
                assert c.store.read()==c.old and lib.atlas_office_job_ack(route,1)==OK
            assert not errors and not c.a.errors,(errors,c.a.errors)
            print('PASS live actual Office native CPU/AFSB/retired scope -> C supervisor',a.profile,a.case,checked,'word checks',len(calls),'witness reads',v['clocks'],'modeled clocks; ROM SHA',bytes(pin).hex())
        finally:c.close();lib.atlas_office_route_destroy(route);live.close()
if __name__=='__main__':main()
