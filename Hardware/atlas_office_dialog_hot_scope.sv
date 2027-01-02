// Source-only ordinary intent -> independently matched catalog metadata
// -> exact native stores/readbacks -> exclusive claim -> cold capture.
// This is not a file grant or canonical physical MMIO map.
module atlas_office_dialog_hot_scope #(
 parameter integer BASE=-1,ARM=-1,ABORT_PC=-1,META_READ0=-1,META_STORE0=-1,META_CHECK0=-1,
 EVENT_PC=-1,TOKEN_PC=-1,RECEIVER_PC=-1,STOP_PC=-1,
 parameter bit REARM_ENABLED=0
)(
 input logic clk,reset,cpu_rst,rom_trusted,hack_plus,code_protected,irq_context,gate_free,gate_owned,
 input logic intent_pending,lifecycle_rearm,
 input logic [31:0] intent_serial,
 input logic [15:0] intent_owner,intent_keyseq,
 input logic [7:0] intent_profile,intent_mode,
 input logic intent_bank,intent_save,
 input logic catalog_live,catalog_published,catalog_refused,capture_failed,
 input logic [253:0] catalog_context,
 input logic cpu_retire,cpu_read_intent,cpu_mem_write,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_rdata,
 output logic [15:0] window_rdata,
 output wire admission_proven,fault
);
 localparam bit CFG=BASE>=24577&&BASE<=32763&&ARM>=24576&&ARM<ABORT_PC&&ABORT_PC<META_READ0&&
  META_STORE0==META_READ0+2&&META_CHECK0==META_READ0+3&&META_CHECK0+15<EVENT_PC&&
  EVENT_PC<TOKEN_PC&&TOKEN_PC<STOP_PC&&STOP_PC<32768&&RECEIVER_PC>=24576&&RECEIVER_PC<32768;
 localparam [3:0] WAIT_ENTRY=0,WAIT_CATALOG=1,META_STORE=2,META_CHECK=3,META_READ=4,
  CLAIM_EVENT=5,CLAIM_TOKEN=6,CLAIMED=7,HANDOFF=8,FINISHED=9;
 logic [3:0] state;
 logic [1:0] pos;
 logic [81:0] notice;
 logic [253:0] bound;
 logic fault_q,handed_off;
 logic [31:0] serial_high,ticket_high;logic [127:0] epoch;logic epoch_set;
 wire [81:0] live_notice={intent_serial,intent_owner,intent_keyseq,intent_profile,intent_mode,intent_bank,intent_save};
 wire [63:0] boot,generation;
 wire [15:0] owner,keyseq;
 wire [7:0] profile,mode;
 wire bank,save;
 wire [31:0] serial,ticket;
 wire [8:0] first;
 wire [2:0] rows;
 assign {boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq}=catalog_context;
 wire live=CFG&&!reset&&!cpu_rst&&rom_trusted&&hack_plus&&code_protected&&!irq_context&&intent_pending&&
  intent_serial!=0&&intent_owner!=0&&intent_profile>=1&&intent_profile<=3&&intent_mode==2;
 wire matching=live&&live_notice==notice;
 wire catalog_match=catalog_live&&boot!=0&&generation!=0&&ticket!=0&&
  {serial,owner,keyseq,profile,mode,bank,save}==notice&&first<=252&&first[1:0]==0&&rows<=4&&
  ({1'b0,first}+{7'd0,rows})<=256&&(rows!=0||first==0);
 wire fresh_catalog=!REARM_ENABLED||(serial>serial_high&&ticket>ticket_high&&(!epoch_set||{boot,generation}==epoch));
 wire fresh_notice=!REARM_ENABLED||intent_serial>serial_high;
 wire rearm_req=REARM_ENABLED&&lifecycle_rearm;
 wire adopted=state>=META_STORE&&state<=HANDOFF;
 wire bound_ok=catalog_match&&catalog_context==bound;
 wire ready=matching&&gate_free&&catalog_match&&fresh_catalog&&catalog_published&&!catalog_refused&&state==WAIT_CATALOG&&!fault_q;
 wire current=matching&&(!adopted||bound_ok);
 wire local_retire=cpu_retire&&selected_page==5&&!irq_context;
 wire wr=cpu_retire&&cpu_mem_write;
 wire rd=cpu_retire&&cpu_read_intent&&!cpu_mem_write;
 wire arm=local_retire&&int'(cpu_pc)==ARM;
 wire abort_event=local_retire&&int'(cpu_pc)==ABORT_PC;
 wire meta_addr=cpu_addr>=3720&&cpu_addr<=3723;
 wire claim_addr=cpu_addr==3525||cpu_addr==3526;
 wire port_addr=int'(cpu_addr)>=BASE&&int'(cpu_addr)<BASE+5;
 wire read_phase=state==WAIT_CATALOG||state==META_READ;
 wire [15:0] expected_data=pos==0?serial[15:0]:pos==1?serial[31:16]:pos==2?{7'd0,first}:{8'd0,profile};
 wire exact_data_window=current&&gate_free&&!fault_q&&read_phase&&catalog_published&&!catalog_refused&&
  (state==WAIT_CATALOG?(catalog_match&&fresh_catalog):bound_ok)&&int'(cpu_pc)==META_READ0+5*int'(pos)&&int'(cpu_addr)==BASE+1+int'(pos);
 wire good_read=local_retire&&rd&&exact_data_window&&cpu_rdata==expected_data;
 wire good_store=local_retire&&wr&&state==META_STORE&&int'(cpu_pc)==META_STORE0+5*int'(pos)&&
  cpu_addr==16'd3720+{14'd0,pos}&&cpu_wdata==expected_data;
 wire good_check=local_retire&&rd&&state==META_CHECK&&int'(cpu_pc)==META_CHECK0+5*int'(pos)&&
  cpu_addr==16'd3720+{14'd0,pos}&&cpu_rdata==expected_data;
 wire good_event=local_retire&&wr&&state==CLAIM_EVENT&&int'(cpu_pc)==EVENT_PC&&cpu_addr==3525&&cpu_wdata==32;
 wire good_token=local_retire&&wr&&state==CLAIM_TOKEN&&int'(cpu_pc)==TOKEN_PC&&cpu_addr==3526&&cpu_wdata==16;
 wire status_read=local_retire&&rd&&int'(cpu_addr)==BASE;
 wire good_step=good_read||good_store||good_check||good_event||good_token;
 wire before_claim=state>=WAIT_CATALOG&&state<=CLAIM_EVENT;
 wire in_transfer=state>=WAIT_CATALOG&&state<=CLAIMED;
 wire bad=in_transfer&&(!current||selected_page!=5||(before_claim&&!gate_free)||
  (state==WAIT_CATALOG&&catalog_published&&(!catalog_match||!fresh_catalog||catalog_refused))||(adopted&&(!catalog_published||catalog_refused||capture_failed))||
  (cpu_retire&&(arm||int'(cpu_pc)==STOP_PC||(abort_event&&state!=WAIT_CATALOG)||
  ((rd||wr)&&(meta_addr||claim_addr||port_addr)&&!good_step&&!status_read)||
  (int'(cpu_pc)==RECEIVER_PC&&!(state==CLAIMED&&gate_owned)))));
 assign admission_proven=!reset&&!fault_q&&current&&gate_owned&&!catalog_refused&&!capture_failed&&
    ((state==CLAIMED&&catalog_published)||state==HANDOFF);
 assign fault=!reset&&fault_q;
 always_comb begin
  window_rdata=0;
  if(!reset&&selected_page==5&&!irq_context&&port_addr)begin
   if(int'(cpu_addr)==BASE)window_rdata={13'd0,admission_proven,(fault_q||(state==WAIT_CATALOG&&matching&&catalog_refused)),ready};
   else if(exact_data_window)window_rdata=expected_data;
  end
 end
 always_ff @(posedge clk)begin
  if(reset)begin state<=WAIT_ENTRY;pos<=0;notice<=0;bound<=0;fault_q<=0;handed_off<=0;serial_high<=0;ticket_high<=0;epoch<=0;epoch_set<=0;end
  else if(!fault_q)begin
   if(rearm_req)begin
    if(state==FINISHED&&handed_off&&!intent_pending&&gate_free&&!gate_owned&&!catalog_published&&!catalog_refused&&!capture_failed&&
      !cpu_rst&&rom_trusted&&hack_plus&&code_protected&&!irq_context)begin state<=WAIT_ENTRY;notice<=0;bound<=0;pos<=0;handed_off<=0;end
    else fault_q<=1;
   end else if(state==WAIT_ENTRY&&arm)begin
    if(live&&gate_free&&fresh_notice)begin notice<=live_notice;state<=WAIT_CATALOG;pos<=0;end
    else fault_q<=1;
   end else if(bad)fault_q<=1;
   else if(state==WAIT_CATALOG&&abort_event)state<=FINISHED;
   else if(good_read)begin
    if(state==WAIT_CATALOG)begin bound<=catalog_context;
      if(REARM_ENABLED)begin serial_high<=serial;ticket_high<=ticket;epoch<={boot,generation};epoch_set<=1;end
    end
    state<=META_STORE;
   end
   else if(good_store)state<=META_CHECK;
   else if(good_check)begin
    if(pos==3)state<=CLAIM_EVENT;
    else begin pos<=pos+1'b1;state<=META_READ;end
   end else if(good_event)state<=CLAIM_TOKEN;
   else if(good_token)state<=CLAIMED;
   else if(state==CLAIMED&&local_retire&&int'(cpu_pc)==RECEIVER_PC&&admission_proven)begin state<=HANDOFF;handed_off<=1;end
   else if(REARM_ENABLED&&state==FINISHED&&arm)fault_q<=1;
   else if(state==HANDOFF)begin
    if(!current||catalog_refused||capture_failed)fault_q<=1;
    else if(!gate_owned)state<=FINISHED;
   end
  end
 end
endmodule
