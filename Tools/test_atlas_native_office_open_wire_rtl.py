"""Actual synchronous Hack CPU, bank window and AFSB inverse OPEN.
Fixture-only role gating; independent host oracle and complete old/new state/frame.
"""
import argparse,struct,subprocess,tempfile,zlib,hashlib
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass,assembled,STATE_BANKS,FRAME_BANKS
from atlas_app import AppMachine,TEXT,GUI,START,MODE
from test_atx3_banked import BankNative
from test_atlas_office_projection_store import samples
from test_atlas_office_open_wire import request
from test_atlas_file_rpc import Ingress
from atlas_native_office_open_wire import source

def bench(s,real_witness=False):
    def once(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b,1)
    s=s.replace('tb_native_office_wire_rtl','tb_native_office_open_wire_rtl')
    once('state[0:8191]','state[0:16383],prior[0:8191],want[0:8191]')
    once('logic [25:0] pa;','logic [25:0] pa;')
    start=s.index(' atlas_native_office_wire_scope #(');end=s.index(' atlas_file_guest_mmio fileport',start)
    if real_witness:
        s=s[:start]+''' logic [15:0] witness_owner=OWNER;logic [7:0] owner_profile;
 wire [31:0] state_crc;wire [7:0] witness_mode;wire old_bank,current_bank,verified,receiving;
 atlas_native_office_open_scope #(.ENTRY_PC(P_ENTRY),.DONE_PC(P_DONE),.STOP_PC(P_STOP),.TX_START(P_TX_START),.TX_END(P_TX_END),
   .FAIL_PC(P_FAIL),.ECHO_START(P_ECHO_START),.ECHO_END(P_ECHO_END),.STAGE_READY(P_STAGE_READY),.STAGE_WRITE(P_STAGE_WRITE),
   .CRC_OK(P_CRC_OK),.SCRUB_WORD(P_SCRUB_READ),.SCRUB_DONE(P_SCRUB_END)) witness(
   .clk(clk),.reset(rst),.cpu_rst(1'b0),.rom_trusted(1'b1),.hack_plus(1'b1),.code_protected(1'b1),.owner_live(1'b1),.grant_active(echo_active),.irq_context(1'b0),
   .expected_owner(witness_owner),.expected_profile(owner_profile),.cpu_retire(retire),.cpu_read_intent(ri),.cpu_mem_write(we),.bank_owned(owned),
   .cpu_addr(addr),.cpu_wdata(dout),.cpu_rdata(local_data),.cpu_pc(pc),
   .mailbox_armed(armed),.mailbox_fenced(fenced),.mailbox_submit_accepted(fileport.allowed_cmd&&dout==2&&mailbox_state==1&&cpu_words==282),
   .mailbox_ack_accepted(fileport.allowed_cmd&&dout==3&&mailbox_state==5&&cpu_words==62),
   .mailbox_state(mailbox_state),.mailbox_words(cpu_words),.mailbox_request_id(req_id),
   .echo_scope(echo_scope),.service_active(service_active),.scope(scope),.witness_request_id(witness_id),.delivered_request_id(delivered_id),.native_version(version),
   .native_session(witness_session),.freeze_epoch(witness_freeze),.profile(witness_profile),.mode(witness_mode),.old_bank(old_bank),.current_bank(current_bank),
   .offset(witness_offset),.count(witness_count),.total(witness_total),.exclusive(witness_exclusive),.receiving(receiving),.scrubbed(witness_scrubbed),.crc_verified(verified),.candidate_crc(state_crc));
'''+s[end:]
    else:
        s=s[:start]+''' // Test role fixture.
 assign echo_scope=(pc>=P_ENTRY&&pc<P_DONE);
 assign service_active=(pc>=P_TX_START&&pc<P_TX_END)||(pc>=P_FAIL&&pc<P_STOP);
'''+s[end:]
    once('logic arm=0,install=0,','logic revoke=0,arm=0,install=0,')
    once(".trusted_revoke(1'b0)",'.trusted_revoke(revoke)')
    once('parameter integer P_CHUNK_START=6012,P_STAGE_END=6268','parameter integer P_CHUNK_START=6012,P_STAGE_END=6268,P_STAGE_READY=-1,P_STAGE_WRITE=-1,P_CRC_OK=-1')
    once('logic injected_scrub=0;logic [15:0] expected[0:2819],reply[0:619];','logic injected_scrub=0;logic [15:0] expected[0:1691],reply[0:371];')
    start=s.index('  demand(scope==');end=s.index('  command(1);',start)
    s=s[:start]+'''  demand(ram[3786]==3&&ram[2806]==fixture_bank&&ram[3808]==(block_no==5?2:1),"exclusive receive before commit");
  if(block_no==5)begin
   for(j=0;j<expected_len;j++)demand(ram[5500+j]===want[j],"full typed stage before commit");
  end
'''+s[end:]
    if real_witness:
        once('  command(1);','''  demand(scope==(block_no==5?2:1)&&witness_id==req_id&&version==7&&witness_session==5&&witness_freeze==6&&witness_profile==trusted_profile&&witness_mode==ram[2805]&&old_bank==fixture_bank&&current_bank==old_bank&&receiving&&witness_exclusive&&!witness_scrubbed,"independent receive witness");
  demand(witness_offset==(block_no==5?witness_total:60*block_no)&&witness_count==(block_no==5?0:((witness_total-60*block_no<60)?witness_total-60*block_no:60))&&witness_total==2*expected_len,"independent receive offset/count");
  demand(verified==(block_no==5)&&state_crc==((block_no==5)?{expected[282*block_no+21],expected[282*block_no+20]}:32'd0),"independent CRC witness");
  command(1);''')
    once('if(mw||ma[25:12]!=208+fixture_bank||!window.write_protect||ma[11:0]<70||ma[11:0]>=expected_len)$fatal(1,"native lease bank access %h",ma);','''if(ram[3808]!=3||ma[25:12]<208||ma[25:12]>211||ma[25:12]==208+fixture_bank||ma[25:12]==210+fixture_bank)$fatal(1,"native import touched old or unowned bank %h",ma);
       if(mw&&window.write_protect)$fatal(1,"protected bank write");
       if(mw)state[(ma[25:12]-208)*4096+ma[11:0]]<=md;''')
    once('if(file_select)begin demand(service_active,"actual CPU file MMIO outside scope");end','if(file_select)begin demand(service_active,"actual CPU file MMIO outside scope");end')
    once('(addr>=3732&&addr<=3851)||(addr>=4096&&addr<4378)||(addr>=4380&&addr<4442)||(addr>=4500&&addr<4520)||(addr>=5500&&addr<P_STAGE_END)',
    '(addr>=3732&&addr<=3851)||(addr>=4096&&addr<4378)||(addr>=4380&&addr<4442)||(addr>=4500&&addr<4520)||(addr>=5500&&addr<5649)||(ram[3808]==3&&((addr>=2800&&addr<2850)||(addr>=256&&addr<256+expected_len)||(addr>=2850&&addr<2917)))')
    # Actual banked routine scratch/stack bounds are checked by BankNative
    # independently; local writes during import may use full documented
    # pre-existing banked workspace.
    once('for(j=0;j<8192;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;state[j]=w;end','''for(j=0;j<16384;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;state[j]=w;end
   for(j=0;j<4096;j++)begin prior[j]=state[fixture_bank*4096+j];prior[4096+j]=state[(2+fixture_bank)*4096+j];end
   for(j=0;j<8192;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;want[j]=w;end''')
    once('j<2820','j<1692');once('j<620','j<372')
    once('if(kind==4&&pc==scrub_begin&&!injected_scrub)begin ram[5501]=1;injected_scrub=1;end','if(kind==6&&pc==scrub_begin&&!injected_scrub)begin ram[5500]=1;injected_scrub=1;end')
    once('j<P_STAGE_END','j<5649')
    start=s.index('   if(kind==0)begin\n    demand(ram[3809]');end=s.index('\n  end\n  $fclose',start)
    s=s[:start]+'''   for(j=0;j<4096;j++)begin
     demand(prior[j]===state[fixture_bank*4096+j],"old state invariant");
     demand(prior[4096+j]===state[(2+fixture_bank)*4096+j],"old framebuffer invariant");word_checks+=2;
   end
   if(kind==0)begin
    demand(ram[3809]==1&&ram[3786]==0&&ram[2806]==1-fixture_bank&&mailbox_state==0&&req_id==6,"native success/real mailbox ACK/bank flip");
    for(j=0;j<4096;j++)begin
      demand(want[j]===state[(1-fixture_bank)*4096+j],"native restored state exact");
      demand(want[4096+j]===state[(3-fixture_bank)*4096+j],"native restored frame exact");word_checks+=2;
    end
   end else if(kind==6)begin
     demand(injected_scrub&&ram[3809]==4&&ram[2806]==1-fixture_bank&&(mailbox_state==6||mailbox_state==0),"postcommit verification failure is uncertain");
   end else begin
     demand(ram[3809]==2&&ram[2806]==fixture_bank&&(mailbox_state==6||mailbox_state==0),"actual fault fenced/old bank");
   end
   if(kind!=0)begin
     // Native fail after an acknowledged frame may find mailbox IDLE.
     // Outer trusted withdrawal is mandatory; never infer a drain from abort.
     revoke=1;tick;revoke=0;tick;demand(!armed&&(mailbox_state==0||mailbox_state==6)&&!req_valid&&cpu_words==0&&host_words==0,"independent outer revoke");
   end'''+s[end:]
    if real_witness:
        once('trusted_profile=ram[3782][7:0];run_cpu=0;', 'trusted_profile=ram[3782][7:0];witness_owner=OWNER;owner_profile=trusted_profile;run_cpu=0;')
        once('for(int b=0;b<num;b++)receive_frame(b);','for(int b=0;b<num;b++)receive_frame(b);if(kind==7)witness_owner=OWNER+1;if(kind==8)owner_profile=trusted_profile+1;')
        once('    for(j=0;j<4096;j++)begin\n      demand(want','''    repeat(4)tick;demand(scope==3&&delivered_id==6&&verified&&witness_scrubbed&&!witness_exclusive&&!receiving&&current_bank!=old_bank,"independent native delivered witness");
    for(j=0;j<4096;j++)begin
      demand(want''')
    return s
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--profile',choices=('sheet','db','db2','all'),default='all');p.add_argument('--case',type=int);p.add_argument('--witness',action='store_true');a=p.parse_args()
    r,l=assembled();cases=[];g=Ingress(0x1111222233334444,0x5555666677778888,77)
    for pr,(name,img,state,payload,kind) in enumerate(samples((a.sheet,a.db,a.db2)),1):
        if a.profile not in ('all',('sheet','db','db2')[pr-1]):continue
        words=struct.unpack('<'+'H'*(len(state)//2),state)
        for mode in (TEXT,GUI):
            n=BankNative(r,l,img);ap=AppMachine(img,TEXT);n.event(START,TEXT,0,1,ap)
            if mode==GUI:ap.switch(GUI);n.event(MODE,GUI,0,1,ap)
            active=n.m.ram[2806];flags=mode+4*active
            local=n.m.ram[:];banks=[n.m.banks[x][:] for x in STATE_BANKS+FRAME_BANKS]
            for i in range(3732,3852):local[i]=0
            local[3610]=local[3611]=77;local[3782]=pr;local[3800:3804]=[7,0,5,6]
            # Oracle native restore: same candidate followed by actual MODE redraw.
            n.m.banks[STATE_BANKS[active]][:len(words)]=words
            ap._locals=words[:64];ap._memory=words[64:];ap._dispatch(mode,MODE,0)
            n.m.ram[2805]=GUI if mode==TEXT else TEXT;n.event(MODE,mode,0,1,ap)
            restored=n.m.banks[STATE_BANKS[1-active]][:];f=n.m.banks[FRAME_BANKS[1-active]][:]
            # First 70 words of stage are zero; MODE may change scratch in published state.
            crc=zlib.crc32(state);total=len(state);frames=[];replies=[]
            for off in range(0,total,60):
                part=state[off:off+60];count=len(part);phase=2 if off+count==total else 1
                frames.append(request(g,3,pr,7,5,6,total,off,flags))
                q=struct.pack('<4sBBHQIHBBIIIQIHHBB2xI60s',b'ADR1',3,1,0,g.boot,3,77,phase,flags,7,off+count,total,1,2,5,6,pr,count,crc,part.ljust(60,b'\0'))
                replies.append(q+struct.pack('<I',zlib.crc32(q)))
            frames.append(request(g,3,pr,7,5,6,total,total,flags,2,crc))
            q=struct.pack('<4sBBHQIHBBIIIQIHHBB2xI60s',b'ADR1',3,2,0,g.boot,3,77,3,flags,7,total,total,1,2,5,6,pr,0,crc,bytes(60))
            replies.append(q+struct.pack('<I',zlib.crc32(q)))
            # Stage fixture separately uses candidate, publication oracle
            # uses native rendered state. For this profile scratch is restored
            # independently below by checking all stage words at host boundary.
            cases.append((0,6,active,len(words),local,banks,restored,f,frames,replies,words))
            if pr==2 and mode==GUI:
                for k,num,idx,recrc in ((1,3,122,False),(2,2,28,True),(3,2,53,True),(4,6,56,True)):
                    bad=list(replies);x=bytearray(bad[num-1]);x[idx]^=1
                    if recrc:x[120:]=struct.pack('<I',zlib.crc32(x[:120]))
                    bad[num-1]=bytes(x);cases.append((k,num,active,len(words),local,banks,restored,f,frames,bad,words))
                # Whole-state integrity check despite valid per-frame CRC.
                bad=list(replies);x=bytearray(bad[3]);x[60]^=1;x[120:]=struct.pack('<I',zlib.crc32(x[:120]));bad[3]=bytes(x)
                cases.append((5,5,active,len(words),local,banks,restored,f,frames,bad,words))
                cases.append((6,6,active,len(words),local,banks,restored,f,frames,replies,words))
                if a.witness:
                    for k in (7,8):cases.append((k,1,active,len(words),local,banks,restored,f,frames,replies,words))
    if a.case is not None:cases=[c for c in cases if c[0]==a.case]
    assert cases
    asm=['@17767','D=A','@BANK_CTRL','M=D','@OPN_ENTRY','0;JMP']+source().splitlines()+['(RETURN)','@RETURN','0;JMP']
    labels=first_pass(asm);sym=labels.copy();rom=[int(w,2) for w in second_pass(asm,sym)];assert sym==labels
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);(t/'rom').write_text(''.join(f'{w:04x}\n' for w in rom+[0]*(32768-len(rom))))
        def hw(x):return ' '.join(f'{w:04x}' for w in x)+'\n'
        with (t/'vec').open('w') as f:
            f.write(f'{len(cases)}\n')
            for kind,num,bank,size,ram,banks,new,frame,req,reply,words in cases:
                f.write(f'{kind} {num} {bank} {size}\n'+hw(ram)+''.join(map(hw,banks))+hw(new)+hw(frame)+hw(words))
                f.write(hw(struct.unpack('<1692H',b''.join(req)))+hw(struct.unpack('<372H',b''.join(reply))))
        h=ROOT/'Hardware';tb=bench((h/'tb_native_office_wire_rtl.sv').read_text(),a.witness)
        # Separate candidate oracle from published-state oracle.
        tb=tb.replace('want[0:8191]','want[0:8191],candidate[0:148]').replace('ram[5500+j]===want[j]','ram[5500+j]===candidate[j]')
        tb=tb.replace('for(j=0;j<1692;j++)','for(j=0;j<expected_len;j++)begin if($fscanf(f,"%h",w)!=1)$fatal;candidate[j]=w;end\n   for(j=0;j<1692;j++)')
        (t/'tb.sv').write_text(tb)
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl'
        files=('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_office_open_scope.sv')
        params={'P_ENTRY':'OPN_ENTRY','P_DONE':'OPN_SUCCESS','P_STOP':'OPN_STOP','P_TX_START':'OPN_TX_BEGIN','P_TX_END':'OPN_TX_END','P_FAIL':'OPN_FAIL','P_ECHO_START':'OPN_ECHO_BEGIN','P_ECHO_END':'OPN_ECHO_END','P_SCRUB_START':'OPN_SCRUB_READ','P_SCRUB_READ':'OPN_SCRUB_WORD','P_SCRUB_END':'OPN_SCRUB_DONE','P_STAGE_READY':'OPN_STAGE_READY','P_STAGE_WRITE':'OPN_STAGE_WRITE','P_CRC_OK':'OPN_CRC_VERIFIED'}
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_native_office_open_wire_rtl',*(f'-Ptb_native_office_open_wire_rtl.{k}={labels[v]}' for k,v in params.items()),'-o',str(t/'tb'),*(str(h/f) for f in files),str(t/'tb.sv')],check=True)
        args=[str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vec"}',*(f'+{arg}={labels[name]}' for arg,name in [('entry','OPN_ENTRY'),('done','OPN_SUCCESS'),('stop','OPN_STOP'),('tx_start','OPN_TX_BEGIN'),('tx_end','OPN_TX_END'),('fail','OPN_FAIL'),('echo_start','OPN_ECHO_BEGIN'),('echo_end','OPN_ECHO_END'),('scrub_begin','OPN_SCRUB_READ')])]
        q=subprocess.run(args,capture_output=True,text=True,timeout=900);print(q.stdout,q.stderr,sep='\n');assert q.returncode==0
    print('PASS actual native inverse OPEN cases',len(cases),'isolated receiver words',labels['RETURN']-labels['OPN_ENTRY'])
if __name__=='__main__':main()
