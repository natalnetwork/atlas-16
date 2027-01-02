// Source-only persistent native page admission. The transient staging
// RAM may be released only after exact GUI entry; the independent choice
// witness retains its provenance while the native page is scrubbed.
// No file permission, physical map or grant is created here.
module atlas_office_dialog_page_admission #(
 parameter integer ENTRY=-1,CHOICE=-1,CANCEL=-1,DENIED=-1,TRAP=-1,SCRUB_WRITE=-1,SCRUB_READ=-1,
 parameter integer CLOSE_OWNER_READ=-1,CLOSE_BANK_READ=-1,
 parameter bit REARM_ENABLED=0
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,
 input logic notice_live,gate_owned,irq_context,
 input logic [253:0] context_value,
 input logic capture_verified,stage_release_accepted,lifecycle_rearm,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 // Connect only to the independently retired choice scope, not guest RAM.
 input logic choice_pending,choice_canceled,
 input logic [31:0] choice_serial,choice_ticket,
 input logic [8:0] choice_index,
 // Trusted acknowledgment after exact scrub and gate relinquishment.
 input logic result_ack,
 input logic [31:0] ack_serial,ack_ticket,
 output wire page_verified,release_allowed,choice_ack_allowed,cleaned,fault
);
 localparam bit CFG=ENTRY>=24576&&ENTRY<CHOICE&&CHOICE<CANCEL&&CANCEL<DENIED&&DENIED<TRAP&&
   SCRUB_WRITE>DENIED&&SCRUB_READ==SCRUB_WRITE+1&&SCRUB_READ<TRAP&&TRAP<32768&&
   (!REARM_ENABLED||(CLOSE_OWNER_READ>SCRUB_READ&&CLOSE_BANK_READ>CLOSE_OWNER_READ&&CLOSE_BANK_READ<TRAP));
 localparam [2:0] WAITING=0,ACTIVE=1,AWAIT_CHOICE=2,CLEANING=3,CLEANED=4,FINISHED=5;
 logic [2:0] state;
 logic [253:0] bound;
 logic released,denied,cancelled,await_read,fault_q;
 logic [6:0] pos;
 logic [31:0] serial_high,ticket_high;logic [127:0] epoch;logic epoch_set;
 wire [63:0] boot,generation;
 wire [15:0] owner,keyseq;
 wire [7:0] profile,mode;
 wire bank,save;
 wire [31:0] serial,ticket;
 wire [8:0] first;
 wire [2:0] rows;
 assign {boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq}=context_value;
 wire live=CFG&&!reset&&!cpu_rst&&rom_trusted&&hack_plus&&code_protected&&notice_live&&!irq_context&&
    boot!=0&&generation!=0&&owner!=0&&profile>=1&&profile<=3&&mode==2&&serial!=0&&ticket!=0&&
    first<=252&&first[1:0]==0&&rows<=4&&({1'b0,first}+{7'd0,rows})<=256&&(rows!=0||first==0);
 wire matching=live&&context_value==bound;
 wire local_retire=cpu_retire&&selected_page==0&&!irq_context;
 wire entry=local_retire&&int'(cpu_pc)==ENTRY;
 wire decision=local_retire&&(int'(cpu_pc)==CHOICE||int'(cpu_pc)==CANCEL);
 wire refusal=local_retire&&int'(cpu_pc)==DENIED;
 wire trap=local_retire&&int'(cpu_pc)==TRAP;
 wire write_page=cpu_retire&&cpu_mem_write&&cpu_addr>=3616&&cpu_addr<3720;
 wire read_page=cpu_retire&&cpu_read_intent&&!cpu_mem_write&&cpu_addr>=3616&&cpu_addr<3720;
 wire scrub_range=cpu_addr>=3616&&cpu_addr<=3730;
 wire [15:0] dest=16'd3616+{9'd0,pos};
 wire exact_write=state==CLEANING&&!await_read&&local_retire&&cpu_mem_write&&scrub_range&&int'(cpu_pc)==SCRUB_WRITE&&cpu_addr==dest&&cpu_wdata==0;
 wire exact_read=state==CLEANING&&await_read&&local_retire&&cpu_read_intent&&!cpu_mem_write&&scrub_range&&int'(cpu_pc)==SCRUB_READ&&cpu_addr==dest&&cpu_rdata==0;
 wire scrub_pc=local_retire&&(int'(cpu_pc)==SCRUB_WRITE||int'(cpu_pc)==SCRUB_READ);
 wire choice_matches=choice_pending&&choice_serial==serial&&choice_ticket==ticket&&choice_canceled==cancelled&&
    (cancelled?choice_index==9'h1ff:(choice_index>=first&&{1'b0,choice_index}<{1'b0,first}+{7'd0,rows}));
 wire entry_ok=state==WAITING&&entry&&live&&gate_owned&&capture_verified&&
   serial>serial_high&&ticket>ticket_high&&!fault_q&&(!REARM_ENABLED||!epoch_set||{boot,generation}==epoch);
 wire rearm_req=REARM_ENABLED&&lifecycle_rearm;
 wire before_clean=state==ACTIVE||state==AWAIT_CHOICE||state==CLEANING;
 wire holding=before_clean||state==CLEANED;
 wire proof_live=released||capture_verified;
 wire ack_exact=ack_serial==serial&&ack_ticket==ticket;
 // The protected ROM repeats its close-context check while Enter/Esc
 // is held. Only two exact, value-bound page reads are legitimate
 // before the first scrub write; no exception exists after scrub starts.
 wire close_read=REARM_ENABLED&&state==CLEANING&&!denied&&!await_read&&pos==0&&read_page&&local_retire&&
    ((int'(cpu_pc)==CLOSE_OWNER_READ&&cpu_addr==3620&&cpu_rdata==owner)||
     (int'(cpu_pc)==CLOSE_BANK_READ&&cpu_addr==3623&&cpu_rdata=={15'd0,bank}));
 wire wrong_access=(write_page&&!exact_write)||(state==CLEANING&&cpu_retire&&scrub_range&&((cpu_mem_write&&!exact_write)||(cpu_read_intent&&!cpu_mem_write&&!exact_read&&!close_read)))||(scrub_pc&&!exact_write&&!exact_read);
 wire bad_base=holding&&(!matching||!proof_live||(before_clean&&(!gate_owned||selected_page!=0))||
   trap||entry||wrong_access||(decision&&state!=ACTIVE)||(refusal&&state!=ACTIVE)||
   (result_ack&&!(state==CLEANED&&!gate_owned&&!denied&&ack_exact))||
   (stage_release_accepted&&!(state==ACTIVE&&!released&&capture_verified)));
 // The choice scope masks pending using page_verified. Its feedback
 // must never be in the combinational page_verified cone.
 wire bad_choice=(holding&&((state==ACTIVE&&choice_pending)||(state==AWAIT_CHOICE&&choice_pending&&!choice_matches)||
   ((state==CLEANING||state==CLEANED)&&!denied&&!choice_matches)||(result_ack&&!choice_matches)))||
   (entry_ok&&choice_pending);
 wire bad=bad_base||bad_choice;
 assign page_verified=!reset&&!fault_q&&!bad_base&&(entry_ok||(holding&&matching&&proof_live&&!denied&&!refusal));
 assign release_allowed=!reset&&!fault_q&&!bad&&state==ACTIVE&&matching&&gate_owned&&capture_verified&&!released;
 assign choice_ack_allowed=!reset&&!fault_q&&!bad&&state==CLEANED&&matching&&!gate_owned&&!denied&&choice_matches&&result_ack&&ack_exact;
 assign cleaned=!reset&&!fault_q&&!bad&&state==CLEANED;
 assign fault=!reset&&fault_q;
 always_ff @(posedge clk)begin
  if(reset)begin state<=WAITING;bound<=0;released<=0;denied<=0;cancelled<=0;await_read<=0;pos<=0;fault_q<=0;serial_high<=0;ticket_high<=0;epoch<=0;epoch_set<=0;end
  else if(!fault_q)begin
   if(rearm_req)begin
    if(state==FINISHED&&released&&!denied&&!notice_live&&!gate_owned&&!choice_pending&&!capture_verified&&
      !cpu_rst&&rom_trusted&&hack_plus&&code_protected&&!irq_context)begin state<=WAITING;bound<=0;pos<=0;released<=0;denied<=0;cancelled<=0;await_read<=0;end
    else fault_q<=1;
   end else if(bad)fault_q<=1;
   else if(entry_ok)begin
    bound<=context_value;serial_high<=serial;ticket_high<=ticket;epoch<={boot,generation};epoch_set<=1;released<=0;denied<=0;cancelled<=0;await_read<=0;pos<=0;state<=ACTIVE;
   end else if((state==WAITING||(REARM_ENABLED&&state==FINISHED))&&entry)fault_q<=1;
   else if(state==ACTIVE)begin
    if(stage_release_accepted)released<=1;
    if(decision)begin cancelled<=int'(cpu_pc)==CANCEL;state<=AWAIT_CHOICE;end
    else if(refusal)begin denied<=1;state<=CLEANING;end
   end else if(state==AWAIT_CHOICE&&choice_matches)begin pos<=0;await_read<=0;state<=CLEANING;end
   else if(exact_write)await_read<=1;
   else if(exact_read)begin
    await_read<=0;
    if(pos==114)state<=CLEANED;else pos<=pos+1'b1;
   end else if(choice_ack_allowed||(state==CLEANED&&denied&&!gate_owned))state<=FINISHED;
  end
 end
endmodule
