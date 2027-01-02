// Source-only read-only OfficeIntent1 notice observation. No guest MMIO,
// file choice, storage grant or CPU notice acknowledgement. All contexts
// are independently qualified in their named domains. A held sample is
// historical, never a capability; a fresh admission is still mandatory.
module atlas_native_office_intent_cdc(
 input logic h_clk,c_clk,reset,
 input logic h_live,
 input logic [63:0] h_boot,h_generation,
 input logic [15:0] h_owner,
 input logic [7:0] h_profile,h_mode,
 input logic h_bank,
 input logic h_req_valid,
 output wire h_req_ready,
 input logic [31:0] h_query_serial,h_query_nonce,
 output wire h_rsp_valid,
 input logic h_rsp_ready,
 output wire h_rsp_ok,
 output wire [31:0] h_rsp_nonce,
 output wire [209:0] h_rsp_sample,
 output wire h_drained,c_drained,h_nonce_fresh,c_nonce_fresh,
 input logic c_live,
 input logic [63:0] c_boot,c_generation,
 input logic [15:0] c_owner,
 input logic [7:0] c_profile,c_mode,
 input logic c_bank,
 input logic c_notice_pending,
 input logic [31:0] c_notice_serial,
 input logic [15:0] c_notice_owner,c_notice_sequence,
 input logic [7:0] c_notice_profile,c_notice_mode,
 input logic c_notice_bank,c_notice_save
);
 localparam integer CONTEXT_BITS=161,REQ_BITS=226,SAMPLE_BITS=210,RSP_BITS=243;
 (* async_reg = "true" *) logic [1:0] h_release,c_release,c_poison_sync;
 wire h_up=h_release[1],c_up=c_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge c_clk or posedge reset)begin
  if(reset)c_release<=0;else c_release<={c_release[0],1'b1};
 end
 wire [CONTEXT_BITS-1:0] h_context={h_boot,h_generation,h_owner,h_profile,h_mode,h_bank};
 wire [CONTEXT_BITS-1:0] c_context={c_boot,c_generation,c_owner,c_profile,c_mode,c_bank};
 wire h_context_valid=h_live&&h_boot!=0&&h_generation!=0&&h_owner!=0&&
  h_profile>=1&&h_profile<=3&&(h_mode==1||h_mode==2);
 wire c_context_valid=c_live&&c_boot!=0&&c_generation!=0&&c_owner!=0&&
  c_profile>=1&&c_profile<=3&&(c_mode==1||c_mode==2);
 wire c_notice_valid=c_context_valid&&c_notice_pending&&c_notice_serial!=0&&
  c_notice_owner==c_owner&&c_notice_profile==c_profile&&c_notice_mode==c_mode&&c_notice_bank==c_bank;
 wire [SAMPLE_BITS-1:0] current_sample={c_context,c_notice_serial,c_notice_sequence,c_notice_save};
 logic h_pending,h_rearmed,h_poison,h_virgin;
 logic [31:0] h_last_nonce,h_nonce,h_serial;
 logic [CONTEXT_BITS-1:0] h_qcontext;
 wire h_admit=h_context_valid&&h_query_nonce!=0&&h_query_nonce>h_last_nonce;
 wire h_current=h_context_valid&&h_context==h_qcontext;
 wire [REQ_BITS-1:0] h_query={h_admit,h_context,h_query_serial,h_query_nonce};
 wire [REQ_BITS-1:0] d_query;
 wire d_admitted;
 wire [CONTEXT_BITS-1:0] d_context;
 wire [31:0] d_serial,d_nonce;
 assign {d_admitted,d_context,d_serial,d_nonce}=d_query;
 wire [RSP_BITS-1:0] h_reply,c_reply;
 wire h_reply_ok;
 wire [31:0] h_reply_nonce;
 wire [SAMPLE_BITS-1:0] h_reply_sample;
 assign {h_reply_ok,h_reply_nonce,h_reply_sample}=h_reply;
 wire [CONTEXT_BITS-1:0] h_reply_context=h_reply_sample[209:49];
 wire [31:0] h_reply_serial=h_reply_sample[48:17];
 wire m_req_ready,m_rsp_valid,d_req_valid,d_req_ready,d_rsp_valid,d_rsp_ready,m_h_drained,m_c_drained;
 assign h_req_ready=!reset&&h_up&&h_rearmed&&!h_pending&&m_req_ready;
 assign h_rsp_valid=!reset&&h_up&&h_pending&&m_rsp_valid;
 assign h_rsp_ok=h_rsp_valid&&h_reply_ok&&h_current&&!h_poison&&!c_poison_sync[1]&&
  h_reply_nonce==h_nonce&&h_reply_context==h_qcontext&&h_reply_serial!=0&&
  (h_serial==0||h_serial==h_reply_serial);
 assign h_rsp_nonce=h_rsp_valid?h_nonce:0;
 assign h_rsp_sample=h_rsp_ok?h_reply_sample:'0;
 assign h_drained=!reset&&h_up&&!h_pending&&m_h_drained;
 assign h_nonce_fresh=h_drained&&h_rearmed&&h_virgin&&h_last_nonce==0;
 logic c_pending,c_active,c_poison,c_virgin;
 logic [31:0] c_last_nonce,c_nonce;
 logic [SAMPLE_BITS-1:0] c_snapshot;
 wire c_admit=d_admitted&&c_notice_valid&&d_context==c_context&&
  d_nonce!=0&&d_nonce>c_last_nonce&&(d_serial==0||d_serial==c_notice_serial);
 wire c_current=c_notice_valid&&c_snapshot==current_sample;
 wire c_ok=c_pending&&c_active&&!c_poison&&c_current;
 assign c_reply={c_ok,c_nonce,c_ok?c_snapshot:210'd0};
 assign d_req_ready=!reset&&c_up&&!c_pending;
 assign d_rsp_valid=!reset&&c_up&&c_pending;
 assign c_drained=!reset&&c_up&&!c_pending&&m_c_drained;
 assign c_nonce_fresh=c_drained&&c_virgin&&c_last_nonce==0;
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(REQ_BITS),.RESPONSE_BITS(RSP_BITS)) mailbox(
  .h_clk(h_clk),.d_clk(c_clk),.reset(reset),.h_stop(!h_up||!h_rearmed||h_pending),
  .h_req_valid(h_req_valid&&h_req_ready),.h_req_ready(m_req_ready),.h_req_payload(h_query),
  .h_rsp_valid(m_rsp_valid),.h_rsp_ready(h_rsp_valid&&h_rsp_ready),.h_rsp_payload(h_reply),.h_drained(m_h_drained),
  .d_req_valid(d_req_valid),.d_req_ready(d_req_ready),.d_req_payload(d_query),
  .d_rsp_valid(d_rsp_valid),.d_rsp_ready(d_rsp_ready),.d_rsp_payload(c_reply),.d_drained(m_c_drained)
 );
 always_ff @(posedge h_clk)begin
  if(!h_up)begin
   c_poison_sync<=0;h_rearmed<=0;h_pending<=0;h_poison<=0;h_virgin<=1;
   h_last_nonce<=0;h_nonce<=0;h_serial<=0;h_qcontext<=0;
  end else begin
   c_poison_sync<={c_poison_sync[0],c_poison};
   if(!h_req_valid)h_rearmed<=1;
   if(h_req_valid&&h_req_ready)begin
    h_pending<=1;h_rearmed<=0;h_virgin<=0;h_poison<=!h_admit;h_nonce<=h_query_nonce;h_serial<=h_query_serial;h_qcontext<=h_context;
    if(h_admit)h_last_nonce<=h_query_nonce;
   end else if(h_pending)begin
    if(!h_current)h_poison<=1;
    if(h_rsp_valid&&h_rsp_ready)h_pending<=0;
   end
  end
 end
 always_ff @(posedge c_clk)begin
  if(!c_up)begin
   c_pending<=0;c_active<=0;c_poison<=0;c_virgin<=1;c_last_nonce<=0;c_nonce<=0;c_snapshot<=0;
  end else if(d_req_valid&&d_req_ready)begin
   c_pending<=1;c_active<=c_admit;c_poison<=0;c_virgin<=0;c_nonce<=d_nonce;c_snapshot<=current_sample;
   // A CPU-rejected but independently admitted nonce is still spent.
   if(d_admitted&&d_nonce>c_last_nonce)c_last_nonce<=d_nonce;
  end else begin
   if(c_active&&!c_current)c_poison<=1;
   if(d_rsp_valid&&d_rsp_ready)c_pending<=0;
  end
 end
endmodule
