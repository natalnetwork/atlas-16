"""Actual HPS C producer -> dual-clock MMIO -> CPU stage -> native ROM.

The source-only observer verifies loaded ROM via all 90,112 readbacks in
the RTL fixture. The expected digest and notice are independent fixture
inputs; no guest page or grants are preseeded.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_dialog_capture_link import build
from test_atlas_office_dialog_page_tx import Context,Io,OBS,READ,WRITE,P
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_dialog_page import make_page_fixture,oracle
from test_atlas_native_office_intent_client import Notice
from test_atlas_file_rpc import Rcp
ROOT=Path(__file__).resolve().parents[1]
PIN='887d70afbd652fa51c363da0d0e43f80e9388a3bd39dff85f89c8474347d1ffd'
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 _,n=build(a.font);raw=n[0];labels=n[2];assert hashlib.sha256(raw).hexdigest()==PIN
 rom=struct.unpack('<90112H',raw);iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools';top='tb_atlas_native_office_dialog_capture_cosim'
 params={k:labels['ADPC_'+l][1] for k,l in (('ENTRY','ENTRY'),('ZERO_PC','ZERO'),('INDEX_PC','INDEX'),('DATA_PC','DATA'),('STORE_PC','STORE'),('READBACK_PC','READBACK'),('ACK_PC','ACK'),('EXIT_PC','EXIT'),('STOP_PC','STOP'))}
 params.update({k:labels['ADP_'+k][1] for k in ('GUI_ENTRY','GUI_DRAW','GUI_TRAP','GUI_DENIED')})
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);so=d/'tx.so';exe=d/'rtl';(d/'rom').write_text(''.join(f'{v:04x}\n'for v in rom))
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(src/'atlas_office_dialog_page_tx.c'),'-lcrypto','-o',str(so)],check=True)
    l=C.CDLL(str(so))
    for name in ('atlas_office_dialog_page_tx_create','atlas_office_dialog_page_tx_create_capture_fixture'):
        f=getattr(l,name);f.argtypes=[C.POINTER(Io),C.c_uint];f.restype=P
    l.atlas_office_dialog_page_tx_send.argtypes=[P,P,C.c_size_t];l.atlas_office_dialog_page_tx_send.restype=C.c_int
    l.atlas_office_dialog_page_tx_destroy.argtypes=[P]
    totals=0;cases=0
    for h,c in ((7,5),(3,11),(11,3)):
      subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in dict(params,H=h,C=c).items()],'-o',str(exe),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_ne2000_cdc_mailbox.sv','atlas_office_dialog_page_stage.sv','atlas_office_dialog_page_cdc.sv','atlas_office_dialog_page_window.sv','atlas_office_dialog_page_cpu_window.sv',top+'.sv')]],check=True)
      vectors=((0,1,0,0,4),(0,2,1,252,4),(0,3,0,0,0),(0,3,1,0,1),(1,1,0,0,4),(2,1,0,0,4),(3,1,0,0,4),(4,1,0,0,4),(5,1,0,0,4)) if (h,c)==(7,5) else ((0,1,0,0,4),(2,1,0,0,4))
      for scenario,profile,save,first,rows in vectors:
        notice=Notice(77,88,1,8,9,profile,2,1,save)
        ext='.ASH' if profile==1 else '.ADB';files={f'F{i:03}'+ext:b'a' for i in range(first+rows)}
        if scenario==0 and first==0 and rows:page=make_page_fixture(notice,files,first)
        else:
            receipt=Rcp();receipt.generation=7;receipt.sectors=72;receipt.digest[:]=bytes(range(32));page=oracle(receipt,notice,files,first)
        (d/'fixture').write_text(f'{scenario} {profile} {save} {first} {rows}\n'+' '.join(f'{w:04x}'for w in struct.unpack('<104H',page))+'\n')
        w=Window([str(iv/'bin/vvp'),'-M',str(libs),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}'])
        writes=[];observed=[]
        @READ
        def read(_,i,out):out[0]=w.op(0,i)[0];return 0
        @WRITE
        def write(_,i,v):writes.append((i,v));w.op(1,i,v);return 0
        @OBS
        def obs(_,pin,out):
            digest=bytes(pin[:32]).hex();observed.append(digest)
            if digest!=PIN:return -1
            bits=w.op(9)[0];x=out.contents;x.boot=77;x.generation=88;x.serial=1;x.ticket=1;x.owner=8;x.keyseq=9;x.first=first;x.profile=profile;x.mode=2;x.bank=1;x.save=save;x.rows=rows;x.live=1
            x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;x.published=(bits>>7)&1;x.page_sha256[:]=hashlib.sha256(page).digest()
            return 0
        io=Io(None,read,write,obs);client=None
        try:
            assert not l.atlas_office_dialog_page_tx_create(C.byref(io),256) and not writes
            client=l.atlas_office_dialog_page_tx_create_capture_fixture(C.byref(io),256);assert client
            if scenario!=4:
                buf=C.create_string_buffer(page,len(page));assert l.atlas_office_dialog_page_tx_send(client,buf,len(page))==0
                assert [v for i,v in writes if i==3]==[v for i,v in writes if i==6]==list(range(1,211))
            result=w.op(10)[0];counts=tuple((result>>i)&255 for i in (16,8,0))
            if scenario==0:
                assert result>>30==3 and counts==(104,104,104);w.op(11)
            else:assert result>>30==0
            checks=w.op(12)[0];totals+=checks;cases+=1
            print(f'H/C={h}/{c} scenario={scenario} profile={profile} native stores/reads/acks={counts} checks={checks}',flush=True)
        finally:
            if client:l.atlas_office_dialog_page_tx_destroy(client)
            w.close()
    print(f'PASS C-to-native protected page co-simulation: {cases} cases, {totals} RTL checks; exact ROM {PIN}')
if __name__=='__main__':main()
