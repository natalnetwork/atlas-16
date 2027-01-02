"""Actual AOW3 window + unrelated-clock CDC + C provider fault matrix.
Independent AFSB status/ROM/receipt/grant are fixture inputs here.
"""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,rcp,GenerationStore,build_image
from test_atlas_file_supervisor import Transport,STEP,LIVE
from test_atlas_office_open_wire import Observed,Provider
from test_atlas_native_office_link_rtl import Io,READ,WRITE,CODE_PROOF,P
from test_atlas_native_doc_witness_client import Window as BaseWindow
ROM='07d551942327dc7a998f78cbc0df73733c4eaf343799f13027c44e70c3d4b57a'
TOTALS=(260,286,298)
CRC=0xaf841d5e
class Window(BaseWindow):
    def role(self,scope,id,profile=1,version=7,mode=1,bank=0,off=0,session=6,exclusive=None,draining_scrubbed=False):
        total=TOTALS[profile-1];state=3 if scope in (1,2) else 0;cap=scope==1
        if exclusive is None:exclusive=scope in (1,2,4)
        count=min(60,total-off) if cap else 0;off=off if cap else total
        scrub=scope==3 or (scope==4 and draining_scrubbed)
        current=1-bank if scrub else bank
        receiving=scope in (1,2) or (scope==4 and not scrub)
        a=scope+(state<<3)+(receiving<<6)+(int(not cap)<<7)+(int(exclusive)<<8)+(scrub<<9)+((mode+4*bank+8*current)<<16)+(profile<<24)+(session<<32)+(session<<48)
        b=version+((id if scope==3 else 0)<<32);c=total+(off<<16)+(count<<32)
        self.op(4,a,b,c,id+((0 if cap else CRC)<<32));return state

