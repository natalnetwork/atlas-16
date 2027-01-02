// OfficeOpen source-only, relative HPS-only AOW3 witness access. Not a
// physical Avalon address, guest command, file operation or permission.
// A trusted HPS context supplies actual tags; only nonce is writable.
// While HPS reads the fixed response words, the CDC response is held
// unconsumed so a synchronized CPU loss still masks the sample. The
// host must verify status before/after, exact nonce, and independently
// observe current live authority and mailbox/receipt before use.
module atlas_native_office_open_witness_window(
 input logic h_clk,c_clk,reset,h_access,h_grant_live,
 input logic [63:0] h_boot,h_lease,
 input logic [15:0] h_owner,
 input logic [31:0] h_request_id,h_epoch,
 input logic [4:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,h_drained,c_drained,
 output wire h_nonce_fresh,c_nonce_fresh,
 input logic c_grant_live,c_mailbox_armed,c_mailbox_fenced,
 input logic [63:0] c_boot,c_lease,
 input logic [15:0] c_owner,
 input logic [31:0] c_request_id,c_witness_request_id,c_version,c_delivered_id,c_epoch,
 input logic [2:0] c_state,c_scope,
 input logic [7:0] c_profile,c_flags,
 input logic [15:0] c_session,c_freeze,c_total,c_offset,c_count,
 input logic c_receiving,c_verified,c_exclusive,c_scrubbed,
 input logic [31:0] c_candidate_crc
);
 localparam [4:0] CAP=0,STATUS=1,GO=2,ECHO=3,DATA_FIRST=4,DATA_LAST=16,ACK=17;
 localparam [1:0] IDLE=0,OFFER=1,WAIT_REPLY=2,RESULT=3;
 (* async_reg = "true" *) logic [1:0] h_release;
 wire up=h_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;
  else h_release<={h_release[0],1'b1};
 end
 logic [1:0] state;
 logic fault,abandoned;
 logic [63:0] qboot,qlease;
 logic [15:0] qowner;
 logic [31:0] qid,qnonce,qepoch;
 wire cdc_req_valid,cdc_req_ready,cdc_rsp_valid,cdc_rsp_ready,cdc_rsp_ok,cdc_h_drained;
 wire [31:0] cdc_nonce;
 wire cdc_h_fresh;
 wire [409:0] sample;
 wire accessible=!reset&&up&&h_access;
 wire context_live=h_grant_live&&h_boot!=0&&h_lease!=0&&h_owner!=0&&h_request_id!=0&&h_epoch!=0;
 wire matching=context_live&&h_boot==qboot&&h_lease==qlease&&h_owner==qowner&&h_request_id==qid&&h_epoch==qepoch;
 wire ready=accessible&&!fault&&state==IDLE&&context_live&&cdc_req_ready;
 wire busy=accessible&&!fault&&(state==OFFER||state==WAIT_REPLY);
 wire valid=accessible&&!fault&&!abandoned&&state==RESULT&&cdc_rsp_valid;
 wire ok=valid&&matching&&cdc_rsp_ok&&cdc_nonce==qnonce;
 wire write_access=accessible&&avs_write&&!avs_read&&avs_byteenable==4'b1111;
 wire go=write_access&&avs_address==GO&&ready&&avs_writedata!=0;
 wire ack=write_access&&avs_address==ACK&&valid&&avs_writedata==qnonce;
 wire bad_write=accessible&&avs_write&&!go&&!ack;
 wire withdraw=state!=IDLE&&(!h_access||abandoned||fault||bad_write);
 assign cdc_req_valid=accessible&&!fault&&!abandoned&&state==OFFER;
 // A denied, abandoned or faulty result drains without making any data
 // visible. If the CPU clock is stopped, common reset is the recovery.
 assign cdc_rsp_ready=(ack||withdraw)&&(state==WAIT_REPLY||state==RESULT);
 assign h_drained=!reset&&up&&state==IDLE&&cdc_h_drained;
 // A GO staged but never reaching CDC or any malformed bus write must
 // not be mistaken for an unused freshly reset transport.
 assign h_nonce_fresh=h_drained&&cdc_h_fresh&&qnonce==0&&!fault;
 assign avs_waitrequest=1'b0; // fixed local register access, no bus hang
 wire [415:0] words={6'd0,sample};
 always_comb begin
  avs_readdata=0;
  if(accessible&&avs_read&&!avs_write&&avs_byteenable==4'b1111)begin
   case(avs_address)
    CAP:avs_readdata=32'h33574f41; // AOW3, little-endian bytes
    STATUS:avs_readdata={26'd0,context_live,fault,ok,valid,busy,ready};
    ECHO:avs_readdata=valid?cdc_nonce:0;
    default:if(avs_address>=DATA_FIRST&&avs_address<=DATA_LAST&&ok)
      avs_readdata=words[32*(avs_address-DATA_FIRST)+:32];
   endcase
  end
 end
 always_ff @(posedge h_clk)begin
  if(!up)begin state<=IDLE;fault<=0;abandoned<=0;qboot<=0;qlease<=0;qowner<=0;qid<=0;qnonce<=0;qepoch<=0;end
  else begin
   if(bad_write||(state!=IDLE&&!h_access))begin fault<=1;abandoned<=1;end
   case(state)
    IDLE:if(go)begin
     qboot<=h_boot;qlease<=h_lease;qowner<=h_owner;qid<=h_request_id;qnonce<=avs_writedata;qepoch<=h_epoch;
     abandoned<=0;state<=OFFER;
    end
    OFFER:if(withdraw)begin
     // If the request did reach the mailbox on this edge, consume its
     // reply under withdrawal rather than declaring a false drain.
     if(cdc_req_valid&&cdc_req_ready)state<=WAIT_REPLY;
     else state<=IDLE;
    end else if(cdc_req_valid&&cdc_req_ready)state<=WAIT_REPLY;
    WAIT_REPLY:if(cdc_rsp_valid)begin
     if(cdc_rsp_ready)state<=IDLE;else state<=RESULT;
    end
    RESULT:if(cdc_rsp_valid&&cdc_rsp_ready)state<=IDLE;
    default:begin state<=IDLE;fault<=1;abandoned<=1;end
   endcase
  end
 end
 atlas_native_office_open_witness_cdc crossing(
  .h_clk(h_clk),.c_clk(c_clk),.reset(reset),.h_grant_live(h_grant_live&&h_access&&!fault),
  .h_boot(h_boot),.h_lease(h_lease),.h_owner(h_owner),.h_request_id(h_request_id),.h_epoch(h_epoch),
  .h_req_valid(cdc_req_valid),.h_req_ready(cdc_req_ready),
  .query_boot(qboot),.query_lease(qlease),.query_owner(qowner),.query_request_id(qid),.query_nonce(qnonce),
  .h_rsp_valid(cdc_rsp_valid),.h_rsp_ready(cdc_rsp_ready),.h_rsp_ok(cdc_rsp_ok),.h_rsp_nonce(cdc_nonce),
  .h_rsp_sample(sample),.h_drained(cdc_h_drained),.c_drained(c_drained),
  .h_nonce_fresh(cdc_h_fresh),.c_nonce_fresh(c_nonce_fresh),
  .c_grant_live(c_grant_live),.c_mailbox_armed(c_mailbox_armed),.c_mailbox_fenced(c_mailbox_fenced),
  .c_boot(c_boot),.c_lease(c_lease),.c_owner(c_owner),
  .c_request_id(c_request_id),.c_witness_request_id(c_witness_request_id),.c_version(c_version),.c_delivered_id(c_delivered_id),.c_epoch(c_epoch),
  .c_state(c_state),.c_scope(c_scope),.c_profile(c_profile),.c_flags(c_flags),
  .c_session(c_session),.c_freeze(c_freeze),.c_total(c_total),.c_offset(c_offset),.c_count(c_count),
  .c_receiving(c_receiving),.c_verified(c_verified),.c_exclusive(c_exclusive),.c_scrubbed(c_scrubbed),.c_candidate_crc(c_candidate_crc)
 );
endmodule
