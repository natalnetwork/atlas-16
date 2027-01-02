// Relative HPS-only OfficeIntent query window. Acknowledgment consumes
// only this transport reply; no CPU notice ACK, file command or grant.
module atlas_native_office_intent_window(
 input logic h_clk,c_clk,reset,h_access,h_live,
 input logic [63:0] h_boot,h_generation,
 input logic [15:0] h_owner,
 input logic [7:0] h_profile,h_mode,
 input logic h_bank,
 input logic [3:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output wire avs_waitrequest,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh,
 input logic c_live,
 input logic [63:0] c_boot,c_generation,
 input logic [15:0] c_owner,
 input logic [7:0] c_profile,c_mode,
 input logic c_bank,c_notice_pending,
 input logic [31:0] c_notice_serial,
 input logic [15:0] c_notice_owner,c_notice_sequence,
 input logic [7:0] c_notice_profile,c_notice_mode,
 input logic c_notice_bank,c_notice_save
);
 localparam [3:0] CAP=0,STATUS=1,GO=2,SERIAL=3,ECHO=4,DATA_FIRST=5,DATA_LAST=11,ACK=12;
 localparam [1:0] IDLE=0,OFFER=1,WAIT_REPLY=2,RESULT=3;
 (* async_reg = "true" *) logic [1:0] h_release;
 wire up=h_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 logic [1:0] state;
 logic fault,abandoned,staged,used;
 logic [160:0] qcontext;
 logic [31:0] qserial,qnonce;
 wire [160:0] context_now={h_boot,h_generation,h_owner,h_profile,h_mode,h_bank};
 wire context_live=h_live&&h_boot!=0&&h_generation!=0&&h_owner!=0&&h_profile>=1&&h_profile<=3&&(h_mode==1||h_mode==2);
 wire matching=context_live&&qcontext==context_now;
 wire accessible=!reset&&up&&h_access;
 wire cdc_req_ready,cdc_rsp_valid,cdc_rsp_ok,cdc_h_drained,cdc_h_fresh;
 wire [31:0] cdc_nonce;
 wire [209:0] sample;
 wire ready=accessible&&!fault&&state==IDLE&&!staged&&context_live&&cdc_req_ready;
 wire armed=accessible&&!fault&&state==IDLE&&staged&&matching&&cdc_req_ready;
 wire busy=accessible&&!fault&&(state==OFFER||state==WAIT_REPLY);
 wire valid=accessible&&!fault&&!abandoned&&state==RESULT&&cdc_rsp_valid;
 wire ok=valid&&matching&&cdc_rsp_ok&&cdc_nonce==qnonce;
 wire full_write=accessible&&avs_write&&!avs_read&&avs_byteenable==4'b1111;
 wire stage=full_write&&avs_address==SERIAL&&ready;
 wire go=full_write&&avs_address==GO&&armed&&avs_writedata!=0;
 wire ack=full_write&&avs_address==ACK&&valid&&avs_writedata==qnonce;
 wire bad_write=accessible&&avs_write&&!stage&&!go&&!ack;
 wire withdraw=state!=IDLE&&(!h_access||!matching||abandoned||fault||bad_write);
 wire cdc_req_valid=accessible&&!fault&&!abandoned&&matching&&state==OFFER;
 wire cdc_rsp_ready=(ack||withdraw)&&(state==WAIT_REPLY||state==RESULT);
 assign avs_waitrequest=1'b0;
 assign h_drained=!reset&&up&&state==IDLE&&!staged&&cdc_h_drained;
 assign h_nonce_fresh=h_drained&&cdc_h_fresh&&!used&&!fault;
 wire [223:0] words={14'd0,sample};
 always_comb begin
  avs_readdata=0;
  if(accessible&&avs_read&&!avs_write&&avs_byteenable==4'b1111)begin
   case(avs_address)
    CAP:avs_readdata=32'h31494f41; // AOI1
    STATUS:avs_readdata={25'd0,armed,context_live,fault,ok,valid,busy,ready};
    ECHO:avs_readdata=valid?cdc_nonce:0;
    default:if(avs_address>=DATA_FIRST&&avs_address<=DATA_LAST&&ok)
      avs_readdata=words[32*(avs_address-DATA_FIRST)+:32];
   endcase
  end
 end
 always_ff @(posedge h_clk)begin
  if(!up)begin state<=IDLE;fault<=0;abandoned<=0;staged<=0;used<=0;qcontext<=0;qserial<=0;qnonce<=0;end
  else begin
   if(bad_write||((staged||state!=IDLE)&&(!h_access||!matching)))begin
    fault<=1;abandoned<=1;staged<=0;
   end
   case(state)
    IDLE:if(stage)begin
     qcontext<=context_now;qserial<=avs_writedata;staged<=1;used<=1;
    end else if(go)begin
     qnonce<=avs_writedata;staged<=0;abandoned<=0;state<=OFFER;
    end
    OFFER:if(withdraw)begin
     if(cdc_req_valid&&cdc_req_ready)state<=WAIT_REPLY;else state<=IDLE;
    end else if(cdc_req_valid&&cdc_req_ready)state<=WAIT_REPLY;
    WAIT_REPLY:if(cdc_rsp_valid)begin
     if(cdc_rsp_ready)state<=IDLE;else state<=RESULT;
    end
    RESULT:if(cdc_rsp_valid&&cdc_rsp_ready)state<=IDLE;
    default:begin state<=IDLE;fault<=1;abandoned<=1;end
   endcase
  end
 end
 atlas_native_office_intent_cdc crossing(
  .h_clk(h_clk),.c_clk(c_clk),.reset(reset),.h_live(h_access&&!fault&&matching),
  .h_boot(h_boot),.h_generation(h_generation),.h_owner(h_owner),.h_profile(h_profile),.h_mode(h_mode),.h_bank(h_bank),
  .h_req_valid(cdc_req_valid),.h_req_ready(cdc_req_ready),.h_query_serial(qserial),.h_query_nonce(qnonce),
  .h_rsp_valid(cdc_rsp_valid),.h_rsp_ready(cdc_rsp_ready),.h_rsp_ok(cdc_rsp_ok),.h_rsp_nonce(cdc_nonce),.h_rsp_sample(sample),
  .h_drained(cdc_h_drained),.c_drained(c_drained),.h_nonce_fresh(cdc_h_fresh),.c_nonce_fresh(c_nonce_fresh),
  .c_live(c_live),.c_boot(c_boot),.c_generation(c_generation),.c_owner(c_owner),.c_profile(c_profile),.c_mode(c_mode),.c_bank(c_bank),
  .c_notice_pending(c_notice_pending),.c_notice_serial(c_notice_serial),.c_notice_owner(c_notice_owner),.c_notice_sequence(c_notice_sequence),
  .c_notice_profile(c_notice_profile),.c_notice_mode(c_notice_mode),.c_notice_bank(c_notice_bank),.c_notice_save(c_notice_save)
 );
endmodule
