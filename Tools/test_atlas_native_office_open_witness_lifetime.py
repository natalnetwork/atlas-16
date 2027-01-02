"""Managed Office witness lifecycle on actual relative CDC window.
The reset generation is an independent fixture, not a mapped board proof.
"""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,rcp,GenerationStore,build_image
from test_atlas_file_supervisor import Transport,STEP,LIVE
from test_atlas_office_open_wire import Observed,Provider
from test_atlas_native_office_link_rtl import Io,READ,WRITE,CODE_PROOF,P,Lifetime,LIFE,LifeIo
from test_atlas_native_office_open_witness_client import Window,ROM

def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--hot-fixture',action='store_true');p.add_argument('--aon1-fixture',action='store_true');a=p.parse_args();assert not (a.aon1_fixture and a.hot_fixture)
    from atlas_native_office_open_actor_link import PIN as AON1_PIN
    expected_rom=AON1_PIN if a.aon1_fixture else '8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02' if a.hot_fixture else ROM;iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/'Software/tools';so=d/'client.so';exe=d/'rtl'
        subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror','-pedantic','-std=c11','-shared','-fPIC','-I',str(src),str(src/'atlas_native_office_open_witness_client.c'),str(src/'atlas_document_capture.c'),'-lcrypto','-o',str(so)],check=True)
        l=C.CDLL(str(so));factory=getattr(l,'atlas_office_open_witness_client_create_managed_aon1_fixture' if a.aon1_fixture else 'atlas_office_open_witness_client_create_managed_hot_fixture' if a.hot_fixture else 'atlas_office_open_witness_client_create_managed');factory.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(LifeIo),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];factory.restype=P
        l.atlas_office_open_witness_client_rebind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32];l.atlas_office_open_witness_client_rebind.restype=C.c_int
        l.atlas_office_open_witness_client_provider.argtypes=[P,C.POINTER(Provider)];l.atlas_office_open_witness_client_provider.restype=C.c_int;l.atlas_office_open_witness_client_destroy.argtypes=[P]
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_native_office_open_witness_window_cosim','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_office_open_witness_cdc.sv','atlas_native_office_open_witness_window.sv','tb_atlas_native_office_open_witness_window_cosim.sv')]],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];store=GenerationStore.initialize(d/'store',build_image({'OLD.TXT':b'a'}));rr=rcp(store.read().receipt)
        class Case:
            def __init__(self,fresh=True):
                self.w=Window(cmd);self.g=Ingress(BOOT,LEASE,8);self.epoch=7;self.id=9;self.generation=1;self.enabled=False;self.fault=None;self.queries=[]
                self.w.set_context(self.g,self.id);self.w.role(1,self.id);self.w.op(5,1);self.w.op(7,20)
                if not fresh:self.fault='not-fresh'
                @READ
                def read(_,off,out):out[0]=self.w.op(0,off)[0];return 0
                @WRITE
                def write(_,off,value):
                    if off==2:self.queries.append(value)
                    self.w.op(1,off,value);return 0
                @CODE_PROOF
                def code(_,rom,profile,epoch):return int(bytes(rom[:32]).hex()==expected_rom and profile==1 and epoch==self.epoch and self.enabled)
                @STEP
                def step(_,act,g,id,w,out):
                    assert act==0;st=out.contents;st.tag=self.g;st.id=self.id;st.armed=1;st.phase=3;st.cpu_words=st.host_words=282;return 0
                @LIVE
                def live(_,gp,rp):return int(self.enabled and bytes(gp.contents)==bytes(self.g) and bytes(rp.contents)==bytes(rr))
                @LIFE
                def life(_,out):
                    v=self.w.op(9)[0];withdrawn=(v>>3)&1
                    out[0]=Lifetime(self.generation,(v>>1)&1,(v>>2)&1,withdrawn,((v>>4)&1)&withdrawn&int(self.fault!='not-fresh'));return 0
                self.io=Io(None,read,write,code);self.transport=Transport(None,step,live);self.life=LifeIo(None,life)
                self.c=factory(C.byref(self.io),C.byref(self.transport),C.byref(self.life),C.byref(self.g),C.byref(rr),self.epoch,1,128)
                if fresh:assert self.c;self.p=Provider();assert l.atlas_office_open_witness_client_provider(self.c,C.byref(self.p))==0
                else:assert not self.c
            def active(self):self.enabled=True;self.w.op(5,15)
            def withdraw(self):self.enabled=False;self.w.op(5,1);self.w.op(7,20)
            def observe(self,want=True):
                o=Observed();C.memset(C.byref(o),0xa5,C.sizeof(o));before=bytes(o);res=self.p.observe(self.p.context,C.byref(o));assert (res==0)==want
                if want:assert bytes(o.ingress)==bytes(self.g) and o.transport_epoch==self.epoch and o.profile==1
                else:assert bytes(o)==before
            def rebind(self,g,epoch,want=True):
                res=l.atlas_office_open_witness_client_rebind(self.c,C.byref(g),C.byref(rr),epoch);assert (res==0)==want,(res,epoch)
                if want:self.g=g;self.epoch=epoch;self.id+=1;self.w.set_context(g,self.id);self.w.op(8,epoch,epoch);self.w.role(1,self.id)
            def close(self):
                if self.c:l.atlas_office_open_witness_client_destroy(self.c)
                self.w.close()
        c=Case()
        try:
            c.active();c.observe();c.rebind(Ingress(BOOT,LEASE+1,8),8,False);c.withdraw()
            c.rebind(Ingress(BOOT,LEASE,8),8,False);c.rebind(Ingress(BOOT,LEASE+1,8),7,False);c.rebind(Ingress(BOOT+1,LEASE+1,8),8,False)
            c.rebind(Ingress(BOOT,LEASE+1,8),8);c.active();c.observe();assert c.queries==[1,2]
            c.withdraw();c.rebind(Ingress(BOOT,LEASE+2,9),9);c.active();c.observe();assert c.queries==[1,2,3]
            c.withdraw();c.generation+=1;c.rebind(Ingress(BOOT,LEASE+3,9),10,False);c.generation-=1;c.rebind(Ingress(BOOT,LEASE+3,9),10,False)
            n=len(c.queries);c.observe(False);assert len(c.queries)==n
        finally:c.close()
        c=Case(False);c.close();print('PASS managed actual witness lifetime: three lease/epoch queries keep nonces 1,2,3; active, stale lease/epoch/boot, reset drift and nonfresh creation refused')
if __name__=='__main__':main()
