"""Actual synchronous CPU, native UI and repeated HPS C dialogs.

The initial app/DDR state is the checked functional model's fixture.
Thereafter the actual CPU executes keyboard, rendering, selection,
native scrub, app restoration and ordinary next key. An independent
SV MMIO/DDR/video fixture realizes native commands. Optional continuous
OPEN uses the same CPU and actual AFSB/AOW3 plus a synthetic cold entry
and grant publication. No board, real GPU timing, canonical map or
physical storage access.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_dialog_hot_link import build
from test_atlas_native_office_dialog_hot import params,PIN
from atlas_native_office_dialog_trace import parameters as gui_params
from test_atlas_native_office_link import gui_cpu
from atlas_native_office_identity import expected_image
from atlas_graphics_font import import_font
from test_atlas_native_office_dialog_render import expected,pixels
from test_atlas_graphics_execute import A,B,SPAN
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_dialog_page import make_page_fixture
from atlas_dialog_guarded_sim_fixture import GuardedChoice,OBS,CHOICE,Result
from atlas_dialog_open_job_sim_fixture import GuardedOpenJob
from test_atlas_office_projection_store import samples
from test_atlas_native_office_result_client import Context as RC,Io as RI,OBS as RO,READ as RR,WRITE as RW
from test_atlas_native_office_intent_client import Notice,Context as NC,Io as NI,OBS as NO,READ as NR,WRITE as NW,P
from test_atlas_office_dialog_page_tx import Context as PC,Io as PI,OBS as PO,READ as PR,WRITE as PW
ROOT=Path(__file__).resolve().parents[1]
def words(path,values):path.write_text(''.join(f'{v:04x}\n'for v in values))
def frame_words(path,data):
 assert len(data)==SPAN*2
 words(path,((data[i]<<8)|data[i+1] for i in range(0,len(data),2)))
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--ratios',default='7:5');p.add_argument('--bind-choice',action='store_true');p.add_argument('--result-cdc',action='store_true');p.add_argument('--open-dumps',nargs=3,type=Path);p.add_argument('--continuous-open',action='store_true');p.add_argument('--aon1',action='store_true');p.add_argument('--offer-cdc',action='store_true');p.add_argument('--offer-window',action='store_true');p.add_argument('--repeat-open',action='store_true');p.add_argument('--wrong-offer',action='store_true');p.add_argument('--profile',type=int,choices=(1,2,3),default=1);a=p.parse_args();assert not a.result_cdc or a.bind_choice;assert not a.open_dumps or a.result_cdc;assert not a.continuous_open or a.open_dumps;assert not a.aon1 or a.continuous_open;assert not a.offer_cdc or a.aon1;assert not a.wrong_offer or a.offer_cdc;assert not a.offer_window or a.offer_cdc;assert not a.repeat_open or (a.offer_window and not a.wrong_offer)
 pin_hex=PIN;factory_suffix='_create_hot_fixture'
 if a.aon1:
    from atlas_native_office_open_actor_link import build as actor_build,PIN as actor_pin
    _,n=actor_build(a.font);pin_hex=actor_pin;factory_suffix='_create_aon1_fixture'
    from test_atlas_protected_direct_launch import Native
    old_read=Native.read;Native.read=lambda self,ad:0 if (ad&32767)==26345 else old_read(self,ad)
 else:_,n=build(a.font)
 raw=n[0];labels=n[2];assert hashlib.sha256(raw).hexdigest()==pin_hex
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools';top='tb_atlas_native_office_dialog_repeat_cosim'
 q=params(labels)
 if a.aon1:
    for key in ('KEY_READ_PC','KEY_STORE_PC','KEY_SEQ_PC'):q[key]+=4
    q.update(AON1=1,OFFER_CDC=int(a.offer_cdc),OFFER_WINDOW=int(a.offer_window),REPEAT_OPEN=int(a.repeat_open),SCHED_PC=labels['KEY_POLL'][1],AOL_READ_PC=labels['AOL_READ'][1],ACTOR_ENTRY_PC=labels['AON_ACTOR_ENTRY_READ'][1],ACTOR_RETURN_PC=labels['AON_ACTOR_RETURN_READ'][1])
 q['HOT_STOP']=q.pop('STOP_PC');q.update({k:labels['ADPC_'+v][1]for k,v in (('ENTRY','ENTRY'),('ZERO_PC','ZERO'),('INDEX_PC','INDEX'),('DATA_PC','DATA'),('STORE_PC','STORE'),('READBACK_PC','READBACK'),('ACK_PC','ACK'),('EXIT_PC','EXIT'),('STOP_PC','STOP'))})
 q.update({k:labels['ADP_'+k][1]for k in ('GUI_ENTRY','GUI_DRAW','GUI_TRAP','GUI_DENIED','GUI_POLL')})
 q.update({k:v for k,v in gui_params(labels,raw).items()if k not in ('ENTRY','TRAP','DENIED')})
 q.update(GUI_SCRUB_WRITE=labels['ADP_GUI_CLEAR'][1]+2,GUI_SCRUB_READ=labels['ADP_GUI_CLEAR'][1]+3,TIMER_VECTOR=labels['TIMER_ISR'][1])
 from atlas_native_office_open_link import addr,SCRATCH,PAGE
 open_params={'O_ENTRY':'OPEN_LINK_ENTRY','O_DONE':'OPEN_LINK_DELIVERED','O_STOP':'OPN_STOP','O_GATE_STOP':'OPEN_LINK_TRAP','O_INNER_ENTRY':'OPN_ENTRY','O_INNER_DONE':'OPN_SUCCESS',
  'O_TX_START':'OPN_TX_BEGIN','O_TX_END':'OPN_TX_END','O_FAIL':'OPN_FAIL','O_ECHO_START':'OPN_ECHO_BEGIN','O_ECHO_END':'OPN_ECHO_END',
  'O_SCRUB_READ':'OPN_SCRUB_WORD','O_SCRUB_END':'OPN_SCRUB_DONE','O_STAGE_READY':'OPN_STAGE_READY','O_STAGE_WRITE':'OPN_STAGE_WRITE','O_CRC_OK':'OPN_CRC_VERIFIED'}
 for k,v in open_params.items():assert labels[v][0]==(None if k in ('O_ENTRY','O_DONE','O_GATE_STOP') else PAGE),(k,labels[v])
 q.update({k:labels[v][1] for k,v in open_params.items()})
 q.update(O_COUNT_ADDR=addr(3834),O_SCRATCH_MASK="98'h%x"%sum(1<<(x-3732) for x in SCRATCH),CONTINUOUS_OPEN=int(a.continuous_open))
 romwords=struct.unpack('<90112H',raw)
 for name,addr in (('CLOSE_OWNER_READ',3620),('CLOSE_BANK_READ',3623)):
    candidates=[i+1 for i in range(labels['ADP_GUI_CONTEXT'][1],labels['ADP_GUI_TRAP'][1]) if romwords[i]==addr and romwords[i+1]==0xf4d0]
    assert len(candidates)==1,(name,candidates)
    q[name]=candidates[0]
 profile=a.profile;font=import_font(a.font,size=14,codepoints=range(32,127));img=expected_image(('sheet','db','db2')[profile-1]);m,_=gui_cpu(img,raw,labels,font,profile)
 for k in (3521,3527,3528,3529,3254,3341):m.ram[k]=0
 assert m.sel==0 and not any(m.ram[3616:3732]) and not any(m.ram[3523:3527]) and m.mode
 boot=1 if a.open_dumps else 77
 ext='.ASH' if profile==1 else '.ADB';names=tuple(chr(65+i)+ext for i in range(4));files={s:b'a' for s in names};rows=len(names)
 if a.open_dumps:
    _,job_image,job_state,job_payload,_=list(samples(a.open_dumps))[profile-1]
    assert job_image==img;files['B'+ext]=job_payload
    if a.repeat_open:
        import atlas_sheet_exchange as sx,atlas_db_exchange as dx
        lines=a.open_dumps[profile-1].read_text().splitlines();lo,hi,n,owner,mode,bank=map(lambda x:int(x,16),lines[0].split())
        first_words=tuple(int(x,16) for x in lines[1].split())[:n]
        assert owner==77 and mode==1 and len(first_words)==len(job_state)//2 and first_words[:70]==(0,)*70
        model=sx.snapshot(img,first_words) if profile==1 else dx.snapshot(img,first_words)
        first_payload=sx.encode_sheet(model) if profile==1 else dx.encode_db(model)
        first_state=struct.pack('<'+'H'*n,*first_words)
        assert first_payload!=job_payload and first_state!=job_state;files['A'+ext]=first_payload
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);so=d/'client.so';exe=d/'rtl';words(d/'rom',struct.unpack('<90112H',raw))
    words(d/'va',(m.writes.get(A+i,0xdead)for i in range(SPAN)));words(d/'vb',(m.writes.get(B+i,0xdead)for i in range(SPAN)))
    words(d/'banks',(v for b in range(208,215)for v in (m.banks[b] if b in m.banks else m.fonts[b])))
    words(d/'tile',(m.tile.get(i,0xffff)for i in range(4096)))
    frame_words(d/'app',pixels(m));frame_words(d/'open0',expected(font,names,0,0));frame_words(d/'open1',expected(font,names,1,0))
    frame_words(d/'save0',expected(font,names,0,1));frame_words(d/'save1',expected(font,names,1,1))
    (d/'fixture').write_text(f'{profile} {rows} {m.sel} {m.front} {m.bank}\n'+' '.join(f'{v:04x}'for v in m.ram)+'\n'+' '.join(f'{v:04x}'for v in m.live)+'\n')
    if a.continuous_open:
        from atlas_app import AppMachine,GUI,TEXT,MODE
        from test_atx3_banked import BankNative,frame_ddr
        from atlas_atx3_banked import assembled,STATE_BANKS,FRAME_BANKS
        import copy
        prior=m
        for round_index,import_state in enumerate((job_state,first_state) if a.repeat_open else (job_state,)):
            active=prior.ram[2806];state_words=struct.unpack('<'+'H'*(len(import_state)//2),import_state);r,lab=assembled()
            oracle=BankNative(r,lab,img);ap=AppMachine(img,GUI)
            oracle.m.banks={b:prior.banks[b][:] for b in STATE_BANKS+FRAME_BANKS}
            oracle.m.ram[2806]=active;oracle.m.banks[STATE_BANKS[active]][:len(state_words)]=state_words
            ap._locals=state_words[:64];ap._memory=state_words[64:];ap._dispatch(GUI,MODE,0)
            oracle.m.ram[2805]=TEXT;oracle.event(MODE,GUI,0,1,ap)
            new_banks={b:(prior.banks[b] if b in (208+active,210+active) else oracle.m.banks[b]) for b in STATE_BANKS+FRAME_BANKS}
            suffix='' if not round_index else '2'
            words(d/('imported'+suffix),(v for b in range(208,215) for v in (new_banks[b] if b in new_banks else prior.banks[b] if b in prior.banks else prior.fonts[b])))
            render=copy.deepcopy(prior);render.banks.update(new_banks);render.ram[2806]=1-active;render.ram[155]=13
            assert frame_ddr(render,1-active)==ap.frame
            for _ in range(50):
                render.poll()
                if render.ram[155]==14:break
            else:raise AssertionError('independent imported redraw timeout')
            frame_words(d/('imported_pixels'+suffix),pixels(render));prior=render
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(src/'atlas_native_office_intent_client.c'),str(src/'atlas_office_dialog_page_tx.c'),str(src/'atlas_native_office_result_client.c'),'-lcrypto','-o',str(so)],check=True)
    l=C.CDLL(str(so))
    for base,kind in (('atlas_office_intent_client',NI),('atlas_office_dialog_page_tx',PI)):
      fn=getattr(l,base+factory_suffix);fn.argtypes=[C.POINTER(kind),C.c_uint];fn.restype=P;getattr(l,base+'_destroy').argtypes=[P]
    l.atlas_office_intent_client_query.argtypes=[P,C.c_uint32,C.POINTER(Notice)];l.atlas_office_intent_client_query.restype=C.c_int
    l.atlas_office_dialog_page_tx_send.argtypes=[P,P,C.c_size_t];l.atlas_office_dialog_page_tx_send.restype=C.c_int
    result_factory=getattr(l,'atlas_office_result_client'+factory_suffix);result_factory.argtypes=[C.POINTER(RI),C.c_uint];result_factory.restype=P
    l.atlas_office_result_client_query.argtypes=[P,C.c_uint32,C.c_uint32,C.POINTER(Result)];l.atlas_office_result_client_query.restype=C.c_int
    l.atlas_office_result_client_destroy.argtypes=[P];l.atlas_office_result_client_destroy.restype=None
    for ratio in a.ratios.split(','):
      h,c=map(int,ratio.split(':'))
      subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in dict(q,H=h,C=c,RESULT_CDC=int(a.result_cdc),BOOT_EPOCH=boot).items()],'-o',str(exe),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_native_office_intent_scope.sv','atlas_native_office_intent_cdc.sv','atlas_native_office_intent_window.sv','atlas_ne2000_cdc_mailbox.sv','atlas_office_dialog_page_stage.sv','atlas_office_dialog_page_cdc.sv','atlas_office_dialog_page_window.sv','atlas_office_dialog_page_cpu_window.sv','atlas_office_dialog_hot_scope.sv','atlas_native_office_dialog_scope.sv','atlas_office_dialog_page_admission.sv','atlas_office_dialog_rearm.sv','atlas_native_office_result_cdc.sv','atlas_native_office_result_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_office_open_scope.sv','atlas_office_open_scheduler.sv','atlas_office_open_offer_cdc.sv','atlas_office_open_offer_window.sv','atlas_native_office_open_witness_cdc.sv','atlas_native_office_open_witness_window.sv','tb_atlas_dialog_video_model.sv',top+'.sv')]],check=True)
      w=Window([str(iv/'bin/vvp'),'-M',str(libs),str(exe),*[f'+{k}={d/k}'for k in ('rom','fixture','va','vb','banks','tile','app','open0','open1','save0','save1')],*([f'+open_expected={d/"imported"}',f'+open_pixels={d/"imported_pixels"}'] if a.continuous_open else []),*(['+wrong_offer'] if a.wrong_offer else []),*([f'+open_expected2={d/"imported2"}',f'+open_pixels2={d/"imported_pixels2"}'] if a.repeat_open else [])])
      nwrites=[];pwrites=[];rwrites=[];nc=pc=guarded=result_client=None;choice_observations=[];notice=Notice();page=b'';session=0;active_expected=m.ram[2806]
      @NR
      def nr(_,i,out):out[0]=w.op(2,i)[0];return 0
      @NW
      def nw(_,i,v):nwrites.append((i,v));w.op(3,i,v);return 0
      @NO
      def no(_,pin,out):
        if bytes(pin[:32]).hex()!=pin_hex:return -1
        bits=w.op(8)[0];x=out.contents;x.boot=boot;x.generation=88;x.owner=m.ram[3610];x.profile=profile;x.mode=2;x.bank=active_expected;x.live=1
        x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;return 0
      ni=NI(None,nr,nw,no)
      @PR
      def pr(_,i,out):out[0]=w.op(0,i)[0];return 0
      @PW
      def pw(_,i,v):pwrites.append((i,v));w.op(1,i,v);return 0
      @PO
      def po(_,pin,out):
        if bytes(pin[:32]).hex()!=pin_hex:return -1
        bits=w.op(9)[0];x=out.contents;x.boot=notice.boot;x.generation=notice.generation;x.owner=notice.owner;x.serial=notice.serial;x.ticket=session;x.keyseq=notice.key_sequence;x.first=0;x.profile=notice.profile;x.mode=notice.mode;x.bank=notice.bank;x.save=notice.save;x.rows=rows;x.live=1
        x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;x.published=(bits>>7)&1;x.page_sha256[:]=hashlib.sha256(page).digest();return 0
      pi=PI(None,pr,pw,po)
      @OBS
      def observed_notice(_,expected,out):
        return l.atlas_office_intent_client_query(nc,expected,out)
      @RR
      def rr(_,i,out):out[0]=w.op(29,i)[0];return 0
      @RW
      def rw(_,i,v):rwrites.append((i,v));w.op(30,i,v);return 0
      @RO
      def ro(_,pin,out):
        if bytes(pin[:32]).hex()!=pin_hex:return -1
        bits=w.op(31)[0];x=out.contents;x.boot=notice.boot;x.generation=notice.generation;x.serial=notice.serial;x.ticket=session
        x.owner=notice.owner;x.profile=notice.profile;x.mode=notice.mode;x.bank=notice.bank;x.save=notice.save;x.live=1
        x.host_drained=bits&1;x.cpu_drained=(bits>>1)&1;x.host_fresh=(bits>>2)&1;x.cpu_fresh=(bits>>3)&1;return 0
      rio=RI(None,rr,rw,ro)
      @CHOICE
      def observed_choice(_,serial,ticket,out):
        nonlocal result_client
        if a.result_cdc:
            if result_client is None:
                result_client=result_factory(C.byref(rio),256)
                if not result_client:return -1
            rc=l.atlas_office_result_client_query(result_client,serial,ticket,out)
            if rc==1:choice_observations.append(tuple(getattr(out.contents,n)for n,_ in Result._fields_))
            return rc
        values=[w.op(27,i)[0] for i in range(9)]
        choice_observations.append(tuple(values))
        if values[:2]!=[serial,ticket]:return -1
        out[0]=Result(*values);return 1
      try:
        nc=getattr(l,'atlas_office_intent_client'+factory_suffix)(C.byref(ni),256);assert nc
        if a.open_dumps:guarded=GuardedOpenJob(d/("guarded-"+ratio.replace(":","-")),files,observed_notice,observed_choice,w,profile,img,job_state,m.ram[3610],iv,continuous=a.continuous_open,aon1=a.aon1,offer_cdc=a.offer_cdc,wrong_offer=a.wrong_offer,offer_window=a.offer_window,repeat_open=a.repeat_open)
        elif a.bind_choice:guarded=GuardedChoice(d/("guarded-"+ratio.replace(":","-")),files,observed_notice,observed_choice)
        for session,save in (((1,0),(2,0)) if a.repeat_open else ((1,0),) if a.continuous_open else ((1,0),(2,1))):
            seq=w.op(10,save)[0];notice=Notice();assert l.atlas_office_intent_client_query(nc,session,C.byref(notice))==1
            assert (notice.serial,notice.key_sequence,notice.profile,notice.save)==(session,seq,profile,save)
            page=guarded.issue(notice,session) if guarded else make_page_fixture(notice,files)
            packed=notice.owner+(profile<<16)+(2<<24)+(notice.bank<<32)+(save<<33)+(rows<<34);w.op(14,notice.serial,session,packed,notice.key_sequence)
            for i,v in enumerate(struct.unpack('<104H',page)):w.op(25,i,v)
            if pc is None:pc=getattr(l,'atlas_office_dialog_page_tx'+factory_suffix)(C.byref(pi),256);assert pc
            buf=C.create_string_buffer(page,len(page));result=l.atlas_office_dialog_page_tx_send(pc,buf,len(page))
            assert result==0,(session,result,len(pwrites))
            w.op(17);assert w.op(18)[0]==104
            # Held original key does not select; release, down, release, Enter.
            assert w.op(20,146+save)[0]==0
            assert w.op(20,0)[0]==0
            selected=0 if a.repeat_open and session==2 else 1
            if selected:assert w.op(20,133)[0]==1;assert w.op(20,0)[0]==1
            assert w.op(21,128)[0]==((save<<30)|selected)
            assert w.op(22)[0]==selected
            if guarded:
                guarded.resolve(notice,session,'EXISTS' if save else 'OK',None if save else chr(65+selected)+ext)
                if not a.open_dumps:guarded.resolve(notice,session,'STALE_GRANT')
                assert len(choice_observations)==session*2
                print("PASS actual guarded proposal",ratio,session,"existing SAVE refused" if save else "read-only "+chr(65+selected)+ext,flush=True)
            if a.result_cdc:assert w.op(28)[0]==1
            assert w.op(24,session,session)[0]==session
            assert w.op(26)[0]==session+1
            if a.open_dumps:
                if a.repeat_open and session==2:
                    guarded.state=first_state;guarded.crc=__import__('zlib').crc32(first_state)
                guarded.complete_job(notice,session)
                if a.repeat_open and session==1:
                    assert w.op(69)[0]==1
                    active_expected=1-active_expected
                print(("PASS wrong crossed offer refused before any AFSB" if a.wrong_offer else "PASS selected real guarded C OPEN route, six AFSB frames") if not save else "PASS native existing SAVE refused before any new job",flush=True)
            print('PASS actual native dialog' if a.continuous_open else 'PASS actual repeated ordinary dialog',ratio,'session',session,'seq',seq,'save',save,'pixel/guard/cleanup',w.op(12)[0],'checks',w.op(13)[0],'retires',flush=True)
        nonces=[v for i,v in nwrites if i==2]
        assert nonces==[v for i,v in nwrites if i==12]==list(range(1,len(nonces)+1))
        if guarded:assert len(nonces)>2
        else:assert nonces==[1,2]
        assert [v for i,v in pwrites if i==3]==[v for i,v in pwrites if i==6]==list(range(1,211 if a.continuous_open and not a.repeat_open else 421))
        if a.result_cdc:assert [v for i,v in rwrites if i==2]==[v for i,v in rwrites if i==12]==([1,2] if a.continuous_open and not a.repeat_open else [1,2,3,4])
      finally:
        if result_client:l.atlas_office_result_client_destroy(result_client)
        if guarded:guarded.close()
        if pc:l.atlas_office_dialog_page_tx_destroy(pc)
        if nc:l.atlas_office_intent_client_destroy(nc)
        w.close()
    print(('PASS selected offer CDC refusal and ordinary app survives, ROM' if a.wrong_offer else 'PASS actual C-selected offer relative window and same CPU ordinary OPEN, ROM' if a.offer_window else 'PASS actual C-selected offer CDC and same CPU ordinary OPEN, ROM' if a.offer_cdc else 'PASS ordinary typed scheduler, native dialog and same CPU OPEN, explicit trusted host offer, ROM' if a.aon1 else 'PASS same CPU native dialog to actual read-only OPEN, explicit cold entry and grant fixture, ROM') if a.continuous_open else 'PASS no-reset repeated actual CPU + C dialogs, independent video and exact clean rearm ROM',pin_hex)
if __name__=='__main__':main()
