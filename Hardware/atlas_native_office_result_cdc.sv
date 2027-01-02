// Source-only read-only Office result observation. Bundled-data CDC, no
// native result ACK, storage grant, physical MMIO or file operation.
// Independently qualified context/result must be provided in each domain.
// A transported snapshot is historical; production drains before rearm.
module atlas_native_office_result_cdc(
 input logic h_clk,c_clk,reset,
 input logic h_live,
 input logic [225:0] h_context,
 input logic h_req_valid,
 output wire h_req_ready,
 input logic [31:0] h_query_nonce,
 output wire h_rsp_valid,
 input logic h_rsp_ready,
 output wire h_rsp_ok,
 output wire [31:0] h_rsp_nonce,
 output wire [235:0] h_rsp_sample,
 output wire h_drained,c_drained,h_nonce_fresh,c_nonce_fresh,
 input logic c_live,c_notice_pending,c_result_pending,c_native_clean,c_gate_free,
 input logic [225:0] c_context,c_result_context,
 input logic c_canceled,
 input logic [8:0] c_index
);
 localparam integer CTX=226,REQ=259,SAMPLE=236,RSP=269;
 function automatic bit valid_context(input logic [CTX-1:0] x);
  valid_context=x[225:162]!=0&&x[161:98]!=0&&x[97:82]!=0&&
      x[81:74]>=1&&x[81:74]<=3&&x[73:66]==2&&x[63:32]!=0&&x[31:0]!=0;
 endfunction
 function automatic bit valid_row(input logic canceled,input logic [8:0] row);
  valid_row=canceled?row==9'h1ff:row<=9'd255;
 endfunction
 (* async_reg = "true" *) logic [1:0] h_release,c_release,c_poison_sync;
 wire h_up=h_release[1],c_up=c_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge c_clk or posedge reset)begin
  if(reset)c_release<=0;else c_release<={c_release[0],1'b1};
 end
 wire h_context_valid=h_live&&valid_context(h_context);
 wire c_result_valid=c_live&&c_notice_pending&&c_result_pending&&c_native_clean&&c_gate_free&&
    valid_context(c_context)&&c_context==c_result_context&&valid_row(c_canceled,c_index);
 wire [SAMPLE-1:0] current_sample={c_result_context,c_canceled,c_index};
 logic h_pending,h_rearmed,h_poison,h_virgin;
 logic [31:0] h_last_nonce,h_nonce;
 logic [CTX-1:0] h_qcontext;
 wire nonce_admit=h_query_nonce!=0&&h_query_nonce>h_last_nonce;
 wire h_admit=h_context_valid&&nonce_admit;
 wire h_current=h_context_valid&&h_context==h_qcontext;
 wire [REQ-1:0] h_query={h_admit,h_context,h_query_nonce};wire [REQ-1:0] d_query;
 wire d_admitted;wire [CTX-1:0] d_context;wire [31:0] d_nonce;
 assign {d_admitted,d_context,d_nonce}=d_query;
 wire [RSP-1:0] h_reply,c_reply;
 wire h_reply_ok;wire [31:0] h_reply_nonce;wire [SAMPLE-1:0] h_reply_sample;
 assign {h_reply_ok,h_reply_nonce,h_reply_sample}=h_reply;
 wire m_req_ready,m_rsp_valid,d_req_valid,d_req_ready,d_rsp_valid,d_rsp_ready,m_h_drained,m_c_drained;
 assign h_req_ready=!reset&&h_up&&h_rearmed&&!h_pending&&m_req_ready;
 assign h_rsp_valid=!reset&&h_up&&h_pending&&m_rsp_valid;
 assign h_rsp_ok=h_rsp_valid&&h_reply_ok&&h_current&&!h_poison&&!c_poison_sync[1]&&
  h_reply_nonce==h_nonce&&h_reply_sample[235:10]==h_qcontext&&valid_row(h_reply_sample[9],h_reply_sample[8:0]);
 assign h_rsp_nonce=h_rsp_valid?h_nonce:0;
 assign h_rsp_sample=h_rsp_ok?h_reply_sample:'0;
 assign h_drained=!reset&&h_up&&!h_pending&&m_h_drained;
 assign h_nonce_fresh=h_drained&&h_rearmed&&h_virgin&&h_last_nonce==0;
 logic c_pending,c_active,c_poison,c_virgin;
 logic [31:0] c_last_nonce,c_nonce;
 logic [SAMPLE-1:0] c_snapshot;
 wire c_admit=d_admitted&&c_result_valid&&d_context==c_context&&d_nonce!=0&&d_nonce>c_last_nonce;
 wire c_current=c_result_valid&&c_snapshot==current_sample;
 wire c_ok=c_pending&&c_active&&!c_poison&&c_current;
 assign c_reply={c_ok,c_nonce,c_ok?c_snapshot:236'd0};
 assign d_req_ready=!reset&&c_up&&!c_pending;
 assign d_rsp_valid=!reset&&c_up&&c_pending;
 assign c_drained=!reset&&c_up&&!c_pending&&m_c_drained;
 assign c_nonce_fresh=c_drained&&c_virgin&&c_last_nonce==0;
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(REQ),.RESPONSE_BITS(RSP)) mailbox(
  .h_clk(h_clk),.d_clk(c_clk),.reset(reset),.h_stop(!h_up||!h_rearmed||h_pending),
  .h_req_valid(h_req_valid&&h_req_ready),.h_req_ready(m_req_ready),.h_req_payload(h_query),
  .h_rsp_valid(m_rsp_valid),.h_rsp_ready(h_rsp_valid&&h_rsp_ready),.h_rsp_payload(h_reply),.h_drained(m_h_drained),
  .d_req_valid(d_req_valid),.d_req_ready(d_req_ready),.d_req_payload(d_query),
  .d_rsp_valid(d_rsp_valid),.d_rsp_ready(d_rsp_ready),.d_rsp_payload(c_reply),.d_drained(m_c_drained)
 );
 always_ff @(posedge h_clk)begin
  if(!h_up)begin
   c_poison_sync<=0;h_rearmed<=0;h_pending<=0;h_poison<=0;h_virgin<=1;
   h_last_nonce<=0;h_nonce<=0;h_qcontext<=0;
  end else begin
   c_poison_sync<={c_poison_sync[0],c_poison};
   if(!h_req_valid)h_rearmed<=1;
   if(h_req_valid&&h_req_ready)begin
    h_pending<=1;h_rearmed<=0;h_virgin<=0;h_poison<=!h_admit;h_nonce<=h_query_nonce;h_qcontext<=h_context;
    if(nonce_admit)h_last_nonce<=h_query_nonce;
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
   if(d_admitted&&d_nonce>c_last_nonce)c_last_nonce<=d_nonce;
  end else begin
   if(c_active&&!c_current)c_poison<=1;
   if(d_rsp_valid&&d_rsp_ready)c_pending<=0;
  end
 end
endmodule
