// Relative HPS-only read-only AOR1 result observation. GO captures the
// independently supplied exact context, not any guest-supplied authority.
// ACK consumes only the transport reply, never the native result.
module atlas_native_office_result_window(
 input logic h_clk,c_clk,reset,h_access,h_live,
 input logic [225:0] h_context,
 input logic [3:0] avs_address,avs_byteenable,
 input logic avs_read,avs_write,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh,h_closed_drained,h_fenced,
 input logic c_live,c_notice_pending,c_result_pending,c_native_clean,c_gate_free,
 input logic [225:0] c_context,c_result_context,
 input logic c_canceled,
 input logic [8:0] c_index
);
 localparam [3:0] CAP=0,STATUS=1,GO=2,ECHO=3,DATA_FIRST=4,DATA_LAST=11,ACK=12;
 localparam [1:0] IDLE=0,OFFER=1,WAIT_REPLY=2,RESULT=3;
 (* async_reg = "true" *) logic [1:0] release_sync;
 wire up=release_sync[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)release_sync<=0;else release_sync<={release_sync[0],1'b1};
 end
 logic [1:0] state;
 logic fault,abandoned,used;
 logic [225:0] qcontext;
 logic [31:0] qnonce;
 wire context_live=h_live&&h_context[225:162]!=0&&h_context[161:98]!=0&&h_context[97:82]!=0&&
  h_context[81:74]>=1&&h_context[81:74]<=3&&h_context[73:66]==2&&h_context[63:32]!=0&&h_context[31:0]!=0;
 wire matching=context_live&&qcontext==h_context;
 wire accessible=!reset&&up&&h_access;
 wire cdc_req_ready,cdc_rsp_valid,cdc_rsp_ok,cdc_h_drained,cdc_h_fresh;
 wire [31:0] cdc_nonce;wire [235:0] sample;
 wire ready=accessible&&!fault&&state==IDLE&&context_live&&cdc_req_ready;
 wire busy=accessible&&!fault&&(state==OFFER||state==WAIT_REPLY);
 wire valid=accessible&&!fault&&!abandoned&&state==RESULT&&cdc_rsp_valid;
 wire ok=valid&&matching&&cdc_rsp_ok&&cdc_nonce==qnonce;
 wire full_write=accessible&&avs_write&&!avs_read&&avs_byteenable==4'b1111;
 wire go=full_write&&avs_address==GO&&ready&&avs_writedata!=0;
 wire ack=full_write&&avs_address==ACK&&valid&&matching&&avs_writedata==qnonce;
 wire bad_write=accessible&&avs_write&&!go&&!ack;
 wire withdraw=state!=IDLE&&(!h_access||!matching||abandoned||fault||bad_write);
 wire cdc_req_valid=accessible&&!fault&&!abandoned&&matching&&state==OFFER;
 wire cdc_rsp_ready=(ack||withdraw)&&(state==WAIT_REPLY||state==RESULT);
 assign avs_waitrequest=1'b0;
 assign h_drained=!reset&&up&&state==IDLE&&cdc_h_drained;
 assign h_closed_drained=h_drained&&!h_access&&!fault;
 assign h_fenced=!reset&&up&&fault;
 assign h_nonce_fresh=h_drained&&cdc_h_fresh&&!used&&!fault;
 wire [255:0] words={20'd0,sample};
 always_comb begin
  avs_readdata=0;
  if(accessible&&avs_read&&!avs_write&&avs_byteenable==4'b1111)begin
   case(avs_address)
    CAP:avs_readdata=32'h31524f41; // AOR1
    STATUS:avs_readdata={26'd0,context_live,fault,ok,valid,busy,ready};
    ECHO:avs_readdata=valid?cdc_nonce:0;
    default:if(avs_address>=DATA_FIRST&&avs_address<=DATA_LAST&&ok)
     avs_readdata=words[32*(avs_address-DATA_FIRST)+:32];
   endcase
  end
 end
 always_ff @(posedge h_clk)begin
  if(!up)begin state<=IDLE;fault<=0;abandoned<=0;used<=0;qcontext<=0;qnonce<=0;end
  else begin
   if(bad_write||(state!=IDLE&&(!h_access||!matching)))begin fault<=1;abandoned<=1;end
   case(state)
    IDLE:if(go)begin qcontext<=h_context;qnonce<=avs_writedata;used<=1;abandoned<=0;state<=OFFER;end
    OFFER:if(withdraw)begin if(cdc_req_valid&&cdc_req_ready)state<=WAIT_REPLY;else state<=IDLE;end
          else if(cdc_req_valid&&cdc_req_ready)state<=WAIT_REPLY;
    WAIT_REPLY:if(cdc_rsp_valid)begin if(cdc_rsp_ready)state<=IDLE;else state<=RESULT;end
    RESULT:if(cdc_rsp_valid&&cdc_rsp_ready)state<=IDLE;
    default:begin state<=IDLE;fault<=1;abandoned<=1;end
   endcase
  end
 end
 atlas_native_office_result_cdc crossing(
  .h_clk(h_clk),.c_clk(c_clk),.reset(reset),.h_live(h_access&&!fault&&matching),.h_context(h_context),
  .h_req_valid(cdc_req_valid),.h_req_ready(cdc_req_ready),.h_query_nonce(qnonce),
  .h_rsp_valid(cdc_rsp_valid),.h_rsp_ready(cdc_rsp_ready),.h_rsp_ok(cdc_rsp_ok),.h_rsp_nonce(cdc_nonce),.h_rsp_sample(sample),
  .h_drained(cdc_h_drained),.c_drained(c_drained),.h_nonce_fresh(cdc_h_fresh),.c_nonce_fresh(c_nonce_fresh),
  .c_live(c_live),.c_notice_pending(c_notice_pending),.c_result_pending(c_result_pending),.c_native_clean(c_native_clean),.c_gate_free(c_gate_free),
  .c_context(c_context),.c_result_context(c_result_context),.c_canceled(c_canceled),.c_index(c_index)
 );
endmodule
