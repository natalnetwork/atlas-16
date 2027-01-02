// ADR1 source-only trusted lifecycle supervisor. Independent synchronized
// drain/cleanup/result witnesses are INPUTS, not guest or HPS MMIO flags.
// An accepted stage release, terminal modal ACK, and actual notice clear
// are distinct, ordered facts. No file authority or physical map.
module atlas_office_dialog_rearm #(parameter bit RESULT_DRAIN_REQUIRED=0)(
 input logic clk,reset,epoch_live,context_live,session_begin,notice_pending,
 input logic [253:0] context_value,
 input logic stage_page_verified,modal_release_allowed,choice_ack_accepted,modal_cleaned,native_clean,gate_free,
 input logic aoi_h_drained,aoi_c_drained,adp_h_drained,adp_c_drained,participant_fault,
 // HPS closed AND drained is one synchronized witness, not a stale
 // idle flag. CPU-side drain is local. Remain closed until rearm.
 input logic aor_h_closed_drained,aor_c_drained,
 output wire result_ack_ready,
 output wire stage_release,notice_ack,rearm,fault,busy,
 output wire [31:0] notice_ack_serial
);
 localparam [2:0] IDLE=0,ACTIVE=1,RELEASED=2,WAIT_DRAIN=3,ACK_SENT=4;
 logic [2:0] state;
 logic [253:0] bound;
 logic [63:0] epoch_boot,epoch_generation;
 logic epoch_set,fault_q;
 logic [31:0] serial_high,ticket_high;
 wire [63:0] boot,generation;
 wire [15:0] owner,keyseq;
 wire [7:0] profile,mode;
 wire bank,save;
 wire [31:0] serial,ticket;
 wire [8:0] first;
 wire [2:0] rows;
 assign {boot,generation,owner,profile,mode,bank,save,serial,ticket,first,rows,keyseq}=context_value;
 wire epoch_ok=epoch_live&&boot!=0&&generation!=0&&(!epoch_set||(boot==epoch_boot&&generation==epoch_generation));
 wire valid=context_live&&notice_pending&&epoch_ok&&owner!=0&&profile>=1&&profile<=3&&mode==2&&
   serial!=0&&ticket!=0&&first<=252&&first[1:0]==0&&rows<=4&&({1'b0,first}+{7'd0,rows})<=256&&(rows!=0||first==0);
 wire match=valid&&context_value==bound;
 wire result_drained=!RESULT_DRAIN_REQUIRED||(aor_h_closed_drained&&aor_c_drained);
 wire drained=aoi_h_drained&&aoi_c_drained&&adp_h_drained&&adp_c_drained&&result_drained;
 wire cleanup=native_clean&&gate_free;
 assign result_ack_ready=!reset&&!fault_q&&!participant_fault&&state==RELEASED&&cleanup&&match&&result_drained;
 wire valid_terminal=result_ack_ready&&choice_ack_accepted&&modal_cleaned;
 wire start_ok=state==IDLE&&session_begin&&valid&&!gate_free&&serial>serial_high&&ticket>ticket_high&&!choice_ack_accepted;
 wire ending=state==WAIT_DRAIN||state==ACK_SENT;
 wire holding=state!=IDLE;
 wire bad=participant_fault||(!epoch_ok&&epoch_set)||
   (state==IDLE&&((session_begin&&!start_ok)||choice_ack_accepted))||
   (holding&&(session_begin||(state==ACTIVE&&gate_free)||(state==RELEASED&&gate_free&&!native_clean)||(state!=ACK_SENT&&!match)||(state==ACK_SENT&&notice_pending&&!match)||
      (choice_ack_accepted&&!valid_terminal)||(ending&&(!cleanup||!result_drained))||(state==ACK_SENT&&!drained)));
 assign busy=!reset&&holding;
 assign fault=!reset&&fault_q;
 assign stage_release=!reset&&!fault_q&&!bad&&state==ACTIVE&&match&&stage_page_verified&&modal_release_allowed;
 assign notice_ack=!reset&&!fault_q&&!bad&&state==WAIT_DRAIN&&match&&cleanup&&drained;
 assign notice_ack_serial=notice_ack?serial_high:0;
 assign rearm=!reset&&!fault_q&&!bad&&state==ACK_SENT&&!notice_pending&&cleanup&&drained&&epoch_ok;
 always_ff @(posedge clk) begin
  if(reset)begin state<=IDLE;bound<=0;epoch_boot<=0;epoch_generation<=0;epoch_set<=0;fault_q<=0;serial_high<=0;ticket_high<=0;end
  else if(!fault_q)begin
   if(bad)fault_q<=1;
   else if(start_ok)begin
    state<=ACTIVE;bound<=context_value;serial_high<=serial;ticket_high<=ticket;
    epoch_boot<=boot;epoch_generation<=generation;epoch_set<=1;
   end else if(stage_release)state<=RELEASED;
   else if(valid_terminal)state<=WAIT_DRAIN;
   else if(notice_ack)state<=ACK_SENT;
   else if(rearm)begin state<=IDLE;bound<=0;end
  end
 end
endmodule
