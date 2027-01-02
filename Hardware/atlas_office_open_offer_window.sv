// Source-only private relative selected C-job staging window.
// No physical address map, guest permission, or data-transfer grant.
// The 12 words are low-first {30'b0, context[225:0], grant[127:0]}.
// GO only after an exact, ordered, full-width staging sequence. ACK merely
// consumes a historical scheduler-admission response; it grants no file I/O.
module atlas_office_open_offer_window(
 input logic h_clk,c_clk,reset,h_access,h_live,
 input logic [225:0] h_context,
 input logic [127:0] h_grant,
 input logic [3:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,h_drained,c_drained,h_joint_drained,h_fenced,c_fenced,c_revoke,
 input logic c_live,
 input logic [225:0] c_context,
 input logic [127:0] c_grant,
 input logic c_scheduler_ready,c_scheduler_accepted,
 output wire c_offer_valid,
 output wire [225:0] c_offer_context,
 output wire [127:0] c_offer_grant
);
 localparam [3:0] CAP=0,STATUS=1,FIRST=2,LAST=13,GO=14,ACK=15;
 localparam [1:0] IDLE=0,OFFER=1,WAIT_REPLY=2,RESULT=3;
 (* async_reg = "true" *) logic [1:0] release_h;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)release_h<=0;else release_h<={release_h[0],1'b1};
 end
 wire up=release_h[1];
 logic [1:0] state;
 logic [3:0] count;
 logic [383:0] staged;
 logic [353:0] snapshot;
 logic [31:0] nonce,last_nonce;
 logic fault;
 wire accessible=!reset&&up&&h_access;
 wire matching=h_live&&snapshot=={h_context,h_grant};
 wire active=count!=0||state!=IDLE;
 wire cr_ready,cr_denied,cr_valid,cr_ok,cr_drained,cr_joint,cr_fenced;
 wire [31:0] cr_nonce;
 wire valid=accessible&&!fault&&!cr_fenced&&state==RESULT&&cr_valid&&matching;
 wire ok=valid&&cr_ok&&cr_nonce==nonce;
 wire ready=accessible&&!fault&&!cr_fenced&&h_live&&state==IDLE&&count==0&&cr_joint;
 wire armed=accessible&&!fault&&!cr_fenced&&state==IDLE&&count==12&&matching&&staged=={30'd0,snapshot};
 wire busy=accessible&&!fault&&!cr_fenced&&(state==OFFER||state==WAIT_REPLY);
 wire write_full=accessible&&avs_write&&!avs_read&&avs_byteenable==4'b1111;
 wire stage=write_full&&state==IDLE&&!fault&&!cr_fenced&&h_live&&count<12&&
     avs_address>=FIRST&&avs_address<=LAST&&avs_address==count+FIRST&&
     ((count==0&&ready)||(count!=0&&matching));
 wire go=write_full&&avs_address==GO&&armed&&avs_writedata!=0&&avs_writedata>last_nonce;
 wire ack=write_full&&avs_address==ACK&&ok&&avs_writedata==nonce;
 wire bad_write=accessible&&avs_write&&!stage&&!go&&!ack;
 wire abort_active=active&&(!h_access||!matching||fault||cr_fenced||bad_write||cr_denied);
 wire withdraw=abort_active||bad_write;
 wire cr_req=accessible&&!fault&&!cr_fenced&&!bad_write&&matching&&state==OFFER;
 wire cr_take=(state==WAIT_REPLY||state==RESULT)&&(ack||withdraw);
 assign avs_waitrequest=0;
 assign h_fenced=!reset&&up&&(fault||cr_fenced||(active&&(!h_access||!matching)));
 assign h_drained=!reset&&up&&state==IDLE&&count==0&&cr_drained;
 assign h_joint_drained=h_drained&&cr_joint;
 always_comb begin
  avs_readdata=0;
  if(accessible&&avs_read&&!avs_write&&avs_byteenable==4'b1111)case(avs_address)
   CAP:avs_readdata=32'h31474f41; // AOG1 (selected OPEN offer window)
   STATUS:avs_readdata={26'd0,armed,h_fenced,valid,ok,busy,ready};
   GO:avs_readdata=valid?cr_nonce:0;
   default:avs_readdata=0;
  endcase
 end
 always_ff @(posedge h_clk)begin
  if(!up)begin state<=IDLE;count<=0;staged<=0;snapshot<=0;nonce<=0;last_nonce<=0;fault<=0;end
  else begin
   if(withdraw)begin fault<=1;count<=0;staged<=0;end
   case(state)
    IDLE:if(stage)begin
     if(count==0)snapshot<={h_context,h_grant};
     staged[count*32+:32]<=avs_writedata;count<=count+1;
    end else if(go)begin nonce<=avs_writedata;last_nonce<=avs_writedata;state<=OFFER;end
    OFFER:if(withdraw)begin
     if(cr_req&&cr_ready)state<=WAIT_REPLY;else state<=IDLE;
    end else if(cr_req&&cr_ready)state<=WAIT_REPLY;
    WAIT_REPLY:if(cr_valid)begin
     if(cr_take)begin state<=IDLE;count<=0;staged<=0;end else state<=RESULT;
    end
    RESULT:if(cr_valid&&cr_take)begin state<=IDLE;count<=0;staged<=0;end
    default:begin state<=IDLE;count<=0;staged<=0;fault<=1;end
   endcase
  end
 end
 atlas_office_open_offer_cdc crossing(
  .h_clk(h_clk),.c_clk(c_clk),.reset(reset),
  .h_live(h_access&&h_live&&!fault&&(!active||matching)),
  .h_context(h_context),.h_grant(h_grant),.h_req_valid(cr_req),.h_req_ready(cr_ready),.h_req_denied(cr_denied),.h_nonce(nonce),
  .h_rsp_valid(cr_valid),.h_rsp_ok(cr_ok),.h_rsp_ready(cr_take),.h_rsp_nonce(cr_nonce),
  .h_drained(cr_drained),.c_drained(c_drained),.h_joint_drained(cr_joint),.h_fenced(cr_fenced),.c_fenced(c_fenced),.c_revoke(c_revoke),
  .c_live(c_live),.c_context(c_context),.c_grant(c_grant),.c_scheduler_ready(c_scheduler_ready),.c_scheduler_accepted(c_scheduler_accepted),
  .c_offer_valid(c_offer_valid),.c_offer_context(c_offer_context),.c_offer_grant(c_offer_grant));
endmodule
