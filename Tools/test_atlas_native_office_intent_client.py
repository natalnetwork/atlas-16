"""Actual relative AOI1 RTL/CDC plus pinned independent C client."""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_native_doc_witness_client import Window
ROOT=Path(__file__).resolve().parents[1]
ROM='5d4f43533571063baef3b45b6866a1e6665c46300f7a21be6f9314ae8ad6a09b'
BOOT=0x1122334455667788;GEN=0xdeadbeef01234567
P=C.c_void_p;READ=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.POINTER(C.c_uint32));WRITE=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.c_uint32)
class Context(C.Structure):
    _fields_=[('boot',C.c_uint64),('generation',C.c_uint64),('owner',C.c_uint16)]+[(k,C.c_uint8)for k in ('profile','mode','bank','live','host_drained','cpu_drained','host_fresh','cpu_fresh')]
class Notice(C.Structure):
    _fields_=[('boot',C.c_uint64),('generation',C.c_uint64),('serial',C.c_uint32),('owner',C.c_uint16),('key_sequence',C.c_uint16)]+[(k,C.c_uint8)for k in ('profile','mode','bank','save')]
OBS=C.CFUNCTYPE(C.c_int,P,C.POINTER(C.c_uint8),C.POINTER(Context))
class Io(C.Structure):_fields_=[('context',P),('read32',READ),('write32',WRITE),('observe',OBS)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument("--aon1-fixture",action="store_true");a=p.parse_args()
    from atlas_native_office_open_actor_link import PIN as AON_PIN
    expected_pin=AON_PIN if a.aon1_fixture else ROM
    iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);so=d/'client.so';exe=d/'rtl';top='tb_atlas_native_office_intent_window_cosim'
        subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror','-pedantic','-std=c11','-shared','-fPIC',str(src/'atlas_native_office_intent_client.c'),'-o',str(so)],check=True)
        l=C.CDLL(str(so));factory=getattr(l,"atlas_office_intent_client_create_aon1_fixture" if a.aon1_fixture else "atlas_office_intent_client_create");factory.argtypes=[C.POINTER(Io),C.c_uint];factory.restype=P;other=getattr(l,"atlas_office_intent_client_create" if a.aon1_fixture else "atlas_office_intent_client_create_aon1_fixture");other.argtypes=factory.argtypes;other.restype=P
        l.atlas_office_intent_client_query.argtypes=[P,C.c_uint32,C.POINTER(Notice)];l.atlas_office_intent_client_query.restype=C.c_int
        l.atlas_office_intent_client_destroy.argtypes=[P]
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,'-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_office_intent_cdc.sv','atlas_native_office_intent_window.sv',top+'.sv')]],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];checks=0
        fields={'owner':(66,16,9),'boot':(146,64,0),'generation':(82,64,0),'profile':(58,8,4),'mode':(50,8,0),'bank':(49,1,0),'serial':(17,32,0),'reserved':(223,1,1)}
        class Case:
            def __init__(self,profile=1):
                self.w=Window(cmd);self.fault=None;self.reads=[];self.writes=[];self.proofs=0;self.set_context(profile,2,1,0x7788);self.notice(7,0xffff,1)
                self.w.op(7,15)
                @READ
                def read(_,index,out):
                    self.reads.append(index)
                    if self.fault=='read-loss' and index==8:return -1
                    v=self.w.op(0,index)[0]
                    if self.fault=='capability' and index==0:v^=1
                    if self.fault=='nonce' and index==4:v^=1
                    if self.fault=='torn' and index==7 and self.reads.count(index)==2:v^=1
                    if self.fault in fields and 5<=index<=11:
                        first,n,value=fields[self.fault];bit=32*(index-5)
                        for i in range(first,first+n):
                            if bit<=i<bit+32:v=(v&~(1<<(i-bit)))|(((value>>(i-first))&1)<<(i-bit))
                    if index==7 and self.reads.count(index)==1:
                        if self.fault=='drop-cpu':self.w.op(5,3)
                        if self.fault=='drop-host':self.w.op(5,5)
                        if self.fault=='new-notice':self.notice(self.serial+1,0,0)
                    out[0]=v;return 0
                @WRITE
                def write(_,index,v):
                    self.writes.append((index,v));self.w.op(1,index,v)
                    return -1 if (self.fault,index) in (('lost-stage',3),('lost-go',2),('lost-ack',12)) else 0
                @OBS
                def observe(_,rom,out):
                    if bytes(rom[:32]).hex()!=expected_pin:return -1
                    self.proofs+=1
                    if self.fault=='pre-code' or self.fault=='post-code' and self.proofs>3:return -1
                    flags=self.w.op(9)[0]
                    x=out.contents;x.boot=BOOT;x.generation=GEN;x.owner=self.owner;x.profile=self.profile;x.mode=self.mode;x.bank=self.bank;x.live=1
                    x.host_drained=flags&1;x.cpu_drained=(flags>>1)&1;x.host_fresh=(flags>>2)&1;x.cpu_fresh=(flags>>3)&1
                    if self.fault=='post-generation' and self.proofs>3:x.generation+=1
                    if self.fault=='post-drain' and self.proofs>3:x.cpu_drained=0
                    return 0
                self.io=Io(None,read,write,observe);before=(len(self.reads),len(self.writes));assert not other(C.byref(self.io),256) and before==(len(self.reads),len(self.writes));self.c=factory(C.byref(self.io),256)
                assert self.c,(self.reads,self.proofs)
            def set_context(self,p,m,b,o):
                self.profile=p;self.mode=m;self.bank=b;self.owner=o;self.ctx=o+(p<<16)+(m<<24)+(b<<32)
                self.w.op(2,BOOT,GEN,self.ctx);self.w.op(3,BOOT,GEN,self.ctx)
            def notice(self,s,seq,save,pending=1):
                self.serial=s;self.sequence=seq;self.save=save;self.w.op(4,self.ctx+(pending<<33)+(save<<34),s,seq)
            def query(self,want,expected=0):
                nonlocal checks
                n=Notice();C.memset(C.byref(n),0xa5,C.sizeof(n));result=l.atlas_office_intent_client_query(self.c,expected,C.byref(n))
                assert result==want,(self.fault,want,result,self.reads,self.writes)
                if want==1:assert (n.boot,n.generation,n.owner,n.profile,n.mode,n.bank,n.serial,n.key_sequence,n.save)==(BOOT,GEN,self.owner,self.profile,self.mode,self.bank,self.serial,self.sequence,self.save)
                else:assert bytes(n)==bytes(C.sizeof(n))
                checks+=1
            def close(self):l.atlas_office_intent_client_destroy(self.c);self.w.close()
        for profile in (1,2,3):
            c=Case(profile)
            try:
                c.query(1);c.query(1,7);c.query(0,8);c.notice(7,0xffff,1,0);c.query(0)
                c.notice(8,0,0);c.query(1,8);c.set_context(profile,1,0,0x2233);c.notice(9,1,1);c.query(1)
                assert [v for i,v in c.writes if i==2]==[v for i,v in c.writes if i==12]==list(range(1,7))
                assert not factory(C.byref(c.io),256),"cannot re-mint nonce client"
                c.notice(8,0,0);c.query(-1);r=len(c.reads);w=len(c.writes);c.query(-1);assert (r,w)==(len(c.reads),len(c.writes))
            finally:c.close()
        faults=tuple(fields)+('read-loss','capability','nonce','torn','drop-cpu','drop-host','new-notice','lost-stage','lost-go','lost-ack','pre-code','post-code','post-generation','post-drain')
        for f in faults:
            c=Case()
            try:
                c.fault=f;c.reads=[];c.query(-1);r=len(c.reads);w=len(c.writes);c.query(-1);assert (r,w)==(len(c.reads),len(c.writes)),f
            finally:c.close()
        c=Case()
        try:
            c.query(1);c.notice(7,0,0);c.query(-1)
        finally:c.close()
        bad_bus=('unknown-register','partial-stage','go-without-stage','double-stage','owner-drift','access-drift','wrong-ack','write-during-result')
        for f in bad_bus:
            c=Case()
            try:
                if f=='unknown-register':c.w.op(1,15,0)
                elif f=='partial-stage':c.w.op(8,3,0,7)
                elif f=='go-without-stage':c.w.op(1,2,1)
                else:
                    c.w.op(1,3,0)
                    if f=='double-stage':c.w.op(1,3,7)
                    elif f=='owner-drift':c.w.op(2,BOOT,GEN,c.ctx+1)
                    elif f=='access-drift':c.w.op(5,6);c.w.op(5,7)
                    else:
                        c.w.op(1,2,1);c.w.op(7,30)
                        assert c.w.op(0,1)[0]==44
                        c.w.op(1,12 if f=='wrong-ack' else 3,2)
                c.w.op(7,30);assert c.w.op(0,1)[0]&16,f
                assert all(c.w.op(0,i)[0]==0 for i in range(5,12)),f
                assert c.w.op(9)[0]&3==3,f
            finally:c.close()
        print('PASS',checks,'actual AOI1 C/window observations;',len(faults),'fault classes,',len(bad_bus),'invalid bus sequences, stale/mutated serials and reset freshness')
if __name__=='__main__':main()
