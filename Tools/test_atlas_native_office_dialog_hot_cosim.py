"""Ordinary actual CPU key -> AOI1 C -> guarded catalog -> ADP1 C/CDC ->
exact retired metadata/claim -> native capture -> existing GUI parser.
The initial GUI application is a checked functional-model RAM fixture;
all subsequent CPU instructions are actual synchronous RTL.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_dialog_hot_link import build
from test_atlas_native_office_dialog_hot import params,PIN
from test_atlas_native_office_link import gui_cpu
from atlas_native_office_identity import expected_image
from atlas_graphics_font import import_font
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_dialog_page import make_page_fixture
from test_atlas_native_office_intent_client import Notice,Context as NC,Io as NI,OBS as NO,READ as NR,WRITE as NW,P
from test_atlas_office_dialog_page_tx import Context as PC,Io as PI,OBS as PO,READ as PR,WRITE as PW
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 _,n=build(a.font);raw=n[0];labels=n[2];assert hashlib.sha256(raw).hexdigest()==PIN
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools';top='tb_atlas_native_office_dialog_hot_cosim'
 q=params(labels);q['HOT_STOP']=q.pop('STOP_PC')
 q.update({k:labels['ADPC_'+v][1]for k,v in (('ENTRY','ENTRY'),('ZERO_PC','ZERO'),('INDEX_PC','INDEX'),('DATA_PC','DATA'),('STORE_PC','STORE'),('READBACK_PC','READBACK'),('ACK_PC','ACK'),('EXIT_PC','EXIT'),('STOP_PC','STOP'))})
 q.update({k:labels['ADP_'+k][1]for k in ('GUI_ENTRY','GUI_DRAW','GUI_TRAP','GUI_DENIED')})
 font=import_font(a.font,size=14,codepoints=range(32,127))
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);so=d/'client.so';exe=d/'rtl';(d/'rom').write_text(''.join(f'{v:04x}\n'for v in struct.unpack('<90112H',raw)))
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(src/'atlas_native_office_intent_client.c'),str(src/'atlas_office_dialog_page_tx.c'),'-lcrypto','-o',str(so)],check=True)
    l=C.CDLL(str(so))
    for base,kind in (('atlas_office_intent_client',NI),('atlas_office_dialog_page_tx',PI)):
      for suffix in ('_create','_create_hot_fixture'):
        fn=getattr(l,base+suffix);fn.argtypes=[C.POINTER(kind),C.c_uint];fn.restype=P
      getattr(l,base+'_destroy').argtypes=[P]
    l.atlas_office_intent_client_query.argtypes=[P,C.c_uint32,C.POINTER(Notice)];l.atlas_office_intent_client_query.restype=C.c_int
    l.atlas_office_dialog_page_tx_send.argtypes=[P,P,C.c_size_t];l.atlas_office_dialog_page_tx_send.restype=C.c_int
    totals=0;cases=0
    for h,c,vectors in ((7,5,((0,1,0,4),(0,2,1,4),(0,3,0,0),(1,1,0,4),(2,2,1,4),(3,3,1,4))),
                        (3,11,((0,1,0,4),(2,2,1,4))),(11,3,((0,3,0,0),(3,1,0,4)))):
      subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in dict(q,H=h,C=c).items()],'-o',str(exe),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_native_office_intent_scope.sv','atlas_native_office_intent_cdc.sv','atlas_native_office_intent_window.sv','atlas_ne2000_cdc_mailbox.sv','atlas_office_dialog_page_stage.sv','atlas_office_dialog_page_cdc.sv','atlas_office_dialog_page_window.sv','atlas_office_dialog_page_cpu_window.sv','atlas_office_dialog_hot_scope.sv',top+'.sv')]],check=True)
      for scenario,profile,save,rows in vectors:
        img=expected_image(('sheet','db','db2')[profile-1]);m,_=gui_cpu(img,raw,labels,font,profile)
        for k in (3521,3527,3528,3529,3254,3341):m.ram[k]=0
        assert m.sel==0 and not any(m.ram[3616:3732]) and not any(m.ram[3523:3527])
        expected_notice=Notice(77,88,1,m.ram[3610],(m.ram[24]+1)&65535,profile,2,m.ram[2806],save)
        ext='.ASH' if profile==1 else '.ADB';files={f'F{i:03}'+ext:b'a'for i in range(rows)}
        page=make_page_fixture(expected_notice,files)
        (d/'fixture').write_text(f'{scenario} {profile} {save} 0 {rows} 0\n'+' '.join(f'{v:04x}'for v in m.ram)+'\n'+' '.join(f'{v:04x}'for v in struct.unpack('<104H',page))+'\n')
        w=Window([str(iv/'bin/vvp'),'-M',str(libs),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}'])
        nwrites=[];pwrites=[];seq=0;nc=None;pc=None
        @NR
        def nr(_,i,out):out[0]=w.op(2,i)[0];return 0
        @NW
        def nw(_,i,v):nwrites.append((i,v));w.op(3,i,v);return 0
        @NO
        def no(_,pin,out):
            if bytes(pin[:32]).hex()!=PIN:return -1
            bits=w.op(8)[0];x=out.contents;x.boot=77;x.generation=88;x.owner=expected_notice.owner;x.profile=profile;x.mode=2;x.bank=expected_notice.bank;x.live=1
            x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;return 0
        ni=NI(None,nr,nw,no)
        @PR
        def pr(_,i,out):out[0]=w.op(0,i)[0];return 0
        @PW
        def pw(_,i,v):
            pwrites.append((i,v));w.op(1,i,v)
            return -1 if scenario==3 and i==6 and sum(1 for j,_ in pwrites if j==6)==7 else 0
        @PO
        def po(_,pin,out):
            if bytes(pin[:32]).hex()!=PIN:return -1
            bits=w.op(9)[0];x=out.contents;x.boot=notice.boot;x.generation=notice.generation;x.owner=notice.owner;x.serial=notice.serial;x.ticket=1;x.keyseq=notice.key_sequence;x.first=0;x.profile=notice.profile;x.mode=notice.mode;x.bank=notice.bank;x.save=notice.save;x.rows=rows;x.live=1
            x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;x.published=(bits>>7)&1;x.page_sha256[:]=hashlib.sha256(page).digest()
            return 0
        pi=PI(None,pr,pw,po)
        try:
            assert not l.atlas_office_intent_client_create(C.byref(ni),256)
            nc=l.atlas_office_intent_client_create_hot_fixture(C.byref(ni),256);assert nc
            seq=w.op(10)[0];assert seq==expected_notice.key_sequence
            notice=Notice();assert l.atlas_office_intent_client_query(nc,0,C.byref(notice))==1
            assert (notice.boot,notice.generation,notice.serial,notice.owner,notice.key_sequence,notice.profile,notice.mode,notice.bank,notice.save)==(expected_notice.boot,expected_notice.generation,expected_notice.serial,expected_notice.owner,expected_notice.key_sequence,profile,2,expected_notice.bank,save)
            assert [v for i,v in nwrites if i==2]==[v for i,v in nwrites if i==12]==[1]
            assert make_page_fixture(notice,files)==page
            if scenario==1:w.op(16)
            else:
                packed=notice.owner+(profile<<16)+(2<<24)+(notice.bank<<32)+(save<<33)+(rows<<34)
                w.op(14,notice.serial,1,packed,notice.key_sequence)
                assert not l.atlas_office_dialog_page_tx_create(C.byref(pi),256)
                assert not l.atlas_office_dialog_page_tx_create_capture_fixture(C.byref(pi),256)
                pc=l.atlas_office_dialog_page_tx_create_hot_fixture(C.byref(pi),256);assert pc
                buf=C.create_string_buffer(page,len(page));result=l.atlas_office_dialog_page_tx_send(pc,buf,len(page))
                assert result==(-1 if scenario==3 else 0),(scenario,result,len(pwrites))
                if scenario==3:
                    assert sum(1 for i,v in pwrites if i==6)==7;w.op(16)
                else:assert [v for i,v in pwrites if i==3]==[v for i,v in pwrites if i==6]==list(range(1,211))
            result=w.op(15)[0];counts=tuple((result>>i)&255 for i in (16,8,0))
            if scenario==0:assert result>>30==3 and counts==(104,104,104);w.op(11)
            else:assert result>>30==0
            checks=w.op(12)[0];totals+=checks;cases+=1
            print(f'H/C={h}/{c} scenario={scenario} app={profile} notice seq={seq} stores/reads/acks={counts} checks={checks}',flush=True)
        finally:
            if pc:l.atlas_office_dialog_page_tx_destroy(pc)
            if nc:l.atlas_office_intent_client_destroy(nc)
            w.close()
    print('PASS actual normal key -> AOI1 C -> ADP1 C -> native GUI parser',cases,'cases',totals,'RTL checks ROM',PIN)
if __name__=='__main__':main()