def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--source',type=Path);p.add_argument('--hot-fixture',action='store_true');p.add_argument('--aon1-fixture',action='store_true');a=p.parse_args();assert not(a.hot_fixture and a.aon1_fixture)
    from atlas_native_office_open_actor_link import PIN as AON_PIN
    expected_rom=AON_PIN if a.aon1_fixture else '8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02' if a.hot_fixture else ROM
    iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/'Software/tools';so=d/'client.so';source=a.source or src/'atlas_native_office_open_witness_client.c'
        subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror','-pedantic','-std=c11','-shared','-fPIC','-I',str(src),str(source),str(src/'atlas_document_capture.c'),'-lcrypto','-o',str(so)],check=True)
        l=C.CDLL(str(so));factory=getattr(l,'atlas_office_open_witness_client_create_hot_fixture' if a.hot_fixture else 'atlas_office_open_witness_client_create_aon1_fixture' if a.aon1_fixture else 'atlas_office_open_witness_client_create');factory.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];factory.restype=P
        l.atlas_office_open_witness_client_provider.argtypes=[P,C.POINTER(Provider)];l.atlas_office_open_witness_client_provider.restype=C.c_int;l.atlas_office_open_witness_client_destroy.argtypes=[P]
        exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_native_office_open_witness_window_cosim','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_office_open_witness_cdc.sv','atlas_native_office_open_witness_window.sv','tb_atlas_native_office_open_witness_window_cosim.sv')]],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
        store=GenerationStore.initialize(d/'store',build_image({'OLD.TXT':b'a'}));receipt=rcp(store.read().receipt);g=Ingress(BOOT,LEASE,8);checks=0
        class Case:
            def __init__(self,fault=None,profile=1):
                self.w=Window(cmd);self.id=9;self.state=self.w.role(1,self.id,profile);self.w.set_context(g,self.id);self.fault=fault;self.profile=profile;self.rds=[];self.wrs=[];self.codes=0;self.snaps=0;self.lives=0
                mutations={'wire-owner':(266,16,9),'wire-epoch':(202,32,8),'wire-version':(170,32,0),'wire-exclusive':(68,1,0),'wire-id':(234,32,99),'wire-state':(32,3,0),'wire-scope':(167,3,7),'wire-profile':(151,8,4),'wire-count':(71,16,61),'wire-offset':(87,16,1),'wire-total':(103,16,298),'wire-session':(135,16,0),'wire-freeze':(119,16,32768),'wire-flags':(159,8,3),'wire-delivery':(35,32,1),'wire-crc':(0,32,1),'wire-new-bank':(162,1,1),'wire-verified':(69,1,1),'wire-receiving':(70,1,0)}

                @READ
                def read(_,off,out):
                    self.rds.append(off)
                    if self.fault=='read-fail' and off==7:return -1
                    value=self.w.op(0,off)[0]
                    if self.fault=='nonce' and off==3:value^=1
                    if self.fault=='torn' and off==7 and self.rds.count(off)==2:value^=1
                    if self.fault=='reserved' and off==16:value|=1<<31
                    if 4<=off<=16:
                        bit=32*(off-4)
                        def field(first,n,v):
                            nonlocal value
                            for i in range(first,first+n):
                                if bit<=i<bit+32:value=(value&~(1<<(i-bit)))|(((v>>(i-first))&1)<<(i-bit))
                        if self.fault in mutations:field(*mutations[self.fault])
                        if self.fault=='fake-delivery':
                            for f in ((32,3,0),(35,32,self.id),(67,4,5),(71,16,0),(87,16,TOTALS[profile-1]),(167,3,3),(159,8,9)):field(*f)
                    if self.fault=='capability' and off==0:value^=1
                    if self.fault=='drop-grant' and off==8 and self.rds.count(off)==1:self.w.op(5,13)
                    if self.fault=='drop-shape' and off==8 and self.rds.count(off)==1:self.w.role(0,self.id,self.profile)
                    if self.fault=='drop-epoch' and off==8 and self.rds.count(off)==1:self.w.op(8,8,7)
                    out[0]=value;return 0
                @WRITE
                def write(_,off,value):
                    self.wrs.append((off,value));self.w.op(1,off,value)
                    return -1 if (self.fault=='lost-go' and off==2) or (self.fault=='lost-ack' and off==17) else 0
                @CODE_PROOF
                def code(_,rom,prof,epoch):
                    self.codes+=1
                    # A qualified source for the *other* exact ROM can
                    # never be used with this factory.
                    if self.fault=='wrong-pin':
                        wrong=ROM if a.hot_fixture or a.aon1_fixture else '8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02'
                        return int(bytes(rom[:32]).hex()==wrong and prof==profile and epoch==7)
                    assert bytes(rom[:32]).hex()==expected_rom and prof==profile and epoch==7
                    return int(self.fault!='code' and not(self.fault=='post-code' and self.codes>1))
                @STEP
                def step(_,act,gp,id,word,out):
                    assert act==0;self.snaps+=1;st=out.contents;st.tag=Ingress(g.boot,g.lease,g.owner)
                    st.id=self.id+(1 if self.fault=='post-id' and self.snaps>1 else 0);st.armed=1;st.phase=self.state
                    st.cpu_words=st.host_words=282 if self.state==3 else 0
                    if self.fault=='bad-count':st.host_words=281
                    return 0
                @LIVE
                def live(_,gp,rp):
                    self.lives+=1;return int(bytes(gp.contents)==bytes(g) and bytes(rp.contents)==bytes(receipt) and not(self.fault=='post-live' and self.lives>1))
                self.io=Io(None,read,write,code);self.transport=Transport(None,step,live)
                self.client=factory(C.byref(self.io),C.byref(self.transport),C.byref(g),C.byref(receipt),7,profile,256);assert self.client
                self.provider=Provider();assert l.atlas_office_open_witness_client_provider(self.client,C.byref(self.provider))==0
                self.fault_names=tuple(mutations)
            def set_role(self,scope,id,**kw):
                self.id=id;self.w.set_context(g,id);self.state=self.w.role(scope,id,self.profile,**kw)
            def observe(self,want,scope=0,version=7,mode=1,bank=0,off=0):
                nonlocal checks
                x=Observed();C.memset(C.byref(x),0x5a,C.sizeof(x));before=bytes(x)
                got=self.provider.observe(self.provider.context,C.byref(x));assert (got==0)==want,(self.fault,got,self.rds,self.wrs)
                if want:
                    total=TOTALS[self.profile-1];assert bytes(x.ingress)==bytes(g) and bytes(x.receipt)==bytes(receipt) and bytes(x.rom).hex()==expected_rom
                    assert (x.scope,x.version,x.mode,x.old_bank,x.total,x.profile,x.transport_epoch,x.session,x.freeze_epoch)==(scope,version,mode,bank,total,self.profile,7,6,6)
                    assert (x.receiving,x.crc_verified,x.scrubbed,x.candidate_crc)==(int(scope in (1,2,4) and not x.scrubbed),int(scope!=1),int(scope==3 or (scope==4 and x.current_bank!=x.old_bank)),0 if scope==1 else CRC)
                    assert (x.offset,x.count)==((off,min(60,total-off)) if scope==1 else (total,0))
                else:assert bytes(x)==before
                checks+=1
            def close(self):l.atlas_office_open_witness_client_destroy(self.client);self.w.close()
        for profile in range(1,4):
            c=Case(profile=profile);fault_names=c.fault_names
            try:
                c.observe(True,1);c.set_role(2,10);c.observe(True,2);c.set_role(4,10);c.observe(True,4)
                c.set_role(4,10,draining_scrubbed=True);c.observe(True,4);c.set_role(3,10);c.observe(True,3)
                c.set_role(1,11,version=8,mode=2,bank=1,off=240);c.observe(True,1,8,2,1,240)
                assert [v for off,v in c.wrs if off==2]==[v for off,v in c.wrs if off==17]==list(range(1,7))
            finally:c.close()
        faults=fault_names+('read-fail','nonce','torn','reserved','fake-delivery','capability','drop-grant','drop-shape','drop-epoch','lost-go','lost-ack','code','post-code','post-id','bad-count','post-live','wrong-pin')
        for f in faults:
            c=Case(f)
            try:
                c.observe(False);r=len(c.rds);w=len(c.wrs);
                if f=='wrong-pin':assert not c.wrs
                c.observe(False);assert (len(c.rds),len(c.wrs))==(r,w),(f,'poisoned client retried')
            finally:c.close()
        print('PASS',checks,'actual coherent Office witness observations,',len(faults),'fault classes fail closed and no retry')
if __name__=='__main__':main()
