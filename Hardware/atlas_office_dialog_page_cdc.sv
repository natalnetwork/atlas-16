// Source-only narrow HPS catalog delivery. 104-word synchronous stage
// on CPU clock, single outstanding 312-bit request and 59-bit reply
// rather than a 1664-bit wide payload crossing. No mapped register,
// local CPU RAM writing, file operation or physical grant.
module atlas_office_dialog_page_cdc(
 input logic h_clk,c_clk,reset,
 input logic h_live,c_live,
 input logic [253:0] h_context,c_context,
 input logic h_req_valid,
 output wire h_req_ready,h_req_denied,
 input logic [2:0] h_req_op,
 input logic [6:0] h_req_index,
 input logic [15:0] h_req_data,
 input logic [31:0] h_req_nonce,
 output wire h_rsp_valid,h_rsp_ok,
 input logic h_rsp_ready,
 output wire [2:0] h_rsp_op,
 output wire [6:0] h_rsp_index,
 output wire [15:0] h_rsp_data,
 output wire [31:0] h_rsp_nonce,
 output wire h_drained,h_fresh,h_fenced,
 input logic cpu_scope_live,cpu_req_valid,
 input logic [6:0] cpu_index,
 output wire cpu_req_ready,cpu_rsp_valid,
 input logic cpu_rsp_ready,
 output wire [15:0] cpu_rsp_data,
 input logic cpu_capture_verified,cpu_release,
 output wire cpu_complete,cpu_page_verified,c_drained,c_fresh,c_fault,c_revoked
);
 localparam integer REQUEST_BITS=312,RESPONSE_BITS=59;
 (* async_reg = "true" *) logic [1:0] h_release,c_release,c_drain_sync,c_fresh_sync,c_fault_sync,c_revoked_sync,h_fence_sync;
 wire h_up=h_release[1],c_up=c_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge c_clk or posedge reset)begin
  if(reset)c_release<=0;else c_release<={c_release[0],1'b1};
 end
 logic h_pending,h_rearmed,h_fault,h_bound_valid,h_published,h_saw_busy;
 logic [253:0] h_bound;
 logic [31:0] h_last_nonce,h_nonce;
 logic [2:0] h_op;
 logic [6:0] h_index;
 wire h_current=h_live&&(!h_bound_valid||h_context==h_bound);
 assign h_fenced=!reset&&h_up&&(h_fault||c_fault_sync[1]||c_revoked_sync[1]||(h_bound_valid&&!h_current));
 wire h_admit=h_current&&!h_fenced&&h_req_nonce!=0&&h_req_nonce>h_last_nonce;
 wire hm_req_ready,hm_rsp_valid,hm_drained,dm_drained,dm_req_valid,dm_req_ready,dm_rsp_valid,dm_rsp_ready;
 wire [REQUEST_BITS-1:0] d_request;
 wire [RESPONSE_BITS-1:0] h_reply,c_reply;
 wire raw_ok;
 wire [31:0] raw_nonce;
 wire [2:0] raw_op;
 wire [6:0] raw_index;
 wire [15:0] raw_data;
 assign {raw_ok,raw_nonce,raw_op,raw_index,raw_data}=h_reply;
 wire exact=raw_nonce==h_nonce&&raw_op==h_op&&raw_index==h_index;
 assign h_req_ready=!reset&&h_up&&h_rearmed&&!h_pending&&h_admit&&hm_req_ready;
 assign h_req_denied=!reset&&h_up&&h_req_valid&&!h_admit;
 assign h_rsp_valid=!reset&&h_up&&h_pending&&hm_rsp_valid;
 assign h_rsp_ok=h_rsp_valid&&h_current&&!h_fenced&&exact&&raw_ok;
 assign h_rsp_nonce=h_rsp_valid?h_nonce:0;
 assign h_rsp_op=h_rsp_valid?h_op:0;
 assign h_rsp_index=h_rsp_valid?h_index:0;
 assign h_rsp_data=h_rsp_ok?raw_data:0;
 assign h_drained=!reset&&h_up&&hm_drained&&!h_pending&&c_drain_sync[1]&&(!h_bound_valid||h_fenced);
 assign h_fresh=h_drained&&!h_fenced&&h_rearmed&&h_last_nonce==0&&c_fresh_sync[1];
 always_ff @(posedge h_clk)begin
  if(!h_up)begin
   c_drain_sync<=0;c_fresh_sync<=0;c_fault_sync<=0;c_revoked_sync<=0;
   h_pending<=0;h_rearmed<=0;h_fault<=0;h_bound_valid<=0;h_published<=0;h_saw_busy<=0;h_bound<=0;
   h_last_nonce<=0;h_nonce<=0;h_op<=0;h_index<=0;
  end else begin
   c_drain_sync<={c_drain_sync[0],c_drained};
   c_fresh_sync<={c_fresh_sync[0],c_fresh};
   c_fault_sync<={c_fault_sync[0],c_fault};
   c_revoked_sync<={c_revoked_sync[0],c_revoked};
   if(!h_req_valid)h_rearmed<=1;
   if(h_bound_valid&&!h_current)h_fault<=1;
   if(h_bound_valid&&!c_drain_sync[1])h_saw_busy<=1;
   if(h_req_valid&&h_req_ready)begin
    h_pending<=1;h_rearmed<=0;h_last_nonce<=h_req_nonce;h_nonce<=h_req_nonce;h_op<=h_req_op;h_index<=h_req_index;
    if(!h_bound_valid)begin h_bound_valid<=1;h_bound<=h_context;h_published<=0;h_saw_busy<=0;end
   end else if(h_rsp_valid&&h_rsp_ready)begin
    h_pending<=0;
    if(!h_rsp_ok)h_fault<=1;
    else if(h_op==4)h_published<=1;
   end else if(h_bound_valid&&h_published&&h_saw_busy&&c_drain_sync[1]&&hm_drained&&!h_pending&&!h_fenced)begin
    h_bound_valid<=0;h_published<=0;h_saw_busy<=0;
   end
  end
 end
 always_ff @(posedge c_clk)begin
  if(!c_up)h_fence_sync<=0;
  else h_fence_sync<={h_fence_sync[0],h_fenced};
 end
 wire [253:0] d_context;
 wire [31:0] d_nonce;
 wire [2:0] d_op;
 wire [6:0] d_index;
 wire [15:0] d_data;
 assign {d_context,d_nonce,d_op,d_index,d_data}=d_request;
 logic [31:0] c_nonce;
 wire stage_req_ready,stage_rsp_valid,stage_rsp_ok,stage_drained,stage_fresh;
 wire [2:0] stage_rsp_op;
 wire [6:0] stage_rsp_index;
 wire [15:0] stage_rsp_data;
 assign dm_req_ready=c_up&&stage_req_ready;
 assign dm_rsp_valid=c_up&&stage_rsp_valid;
 assign c_reply={stage_rsp_ok,c_nonce,stage_rsp_op,stage_rsp_index,stage_rsp_data};
 assign c_drained=!reset&&c_up&&stage_drained&&dm_drained;
 assign c_fresh=c_drained&&stage_fresh;
 always_ff @(posedge c_clk)begin
  if(!c_up)c_nonce<=0;
  else if(dm_req_valid&&dm_req_ready)c_nonce<=d_nonce;
 end
 atlas_office_dialog_page_stage stage(
  .clk(c_clk),.rst(!c_up||reset),.trusted_live(c_live&&!h_fence_sync[1]),.trusted_context(c_context),
  .req_valid(dm_req_valid&&c_up),.req_ready(stage_req_ready),.req_op(d_op),.req_index(d_index),.req_data(d_data),.req_context(d_context),
  .rsp_valid(stage_rsp_valid),.rsp_ok(stage_rsp_ok),.rsp_ready(dm_rsp_ready&&c_up),.rsp_op(stage_rsp_op),.rsp_index(stage_rsp_index),.rsp_data(stage_rsp_data),
  .cpu_scope_live(cpu_scope_live),.cpu_req_valid(cpu_req_valid),.cpu_index(cpu_index),
  .cpu_req_ready(cpu_req_ready),.cpu_rsp_valid(cpu_rsp_valid),.cpu_rsp_ready(cpu_rsp_ready),.cpu_rsp_data(cpu_rsp_data),
  .cpu_capture_verified(cpu_capture_verified),.cpu_release(cpu_release),.cpu_complete(cpu_complete),.cpu_page_verified(cpu_page_verified),
  .drained(stage_drained),.fresh(stage_fresh),.fault(c_fault),.revoked(c_revoked),.state_code()
 );
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(REQUEST_BITS),.RESPONSE_BITS(RESPONSE_BITS)) crossing(
  .h_clk(h_clk),.d_clk(c_clk),.reset(reset),.h_stop(!h_up||!h_rearmed||h_pending||!h_admit),
  .h_req_valid(h_req_valid&&h_req_ready),.h_req_ready(hm_req_ready),.h_req_payload({h_context,h_req_nonce,h_req_op,h_req_index,h_req_data}),
  .h_rsp_valid(hm_rsp_valid),.h_rsp_ready(h_rsp_valid&&h_rsp_ready),.h_rsp_payload(h_reply),.h_drained(hm_drained),
  .d_req_valid(dm_req_valid),.d_req_ready(dm_req_ready),.d_req_payload(d_request),
  .d_rsp_valid(dm_rsp_valid),.d_rsp_ready(dm_rsp_ready),.d_rsp_payload(c_reply),.d_drained(dm_drained)
 );
endmodule
