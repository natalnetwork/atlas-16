// AOL1: source-only, CPU-domain one-shot read-only scheduler admission.
// Inputs are independently qualified by the trusted controller; this unit
// does NOT create a grant, prove CDC, assign physical addresses, change PC,
// or authorize a storage request. Gate the native receiver with its exact
// accepted entry and active lifetime in a future linked top.
module atlas_office_open_scheduler #(
 parameter integer READ_PC=-1,ENTRY_PC=-1,BASE=-1,WAIT_LIMIT=268435456,
 ACTOR_BASE=-1,ACTOR_ENTRY_PC=-1,ACTOR_RETURN_PC=-1
)(
 input logic clk,reset,core_live,post_rearmed,gate_free,result_closed,grant_live,dispatch_selected,
 input logic [225:0] live_context, // boot64, generation64, owner16, profile8, mode8, bank, save, serial32, ticket32
 input logic [127:0] live_grant,   // independently admitted lease64, transport epoch32, native version32
 input logic offer_valid,
 input logic [225:0] offer_context,
 input logic [127:0] offer_grant,
 output wire offer_ready,
 output logic offer_accepted,
 input logic cpu_retire,cpu_ri,cpu_wi,irq_context,
 input logic [14:0] cpu_pc,
 input logic [2:0] cpu_page,
 input logic [15:0] cpu_addr,
 output wire [15:0] cpu_rdata,
 output wire entry_permit,
 output logic entry_accepted,
 output wire operation_active,
 output wire [15:0] actor_rdata,
 output wire actor_read,receiver_live,
 input logic delivered,
 input logic [225:0] delivery_context,
 input logic [127:0] delivery_grant,
 input logic withdrawn,drained,
 output wire fault,revoke_request
);
 localparam bit ACTOR_ENABLED=ACTOR_BASE>=16384&&ACTOR_BASE<32768&&ACTOR_BASE!=BASE&&
   ACTOR_ENTRY_PC>=24576&&ACTOR_ENTRY_PC<32768&&ACTOR_RETURN_PC>ACTOR_ENTRY_PC&&ACTOR_RETURN_PC<32768;
 localparam bit ACTOR_CONFIG=ACTOR_ENABLED||(ACTOR_BASE==-1&&ACTOR_ENTRY_PC==-1&&ACTOR_RETURN_PC==-1);
 logic actor_entry_seen,actor_return_seen;
 localparam bit CONFIGURED=ACTOR_CONFIG&&READ_PC>=0&&READ_PC+2<24576&&ENTRY_PC>=0&&ENTRY_PC<24576&&
   (ENTRY_PC<READ_PC||ENTRY_PC>READ_PC+2)&&BASE>=16384&&BASE<32768&&WAIT_LIMIT>=4;
 typedef enum logic [2:0] {IDLE,OFFER,BRANCH_A,BRANCH_J,ENTRY,ACTIVE,COMPLETE,FENCED} phase_t;
 phase_t state;
 logic [225:0] held_ctx;
 logic [127:0] held_grant;
 logic [31:0] serial_high,ticket_high,version_high,epoch_high,wait_count;
 logic [63:0] lease_high;
 // This first isolated controller retains one exact owner/profile/boot
 // across jobs. New owners require an independently coordinated reset.
 logic [159:0] domain_high; // context upper bits before bank/save/serial/ticket
 wire [159:0] offer_domain=offer_context[225:66];
 wire offer_shape=offer_context[225:162]!=0&&offer_context[161:98]!=0&&offer_context[97:82]!=0&&
   offer_context[81:74]>=1&&offer_context[81:74]<=3&&offer_context[73:66]==2&&!offer_context[64]&&
   offer_context[63:32]!=0&&offer_context[31:0]!=0&&offer_grant[127:64]!=0&&offer_grant[63:32]!=0&&
   offer_grant[31:0]!=0&&offer_grant[31:0]<=32767;
 wire monotone=offer_context[63:32]>serial_high&&offer_context[31:0]>ticket_high&&offer_grant[127:64]>lease_high&&
   offer_grant[63:32]>epoch_high&&offer_grant[31:0]>version_high&&(!serial_high||offer_domain==domain_high);
 wire base_live=CONFIGURED&&core_live&&!reset;
 wire qualified=base_live&&post_rearmed&&gate_free&&result_closed&&grant_live&&dispatch_selected&&!withdrawn;
 wire held_live=qualified&&live_context==held_ctx&&live_grant==held_grant;
 wire retiring=cpu_retire&&!irq_context&&cpu_page==0;
 wire exact_read=retiring&&cpu_ri&&!cpu_wi&&cpu_pc==15'(READ_PC)&&cpu_addr==16'(BASE);
 wire pure_retire=retiring&&!cpu_ri&&!cpu_wi;
 wire timeout=wait_count>=32'(WAIT_LIMIT-1);
 wire active_live=base_live&&grant_live&&!withdrawn&&live_grant==held_grant&&
   live_context[225:66]==held_ctx[225:66]&&live_context[64:0]==held_ctx[64:0];
 assign offer_ready=base_live&&state==IDLE;
 assign cpu_rdata=(state==OFFER&&held_live&&exact_read&&!timeout)?16'd1:16'd0;
 assign entry_permit=state==ENTRY&&held_live&&!timeout&&pure_retire&&cpu_pc==15'(ENTRY_PC);
 assign operation_active=state==ACTIVE||state==COMPLETE;
 // Scope input for the separately checked native receiver. Combinational
 // loss masking does not wait for the registered fence.
 assign receiver_live=entry_permit||((state==ACTIVE||state==COMPLETE)&&active_live);
 wire actor_attempt=ACTOR_ENABLED&&cpu_retire&&cpu_addr==16'(ACTOR_BASE)&&(cpu_ri||cpu_wi);
 assign actor_read=state==ACTIVE&&active_live&&actor_attempt&&cpu_ri&&!cpu_wi&&!irq_context&&cpu_page==2&&
    ((!actor_entry_seen&&cpu_pc==15'(ACTOR_ENTRY_PC))||(actor_entry_seen&&!actor_return_seen&&cpu_pc==15'(ACTOR_RETURN_PC)));
 assign actor_rdata=actor_read?16'd1:16'd0;
 assign fault=state==FENCED;
 assign revoke_request=fault;
 always_ff @(posedge clk)begin
  if(reset)begin
   state<=IDLE;held_ctx<=0;held_grant<=0;domain_high<=0;serial_high<=0;ticket_high<=0;
   lease_high<=0;epoch_high<=0;version_high<=0;wait_count<=0;offer_accepted<=0;entry_accepted<=0;actor_entry_seen<=0;actor_return_seen<=0;
  end else begin
   offer_accepted<=0;entry_accepted<=0;
   if(!base_live&&state!=IDLE)state<=FENCED;
   else case(state)
    IDLE:begin
     wait_count<=0;
     if(offer_valid&&offer_ready)begin
      if(qualified&&offer_shape&&monotone&&offer_context==live_context&&offer_grant==live_grant)begin
       // Spend identity at offer admission, not after native execution.
       held_ctx<=offer_context;held_grant<=offer_grant;domain_high<=offer_domain;
       serial_high<=offer_context[63:32];ticket_high<=offer_context[31:0];
       lease_high<=offer_grant[127:64];epoch_high<=offer_grant[63:32];version_high<=offer_grant[31:0];
       offer_accepted<=1;state<=OFFER;actor_entry_seen<=0;actor_return_seen<=0;
      end else state<=FENCED;
     end
    end
    OFFER:begin
     if(!held_live||timeout)state<=FENCED;
     else if(exact_read)begin state<=BRANCH_A;wait_count<=0;end
     else wait_count<=wait_count+1'b1;
    end
    BRANCH_A,BRANCH_J,ENTRY:begin
     if(!held_live||timeout)state<=FENCED;
     else if(cpu_retire)begin
      if(!pure_retire)state<=FENCED;
      else if(state==BRANCH_A&&cpu_pc==15'(READ_PC+1))state<=BRANCH_J;
      else if(state==BRANCH_J&&cpu_pc==15'(READ_PC+2))state<=ENTRY;
      else if(entry_permit)begin state<=ACTIVE;entry_accepted<=1;end
      else state<=FENCED;
      wait_count<=0;
     end else wait_count<=wait_count+1'b1;
    end
    ACTIVE:begin
     // Independent receiver owns the operation deadline and per-frame
     // validation. Bank may toggle only in the separately checked import.
     if(!active_live)state<=FENCED;
     else if(actor_attempt&&!actor_read)state<=FENCED;
     else if(actor_read)begin
      if(!actor_entry_seen)actor_entry_seen<=1;
      else actor_return_seen<=1;
     end else if(delivered)begin
      if((!ACTOR_ENABLED||(actor_entry_seen&&actor_return_seen))&&gate_free&&live_context[65]!=held_ctx[65]&&delivery_context==held_ctx&&delivery_grant==held_grant)state<=COMPLETE;
      else state<=FENCED;
     end
    end
    COMPLETE:begin
     // Neither a delivered token alone nor an ACK alone allows reuse.
     if((withdrawn&&grant_live)||(grant_live&&!active_live))state<=FENCED;
     else if(withdrawn&&drained&&!grant_live&&gate_free&&result_closed)begin
      held_ctx<=0;held_grant<=0;state<=IDLE;
     end
    end
    FENCED:state<=FENCED;
    default:state<=FENCED;
   endcase
  end
 end
endmodule
