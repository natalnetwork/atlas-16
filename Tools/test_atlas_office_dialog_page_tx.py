"""Actual ADP1 dual-clock window + HPS C producer + exact native read stream."""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_dialog_page import oracle,make_page_fixture
from test_atlas_native_office_intent_client import Notice
from test_atlas_file_rpc import Rcp
ROOT=Path(__file__).resolve().parents[1]
PIN='5d9c06950d2925f4e0c60cf64686fc40ec0476f1d55893aa08455a0d1a2dea3d'
P=C.c_void_p;READ=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.POINTER(C.c_uint32));WRITE=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.c_uint32)
class Context(C.Structure):
    _fields_=[('boot',C.c_uint64),('generation',C.c_uint64),('serial',C.c_uint32),('ticket',C.c_uint32),('owner',C.c_uint16),('keyseq',C.c_uint16),('first',C.c_uint16)]+[(k,C.c_uint8)for k in ('profile','mode','bank','save','rows','live','host_drained','cpu_drained','host_fresh','cpu_fresh','published')]+[('page_sha256',C.c_uint8*32)]
OBS=C.CFUNCTYPE(C.c_int,P,C.POINTER(C.c_uint8),C.POINTER(Context))
class Io(C.Structure):_fields_=[('context',P),('read32',READ),('write32',WRITE),('observe',OBS)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument("--aon1-fixture",action="store_true");a=p.parse_args()
 from atlas_native_office_open_actor_link import PIN as AON_PIN
 expected_pin=AON_PIN if a.aon1_fixture else PIN
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools'
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);so=d/'tx.so';exe=d/'rtl';top='tb_atlas_office_dialog_page_window_cosim'
    assert (src/'atlas_office_dialog_page_tx.c').is_file(),'protected HPS page producer missing'
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(src/'atlas_office_dialog_page_tx.c'),'-lcrypto','-o',str(so)],check=True)
    l=C.CDLL(str(so));factory=getattr(l,"atlas_office_dialog_page_tx_create_aon1_fixture" if a.aon1_fixture else "atlas_office_dialog_page_tx_create");factory.argtypes=[C.POINTER(Io),C.c_uint];factory.restype=P;other=getattr(l,"atlas_office_dialog_page_tx_create" if a.aon1_fixture else "atlas_office_dialog_page_tx_create_aon1_fixture");other.argtypes=factory.argtypes;other.restype=P
    l.atlas_office_dialog_page_tx_send.argtypes=[P,P,C.c_size_t];l.atlas_office_dialog_page_tx_send.restype=C.c_int
    l.atlas_office_dialog_page_tx_destroy.argtypes=[P]
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,'-o',str(exe),*[str(hw/f)for f in ('atlas_ne2000_cdc_mailbox.sv','atlas_office_dialog_page_stage.sv','atlas_office_dialog_page_cdc.sv','atlas_office_dialog_page_window.sv',top+'.sv')]],check=True)
    cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];checks=0
    class Case:
        def __init__(self,profile=1,empty=False,first=0,actual=False):
            self.w=Window(cmd);self.fault=None;self.writes=[];self.reads=[];self.proofs=0;self.lastcmd=0;self.reply_reads=0
            self.set_page(profile,1,1,empty,first,actual)
            @READ
            def read(_,i,out):
                self.reads.append(i)
                if self.fault=='read-loss' and i==5:return -1
                v=self.w.op(0,i)[0]
                if self.fault=='nonce' and i==4:v^=1
                if i==5:
                    self.reply_reads+=1
                    if self.fault=='torn' and self.reply_reads==2:v^=1<<16
                    if self.fault=='reserved':v|=1<<15
                    if self.fault=='bad-readback' and (self.lastcmd&7)==3:v^=1<<16
                    if (self.lastcmd&7)==3 and (self.lastcmd>>8)&127==2:
                        if self.fault=='drop-host':self.w.op(5,13)
                        if self.fault=='drop-cpu':self.w.op(5,11)
                out[0]=v;return 0
            @WRITE
            def write(_,i,v):
                self.writes.append((i,v));self.w.op(1,i,v)
                if i==2:
                    self.lastcmd=v;self.reply_reads=0
                    if self.fault=='input-mutation' and (v&7)==2:C.memset(C.addressof(self.input_copy),0,208)
                return -1 if (self.fault,i) in (('lost-stage',2),('lost-go',3),('lost-ack',6)) else 0
            @OBS
            def observe(_,rom,out):
                if bytes(rom[:32]).hex()!=expected_pin:return -1
                self.proofs+=1
                if self.fault=='code':return -1
                bits=self.w.op(9)[0];x=out.contents
                x.boot=77;x.generation=88;x.serial=self.serial;x.ticket=self.ticket;x.owner=8;x.keyseq=9;x.profile=self.profile;x.mode=2;x.bank=1;x.save=0;x.first=self.first;x.rows=self.rows;x.live=1
                x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;x.published=(bits>>7)&1
                x.page_sha256[:]=hashlib.sha256(self.page).digest()
                if self.fault=='digest':x.page_sha256[0]^=1
                if self.fault=='post-proof' and x.published:x.published=0
                if self.fault=='generation-drift' and x.published:x.generation+=1
                return 0
            self.io=Io(None,read,write,observe);before=(len(self.reads),len(self.writes));assert not other(C.byref(self.io),256) and before==(len(self.reads),len(self.writes));self.c=factory(C.byref(self.io),256);assert self.c
        def set_page(self,profile,serial,ticket,empty=False,first=0,actual=False):
            self.profile=profile;self.serial=serial;self.ticket=ticket;self.first=first;self.rows=0 if empty else 4
            ext='.ASH' if profile==1 else '.ADB';files={} if empty else {f'F{i:03}'+ext:b'a' for i in range(first+4)}
            n=Notice(77,88,serial,8,9,profile,2,1,0)
            if actual:self.page=make_page_fixture(n,files,first)
            else:
                r=Rcp();r.generation=7;r.sectors=72;r.digest[:]=bytes(range(32));self.page=oracle(r,n,files,first)
            packed=8+(profile<<16)+(2<<24)+(1<<32)+(self.rows<<34)+(first<<37)
            self.w.op(2,serial,ticket,packed,9);self.w.op(3,serial,ticket,packed,9)
        def send(self,want=0,raw=None):
            nonlocal checks
            raw=self.page if raw is None else raw;self.input_copy=C.create_string_buffer(raw,len(raw))
            got=l.atlas_office_dialog_page_tx_send(self.c,self.input_copy,len(raw));assert got==want,(self.fault,got,want,len(self.writes),self.reads[-10:]);checks+=1
        def consume(self):
            words=struct.unpack('<104H',self.page)
            assert tuple(self.w.op(10,i)[0]for i in range(104))==words
            assert self.w.op(9)[0]&64;self.w.op(11);assert self.w.op(9)[0]&3==3
        def close(self):l.atlas_office_dialog_page_tx_destroy(self.c);self.w.close()
    for profile in (1,2,3):
        c=Case(profile,actual=True)
        try:
            c.send();c.consume();c.set_page(profile,2,2,empty=profile==2,first=0 if profile==2 else 252);c.send();c.consume()
            assert [v for i,v in c.writes if i==3]==[v for i,v in c.writes if i==6]==list(range(1,421))
        finally:c.close()
    for f in ('bad-input','digest'):
        c=Case()
        try:
            c.fault='digest' if f=='digest' else None
            b=bytearray(c.page);b[36]^=1
            c.send(-2,bytes(b) if f=='bad-input' else None);assert not c.writes
            c.fault=None;c.send();c.consume()
        finally:c.close()
    # Structural invalidity with a matching independently supplied SHA
    # and repaired checksum, not merely a digest mismatch.
    for at,value in ((0,0),(2,99),(5,2),(10,257),(11,1),(12,3),(33,1),(34,1),(36,46),(42,66),(52,65)):
        c=Case()
        try:
            old=c.page;w=list(struct.unpack('<104H',old));w[at]=value;w[35]=0;w[35]=(-sum(w))&65535;c.page=struct.pack('<104H',*w)
            c.send(-2);assert not c.writes;c.page=old;c.send();c.consume()
        finally:c.close()
    c=Case()
    try:c.fault='input-mutation';c.send();assert bytes(c.input_copy.raw)==bytes(208);c.consume()
    finally:c.close()
    bad_bus=('go-no-cmd','partial-cmd','reserved-cmd','unknown-register','double-cmd','context-loss','access-loss')
    for f in bad_bus:
        c=Case()
        try:
            if f=='go-no-cmd':c.w.op(1,3,1)
            elif f=='partial-cmd':c.w.op(8,2,1,7)
            elif f=='reserved-cmd':c.w.op(1,2,0x8001)
            elif f=='unknown-register':c.w.op(1,7,1)
            else:
                c.w.op(1,2,1)
                if f=='double-cmd':c.w.op(1,2,1)
                elif f=='context-loss':c.w.op(2,2,2,8+(1<<16)+(2<<24)+(1<<32)+(4<<34),9)
                else:c.w.op(5,14);c.w.op(5,15)
            c.w.op(7,20);assert c.w.op(0,1)[0]&16 and c.w.op(0,5)[0]==0,f
        finally:c.close()
    faults=('lost-stage','lost-go','lost-ack','read-loss','nonce','torn','reserved','bad-readback','drop-host','drop-cpu','code','post-proof','generation-drift')
    for f in faults:
        c=Case()
        try:
            c.fault=f;c.send(-1);before=(len(c.reads),len(c.writes),c.proofs);c.fault=None;c.send(-1);assert before==(len(c.reads),len(c.writes),c.proofs)
            if f not in ('post-proof','generation-drift'):assert not any(i==2 and v&7==4 for i,v in c.writes),f
        finally:c.close()
    print('PASS',checks,'ADP1 C producer checks;',len(faults),'fault classes,',len(bad_bus),'malformed bus sequences, actual FPGA-clock RAM data and repeat')
if __name__=='__main__':main()
