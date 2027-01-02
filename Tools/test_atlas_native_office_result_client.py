"""Real AOR1 C/relative window/CDC; independent synthetic contexts."""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_dialog_choice import Result
from test_atlas_native_office_intent_client import READ,WRITE,P
ROOT=Path(__file__).resolve().parents[1]
ROM='8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02'
BOOT=0x1122334455667788;GEN=0xdeadbeef01234567
class Context(C.Structure):
    _fields_=[('boot',C.c_uint64),('generation',C.c_uint64),('serial',C.c_uint32),('ticket',C.c_uint32),('owner',C.c_uint16)]+[(k,C.c_uint8)for k in ('profile','mode','bank','save','live','host_drained','cpu_drained','host_fresh','cpu_fresh')]
OBS=C.CFUNCTYPE(C.c_int,P,C.POINTER(C.c_uint8),C.POINTER(Context))
class Io(C.Structure):_fields_=[('context',P),('read32',READ),('write32',WRITE),('observe',OBS)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--ratios',default='7:5,3:11,11:3');p.add_argument("--aon1-fixture",action="store_true");a=p.parse_args()
 from atlas_native_office_open_actor_link import PIN as AON_PIN
 expected_pin=AON_PIN if a.aon1_fixture else ROM
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools'
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);so=d/'client.so';exe=d/'rtl';top='tb_atlas_native_office_result_window_cosim'
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(src/'atlas_native_office_result_client.c'),'-o',str(so)],check=True)
    l=C.CDLL(str(so));factory=getattr(l,"atlas_office_result_client_create_aon1_fixture" if a.aon1_fixture else "atlas_office_result_client_create_hot_fixture");factory.argtypes=[C.POINTER(Io),C.c_uint];factory.restype=P;other=getattr(l,"atlas_office_result_client_create_hot_fixture" if a.aon1_fixture else "atlas_office_result_client_create_aon1_fixture");other.argtypes=factory.argtypes;other.restype=P
    l.atlas_office_result_client_query.argtypes=[P,C.c_uint32,C.c_uint32,C.POINTER(Result)];l.atlas_office_result_client_query.restype=C.c_int
    l.atlas_office_result_client_destroy.argtypes=[P];l.atlas_office_result_client_destroy.restype=None
    fields={'index':(0,9,300),'canceled':(9,1,1),'ticket':(10,32,0),'serial':(42,32,0),'save':(74,1,1),'bank':(75,1,0),'mode':(76,8,1),'profile':(84,8,0),'owner':(92,16,0),'generation':(108,64,0),'boot':(172,64,0),'reserved':(255,1,1)}
    for ratio in a.ratios.split(','):
      h,c=ratio.split(':');checks=0
      subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,f'-P{top}.H={h}',f'-P{top}.C={c}','-o',str(exe),*[str(hw/x)for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_office_result_cdc.sv','atlas_native_office_result_window.sv',top+'.sv')]],check=True)
      cmd=[str(iv/'bin/vvp'),'-M',str(libs),str(exe)]
      class Case:
        def __init__(self,p=1):
            self.w=Window(cmd);self.fault=None;self.reads=[];self.writes=[];self.proofs=0
            self.context(p,7,9,0);self.flags(127,17);self.w.op(7,30)
            @READ
            def read(_,i,out):
                self.reads.append(i)
                if self.fault=='read-loss' and i==8:return -1
                v=self.w.op(0,i)[0]
                if self.fault=='cap' and i==0:v^=1
                if self.fault=='echo' and i==3:v^=1
                if self.fault=='torn' and i==6 and self.reads.count(i)==2:v^=1
                if self.fault in fields and 4<=i<=11:
                    start,n,value=fields[self.fault];base=32*(i-4)
                    for k in range(start,start+n):
                        if base<=k<base+32:v=(v&~(1<<(k-base)))|(((value>>(k-start))&1)<<(k-base))
                if i==6 and self.reads.count(i)==1:
                    if self.fault=='drop-cpu':self.flags(123,self.index,self.cancel)
                    if self.fault=='drop-host':self.flags(63,self.index,self.cancel)
                out[0]=v;return 0
            @WRITE
            def write(_,i,v):
                self.writes.append((i,v));self.w.op(1,i,v)
                return -1 if (self.fault,i) in (('lost-go',2),('lost-ack',12)) else 0
            @OBS
            def observe(_,pin,out):
                if bytes(pin[:32]).hex()!=expected_pin:return -1
                self.proofs+=1
                if self.fault=='pre-proof' or self.fault=='post-proof' and self.proofs>3:return -1
                flags=self.w.op(9)[0];x=out.contents
                x.boot=BOOT;x.generation=GEN;x.serial=self.serial;x.ticket=self.ticket;x.owner=0x7788;x.profile=self.profile;x.mode=2;x.bank=1;x.save=self.save;x.live=1
                x.host_drained=flags&1;x.cpu_drained=(flags>>1)&1;x.host_fresh=(flags>>2)&1;x.cpu_fresh=(flags>>3)&1
                if self.fault=='post-generation' and self.proofs>3:x.generation+=1
                if self.fault=='post-drain' and self.proofs>3:x.cpu_drained=0
                return 0
            self.io=Io(None,read,write,observe);before=(len(self.reads),len(self.writes));assert not other(C.byref(self.io),256) and before==(len(self.reads),len(self.writes));self.c=factory(C.byref(self.io),256);assert self.c
        def context(self,p,s,t,save):
            self.profile=p;self.serial=s;self.ticket=t;self.save=save
            self.context_words=(BOOT,GEN,0x7788+(p<<16)+(2<<24)+(1<<32)+(save<<33),(s<<32)|t)
            for op in (2,3,4):self.w.op(op,*self.context_words)
        def flags(self,v,index,cancel=0):
            self.index=index;self.cancel=cancel;self.w.op(5,v,index+(cancel<<9))
        def query(self,want,s=None,t=None):
            nonlocal checks
            result=Result();C.memset(C.byref(result),0xa5,C.sizeof(result));rc=l.atlas_office_result_client_query(self.c,self.serial if s is None else s,self.ticket if t is None else t,C.byref(result))
            assert rc==want,(ratio,self.fault,want,rc,self.reads,self.writes)
            if want==1:assert (result.serial,result.ticket,result.owner,result.index,result.profile,result.mode,result.bank,result.save,result.canceled)==(self.serial,self.ticket,0x7788,self.index,self.profile,2,1,self.save,self.cancel)
            else:assert bytes(result)==bytes(C.sizeof(result))
            checks+=1
        def close(self):l.atlas_office_result_client_destroy(self.c);self.w.close()
      for profile in (1,2,3):
        x=Case(profile)
        try:
          x.query(1);x.query(1);x.flags(123,17);x.query(0);x.flags(127,17);x.query(1)
          x.context(profile,8,10,1);x.flags(127,511,1);x.query(1)
          assert [v for i,v in x.writes if i==2]==[v for i,v in x.writes if i==12]==list(range(1,6))
          assert not factory(C.byref(x.io),256)
          x.flags(63,511,1);assert x.w.op(9)[0]&0x13==0x13
          assert all(x.w.op(0,i)[0]==0 for i in range(13))
          x.flags(127,511,1)
          x.context(profile,9,10,1);x.query(-1);r=len(x.reads);w=len(x.writes);x.query(-1);assert (r,w)==(len(x.reads),len(x.writes))
        finally:x.close()
      for fault in tuple(fields)+('read-loss','cap','echo','torn','drop-cpu','drop-host','lost-go','lost-ack','pre-proof','post-proof','post-generation','post-drain'):
        x=Case()
        try:
          x.fault=fault;x.reads=[];x.query(-1);r=len(x.reads);w=len(x.writes);x.query(-1);assert (r,w)==(len(x.reads),len(x.writes))
        finally:x.close()
      for fault in ('wrong-query','same-result-mutation','serial-replay','ticket-replay','denied-then-replay','denied-context-mutation','bad-ack','partial-go','unknown-write','duplicate-go','context-loss','access-loss'):
        x=Case()
        try:
          if fault=='wrong-query':x.query(-1,t=8)
          elif fault=='same-result-mutation':x.query(1);x.flags(127,18);x.query(-1)
          elif fault=='serial-replay':x.query(1);x.context(1,6,10,0);x.query(-1)
          elif fault=='ticket-replay':x.query(1);x.context(1,8,8,0);x.query(-1)
          elif fault=='denied-then-replay':x.query(1);x.context(1,8,10,0);x.flags(123,17);x.query(0);x.context(1,7,9,0);x.flags(127,17);x.query(-1)
          elif fault=='denied-context-mutation':x.flags(123,17);x.query(0);x.context(1,7,9,1);x.flags(127,17);x.query(-1)
          else:
            if fault=='partial-go':x.w.op(8,2,1,7)
            elif fault=='unknown-write':x.w.op(1,15,1)
            else:
              x.w.op(1,2,1);x.w.op(7,40)
              assert x.w.op(0,1)[0]==44
              if fault=='bad-ack':x.w.op(1,12,2)
              if fault=='duplicate-go':x.w.op(1,2,2)
              if fault=='context-loss':x.w.op(2,BOOT,GEN+1,x.context_words[2],x.context_words[3])
              if fault=='access-loss':x.flags(63,17);x.flags(127,17)
            x.w.op(7,50);assert x.w.op(0,1)[0]&16,fault
            assert all(x.w.op(0,i)[0]==0 for i in range(4,12)),fault
            assert x.w.op(9)[0]&3==3,fault
            x.flags(63,17);assert x.w.op(9)[0]&0x30==0x20,fault;checks+=1
        finally:x.close()
      print('PASS AOR1 C/window/CDC',ratio,checks,'observations and fault checks')
if __name__=='__main__':main()
