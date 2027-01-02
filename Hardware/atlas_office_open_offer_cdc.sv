// Source-only trusted selected-job offer crossing. An accepted reply is
// historical admission, NOT permission for file data. Independently
// qualified current grant and scheduler scope must remain live.
// No physical address map, guest write, or MMIO authority.
module atlas_office_open_offer_cdc(
 input logic h_clk,c_clk,reset,
 input logic h_live,
 input logic [225:0] h_context,
 input logic [127:0] h_grant,
 input logic h_req_valid,
 output wire h_req_ready,h_req_denied,
 input logic [31:0] h_nonce,
 output wire h_rsp_valid,h_rsp_ok,
 input logic h_rsp_ready,
 output wire [31:0] h_rsp_nonce,
 output wire h_drained,c_drained,h_joint_drained,h_fenced,c_fenced,c_revoke,
 input logic c_live,
 input logic [225:0] c_context,
 input logic [127:0] c_grant,
 input logic c_scheduler_ready,c_scheduler_accepted,
 output wire c_offer_valid,
 output wire [225:0] c_offer_context,
 output wire [127:0] c_offer_grant
);
 localparam integer REQ=386,RSP=33;
 function automatic bit valid_context(input logic [225:0] x,input logic [127:0] g);
  valid_context=x[225:162]!=0&&x[161:98]!=0&&x[97:82]!=0&&x[81:74]>=1&&x[81:74]<=3&&
   x[73:66]==2&&!x[64]&&x[63:32]!=0&&x[31:0]!=0&&g[127:64]!=0&&g[63:32]!=0&&g[31:0]!=0&&g[31:0]<=32767;
 endfunction
 (* async_reg = "true" *) logic [1:0] h_release,c_release,c_fault_sync,h_fence_sync,c_drain_sync;
 wire h_up=h_release[1],c_up=c_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge c_clk or posedge reset)begin
  if(reset)c_release<=0;else c_release<={c_release[0],1'b1};
 end
 logic h_pending,h_rearmed,h_fault,c_fault;
 logic [31:0] h_last,h_qnonce,c_last,c_qnonce;
 logic [225:0] h_qcontext,c_qcontext;
 logic [127:0] h_qgrant,c_qgrant;
 wire h_current=h_live&&h_context==h_qcontext&&h_grant==h_qgrant;
 wire h_admit=h_live&&valid_context(h_context,h_grant)&&h_nonce!=0&&h_nonce>h_last;
 assign h_fenced=!reset&&h_up&&(h_fault||c_fault_sync[1]||(h_pending&&!h_current));
 assign c_fenced=!reset&&c_up&&(c_fault||h_fence_sync[1]);
 assign c_revoke=c_fenced;
 wire hm_req_ready,hm_rsp_valid,hm_drained,dm_req_valid,dm_req_ready,dm_rsp_valid,dm_rsp_ready,dm_drained;
 wire [REQ-1:0] d_request;
 wire [RSP-1:0] h_reply,c_reply;
 wire raw_ok;wire [31:0] raw_nonce;
 assign {raw_ok,raw_nonce}=h_reply;
 assign h_req_ready=!reset&&h_up&&h_rearmed&&!h_pending&&!h_fenced&&h_admit&&hm_req_ready;
 assign h_req_denied=!reset&&h_up&&h_req_valid&&!h_pending&&(!h_admit||h_fenced);
 assign h_rsp_valid=!reset&&h_up&&h_pending&&hm_rsp_valid;
 assign h_rsp_ok=h_rsp_valid&&h_current&&!h_fenced&&raw_ok&&raw_nonce==h_qnonce;
 assign h_rsp_nonce=h_rsp_valid?h_qnonce:0;
 assign h_drained=!reset&&h_up&&!h_pending&&hm_drained;
 assign h_joint_drained=h_drained&&c_drain_sync[1];
 wire [225:0] d_context;wire [127:0] d_grant;wire [31:0] d_nonce;
 assign {d_context,d_grant,d_nonce}=d_request;
 typedef enum logic [1:0] {D_IDLE,D_ACCEPT,D_REPLY} dphase_t;
 dphase_t c_state;
 logic c_admitted,c_accepted;
 wire c_current=c_live&&c_context==c_qcontext&&c_grant==c_qgrant;
 wire c_admit=!c_fenced&&c_live&&c_scheduler_ready&&valid_context(c_context,c_grant)&&
   d_context==c_context&&d_grant==c_grant&&d_nonce!=0&&d_nonce>c_last;
 assign dm_req_ready=!reset&&c_up&&c_state==D_IDLE;
 assign c_offer_valid=dm_req_valid&&dm_req_ready&&c_admit;
 assign c_offer_context=c_offer_valid?d_context:'0;
 assign c_offer_grant=c_offer_valid?d_grant:'0;
 assign dm_rsp_valid=!reset&&c_up&&c_state==D_REPLY;
 assign c_reply={c_accepted&&c_current&&!c_fenced,c_qnonce};
 assign c_drained=!reset&&c_up&&c_state==D_IDLE&&dm_drained;
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(REQ),.RESPONSE_BITS(RSP)) bridge(
  .h_clk(h_clk),.d_clk(c_clk),.reset(reset),.h_stop(!h_up||!h_rearmed||h_pending||h_fenced||!h_admit),
  .h_req_valid(h_req_valid&&h_req_ready),.h_req_ready(hm_req_ready),.h_req_payload({h_context,h_grant,h_nonce}),
  .h_rsp_valid(hm_rsp_valid),.h_rsp_ready(h_rsp_valid&&h_rsp_ready),.h_rsp_payload(h_reply),.h_drained(hm_drained),
  .d_req_valid(dm_req_valid),.d_req_ready(dm_req_ready),.d_req_payload(d_request),
  .d_rsp_valid(dm_rsp_valid),.d_rsp_ready(dm_rsp_ready),.d_rsp_payload(c_reply),.d_drained(dm_drained));
 always_ff @(posedge h_clk)begin
  if(!h_up)begin
   c_fault_sync<=0;c_drain_sync<=0;h_pending<=0;h_rearmed<=0;h_fault<=0;
   h_last<=0;h_qnonce<=0;h_qcontext<=0;h_qgrant<=0;
  end else begin
   c_fault_sync<={c_fault_sync[0],c_fault};c_drain_sync<={c_drain_sync[0],c_drained};
   if(!h_req_valid)h_rearmed<=1;
   if(h_req_valid&&h_req_ready)begin
    h_pending<=1;h_rearmed<=0;h_last<=h_nonce;h_qnonce<=h_nonce;h_qcontext<=h_context;h_qgrant<=h_grant;
   end else if(h_pending)begin
    if(!h_current)h_fault<=1;
    if(h_rsp_valid&&h_rsp_ready)begin h_pending<=0;if(!h_rsp_ok)h_fault<=1;end
   end else if(h_req_denied)h_fault<=1;
  end
 end
 always_ff @(posedge c_clk)begin
  if(!c_up)begin
   h_fence_sync<=0;c_state<=D_IDLE;c_fault<=0;c_last<=0;c_qnonce<=0;c_qcontext<=0;c_qgrant<=0;c_admitted<=0;c_accepted<=0;
  end else begin
   h_fence_sync<={h_fence_sync[0],h_fenced};
   case(c_state)
    D_IDLE:if(dm_req_valid&&dm_req_ready)begin
     c_qnonce<=d_nonce;c_qcontext<=d_context;c_qgrant<=d_grant;c_admitted<=c_admit;c_accepted<=0;
     if(d_nonce>c_last)c_last<=d_nonce;
     if(!c_admit)c_fault<=1;
     c_state<=D_ACCEPT;
    end
    D_ACCEPT:begin
     c_accepted<=c_admitted&&c_scheduler_accepted&&c_current&&!c_fenced;
     if(!c_admitted||!c_scheduler_accepted||!c_current||c_fenced)c_fault<=1;
     c_state<=D_REPLY;
    end
    D_REPLY:begin
     if(!c_current||c_fenced)c_fault<=1;
     if(dm_rsp_valid&&dm_rsp_ready)c_state<=D_IDLE;
    end
    default:begin c_fault<=1;c_state<=D_IDLE;end
   endcase
  end
 end
endmodule
