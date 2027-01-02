// ADP1 source-only private relative HPS catalog staging window.
// No physical address or guest permission. ACK consumes one transport
// reply; it is not a native capture acknowledgement or file grant.
module atlas_office_dialog_page_window(
 input logic h_clk,c_clk,reset,h_access,h_live,c_live,
 input logic [253:0] h_context,c_context,
 input logic [2:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,h_drained,c_drained,h_fresh,c_fresh,h_fenced,c_fault,c_revoked,
 input logic cpu_scope_live,cpu_req_valid,
 input logic [6:0] cpu_index,
 output wire cpu_req_ready,cpu_rsp_valid,
 input logic cpu_rsp_ready,
 output wire [15:0] cpu_rsp_data,
 input logic cpu_capture_verified,cpu_release,
 output wire cpu_complete,cpu_page_verified
);
 localparam [2:0] CAP=0,STATUS=1,CMD=2,GO=3,ECHO=4,REPLY=5,ACK=6;
 localparam [1:0] IDLE=0,OFFER=1,WAIT_REPLY=2,RESULT=3;
 (* async_reg = "true" *) logic [1:0] h_release;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 wire up=h_release[1];
 logic [1:0] state;
 logic staged,fault,abandoned;
 logic [253:0] qcontext;
 logic [31:0] qcmd,qnonce;
 wire matching=h_live&&qcontext==h_context;
 wire accessible=!reset&&up&&h_access;
 wire cross_ready,cross_denied,cross_valid,cross_ok,cross_drained,cross_fresh,cross_fenced;
 wire [2:0] cross_op;wire [6:0] cross_index;
 wire [15:0] cross_data;wire [31:0] cross_nonce;
 wire ready=accessible&&!fault&&!cross_fenced&&state==IDLE&&!staged&&h_live;
 wire armed=accessible&&!fault&&!cross_fenced&&state==IDLE&&staged&&matching;
 wire busy=accessible&&!fault&&!cross_fenced&&(state==OFFER||state==WAIT_REPLY);
 wire valid=accessible&&!fault&&!cross_fenced&&!abandoned&&state==RESULT&&cross_valid;
 wire ok=valid&&matching&&cross_ok&&cross_nonce==qnonce&&cross_op==qcmd[2:0]&&cross_index==qcmd[14:8];
 wire full_write=accessible&&avs_write&&!avs_read&&avs_byteenable==4'b1111;
 wire valid_cmd=(avs_writedata&32'h000080f8)==0&&avs_writedata[2:0]>=1&&avs_writedata[2:0]<=4;
 wire stage=full_write&&avs_address==CMD&&ready&&valid_cmd;
 wire go=full_write&&avs_address==GO&&armed&&avs_writedata!=0;
 wire ack=full_write&&avs_address==ACK&&valid&&avs_writedata==qnonce;
 wire bad_write=accessible&&avs_write&&!stage&&!go&&!ack;
 wire withdraw=state!=IDLE&&(!h_access||!matching||abandoned||fault||cross_fenced||bad_write||cross_denied);
 wire cross_req=accessible&&!fault&&!abandoned&&matching&&!cross_fenced&&state==OFFER;
 wire cross_rsp_ready=(ack||withdraw)&&(state==WAIT_REPLY||state==RESULT);
 assign h_fenced=!reset&&up&&(fault||cross_fenced);
 assign h_drained=!reset&&up&&state==IDLE&&!staged&&cross_drained;
 assign h_fresh=h_drained&&!h_fenced&&cross_fresh;
 assign avs_waitrequest=1'b0;
 always_comb begin
  avs_readdata=0;
  if(accessible&&avs_read&&!avs_write&&avs_byteenable==4'b1111)begin
   case(avs_address)
    CAP:avs_readdata=32'h31504441; // ADP1
    STATUS:avs_readdata={25'd0,armed,h_live,h_fenced,ok,valid,busy,ready};
    ECHO:avs_readdata=valid?cross_nonce:0;
    REPLY:avs_readdata=ok?{cross_data,1'b0,cross_index,5'd0,cross_op}:0;
    default:avs_readdata=0;
   endcase
  end
 end
 always_ff @(posedge h_clk)begin
  if(!up)begin state<=IDLE;staged<=0;fault<=0;abandoned<=0;qcontext<=0;qcmd<=0;qnonce<=0;end
  else begin
   if(bad_write||((staged||state!=IDLE)&&(!h_access||!matching||cross_fenced||cross_denied)))begin
    fault<=1;abandoned<=1;staged<=0;
   end
   case(state)
    IDLE:if(stage)begin staged<=1;qcontext<=h_context;qcmd<=avs_writedata;end
      else if(go)begin staged<=0;qnonce<=avs_writedata;abandoned<=0;state<=OFFER;end
    OFFER:if(withdraw)begin
     if(cross_req&&cross_ready)state<=WAIT_REPLY;else state<=IDLE;
    end else if(cross_req&&cross_ready)state<=WAIT_REPLY;
    WAIT_REPLY:if(cross_valid)begin
     if(cross_rsp_ready)state<=IDLE;else state<=RESULT;
    end
    RESULT:if(cross_valid&&cross_rsp_ready)state<=IDLE;
    default:begin state<=IDLE;fault<=1;abandoned<=1;end
   endcase
  end
 end
 atlas_office_dialog_page_cdc crossing(
  .h_clk(h_clk),.c_clk(c_clk),.reset(reset),
  .h_live(h_access&&h_live&&!fault&&((state==IDLE&&!staged)||matching)),.c_live(c_live),
  .h_context(h_context),.c_context(c_context),
  .h_req_valid(cross_req),.h_req_ready(cross_ready),.h_req_denied(cross_denied),
  .h_req_op(qcmd[2:0]),.h_req_index(qcmd[14:8]),.h_req_data(qcmd[31:16]),.h_req_nonce(qnonce),
  .h_rsp_valid(cross_valid),.h_rsp_ok(cross_ok),.h_rsp_ready(cross_rsp_ready),.h_rsp_op(cross_op),.h_rsp_index(cross_index),
  .h_rsp_data(cross_data),.h_rsp_nonce(cross_nonce),.h_drained(cross_drained),.h_fresh(cross_fresh),.h_fenced(cross_fenced),
  .cpu_scope_live(cpu_scope_live),.cpu_req_valid(cpu_req_valid),.cpu_index(cpu_index),.cpu_req_ready(cpu_req_ready),
  .cpu_rsp_valid(cpu_rsp_valid),.cpu_rsp_ready(cpu_rsp_ready),.cpu_rsp_data(cpu_rsp_data),
  .cpu_capture_verified(cpu_capture_verified),.cpu_release(cpu_release),.cpu_complete(cpu_complete),.cpu_page_verified(cpu_page_verified),
  .c_drained(c_drained),.c_fresh(c_fresh),.c_fault(c_fault),.c_revoked(c_revoked)
 );
endmodule
