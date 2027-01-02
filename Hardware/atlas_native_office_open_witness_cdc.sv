// OfficeOpen: explicit source-only coherent inverse ADC1-v3 metadata query.
// No mapped address, payload access, file mutation, grant creation, or
// claim that this is a physical HPS provider. External trusted CPU and HPS
// contexts are separately required; all inputs belong to their named clock.
// The result is a momentary CPU-clock observation, NOT a lasting capability.
// Coordinated reset/revoke and actual clock constraints are integration gates.
module atlas_native_office_open_witness_cdc(
 input logic h_clk,c_clk,reset,
 input logic h_grant_live,
 input logic [63:0] h_boot,h_lease,
 input logic [15:0] h_owner,
 input logic [31:0] h_request_id,h_epoch,
 input logic h_req_valid,
 output wire h_req_ready,
 input logic [63:0] query_boot,query_lease,
 input logic [15:0] query_owner,
 input logic [31:0] query_request_id,query_nonce,
 output wire h_rsp_valid,
 input logic h_rsp_ready,
 output wire h_rsp_ok,
 output wire [31:0] h_rsp_nonce,
 output wire [409:0] h_rsp_sample,
 output wire h_drained,c_drained,
 // Independent local-clock reset freshness. Not a durable generation.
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
 // Query: independently admitted bit, expected boot/lease/owner/request
 // ID and transaction nonce. Reply: ok, echoed nonce, actual metadata.
 // Neither a query field nor the echoed nonce supplies authority.
 localparam integer REQ_BITS=209,RSP_BITS=443;
 (* async_reg = "true" *) logic [1:0] h_release,c_release,c_poison_sync;
 wire h_up=h_release[1],c_up=c_release[1];
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)h_release<=0;
  else h_release<={h_release[0],1'b1};
 end
 always_ff @(posedge c_clk or posedge reset)begin
  if(reset)c_release<=0;
  else c_release<={c_release[0],1'b1};
 end
 wire [208:0] d_query;
 wire [442:0] h_reply,c_reply;
 wire m_req_ready,m_rsp_valid,d_req_valid,d_req_ready,d_rsp_valid,d_rsp_ready;
 wire m_h_drained,m_c_drained;
 logic h_rearmed,h_pending,h_poison,h_virgin;
 logic [31:0] h_last_nonce,h_nonce,h_id,h_qepoch;
 logic [63:0] h_qboot,h_qlease;
 logic [15:0] h_qowner;
 wire h_context_nonzero=h_grant_live&&h_boot!=0&&h_lease!=0&&h_owner!=0&&h_request_id!=0&&h_epoch!=0;
 wire h_admit=h_context_nonzero&&query_boot==h_boot&&query_lease==h_lease&&
  query_owner==h_owner&&query_request_id==h_request_id&&query_nonce!=0&&query_nonce>h_last_nonce;
 wire h_current=h_context_nonzero&&h_boot==h_qboot&&h_lease==h_qlease&&h_owner==h_qowner&&h_request_id==h_id&&h_epoch==h_qepoch;
 wire [208:0] h_query={h_admit,query_boot,query_lease,query_owner,query_request_id,query_nonce};
 assign h_req_ready=!reset&&h_up&&h_rearmed&&!h_pending&&m_req_ready;
 assign h_rsp_valid=!reset&&h_up&&h_pending&&m_rsp_valid;
 // The actual sample holds its CPU-clock instant. Independently validate
 // the cached response against the still-live HPS context at consumption.
 // An observed withdrawal while stalled is sticky for this query.
 assign h_rsp_ok=h_rsp_valid&&h_reply[442]&&!h_poison&&h_current&&!c_poison_sync[1]&&
  h_reply[441:410]==h_nonce&&h_reply[409:346]==h_qboot&&h_reply[345:282]==h_qlease&&
  h_reply[281:266]==h_qowner&&h_reply[265:234]==h_id&&h_reply[233:202]==h_qepoch;
 assign h_rsp_nonce=h_rsp_valid?h_nonce:32'd0;
 assign h_rsp_sample=h_rsp_ok?h_reply[409:0]:'0;
 assign h_drained=!reset&&h_up&&!h_pending&&m_h_drained;
 assign c_drained=!reset&&c_up&&!c_pending&&m_c_drained;

 logic c_pending,c_admitted,c_qactive,c_poison,c_virgin;
 logic [31:0] c_last_nonce,c_qnonce,c_qid,c_qepoch;
 logic [63:0] c_qboot,c_qlease;
 logic [15:0] c_qowner;
 // Even a denied/zero-nonce accepted query consumes freshness.
 // Reset must have propagated into each clock domain independently.
 assign h_nonce_fresh=h_drained&&h_rearmed&&h_virgin&&h_last_nonce==0;
 assign c_nonce_fresh=c_drained&&c_virgin&&c_last_nonce==0;
 wire c_context_nonzero=c_grant_live&&c_mailbox_armed&&!c_mailbox_fenced&&
  c_boot!=0&&c_lease!=0&&c_owner!=0&&c_request_id!=0&&c_epoch!=0;
 wire c_matches=c_context_nonzero&&c_boot==c_qboot&&c_lease==c_qlease&&c_owner==c_qowner&&c_request_id==c_qid&&c_epoch==c_qepoch;
 wire c_admit=d_query[208]&&c_context_nonzero&&d_query[207:144]==c_boot&&d_query[143:80]==c_lease&&
  d_query[79:64]==c_owner&&d_query[63:32]==c_request_id&&d_query[31:0]!=0&&d_query[31:0]>c_last_nonce;
 wire shape=(c_profile==1&&c_total==260)||(c_profile==2&&c_total==286)||(c_profile==3&&c_total==298);
 wire banks_valid=c_flags[7:4]==0&&(c_flags[1:0]==1||c_flags[1:0]==2);
 wire source_identity=c_witness_request_id==c_request_id&&c_version!=0&&shape&&banks_valid&&
  c_session!=0&&!c_session[15]&&c_freeze!=0&&!c_freeze[15];
 wire mailbox_pending=c_state>=2&&c_state<=5;
 wire [16:0] end_off={1'b0,c_offset}+{1'b0,c_count};
 wire same_bank=c_flags[2]==c_flags[3];
 wire source_capture=c_scope==1&&mailbox_pending&&same_bank&&c_receiving&&!c_verified&&c_exclusive&&!c_scrubbed&&
  c_offset<c_total&&(c_offset==0||c_offset==60||c_offset==120||c_offset==180||c_offset==240)&&c_count!=0&&c_count<=60&&!c_count[0]&&end_off<=c_total&&
  (c_count==60||end_off==c_total)&&c_candidate_crc==0&&c_delivered_id==0;
 wire source_complete=c_verified&&c_offset==c_total&&c_count==0;
 wire source_commit=c_scope==2&&mailbox_pending&&same_bank&&c_receiving&&c_exclusive&&!c_scrubbed&&c_delivered_id==0&&source_complete;
 wire source_delivered=c_scope==3&&c_state==0&&!same_bank&&!c_receiving&&!c_exclusive&&c_scrubbed&&c_delivered_id==c_request_id&&source_complete;
 wire source_draining=c_scope==4&&c_state==0&&c_exclusive&&(!c_scrubbed||(!same_bank&&!c_receiving))&&c_delivered_id==0&&source_complete;
 wire source_valid=source_identity&&(source_capture||source_commit||source_delivered||source_draining);
 wire c_ok=c_pending&&c_admitted&&!c_poison&&c_matches&&source_valid;
 wire [409:0] current_sample={c_boot,c_lease,c_owner,c_request_id,c_epoch,c_version,c_scope,c_flags,c_profile,
  c_session,c_freeze,c_total,c_offset,c_count,c_receiving,c_verified,c_exclusive,c_scrubbed,c_delivered_id,c_state,c_candidate_crc};
 assign d_req_ready=!reset&&c_up&&!c_pending;
 assign d_rsp_valid=!reset&&c_up&&c_pending;
 // Sample the coherent named CPU-domain signals at the actual response
 // launch edge; the existing mailbox then holds the bundle immutable.
 assign c_reply={c_ok,c_qnonce,c_ok?current_sample:410'd0};
 atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(REQ_BITS),.RESPONSE_BITS(RSP_BITS)) mailbox(
  .h_clk(h_clk),.d_clk(c_clk),.reset(reset),.h_stop(!h_up||!h_rearmed||h_pending),
  .h_req_valid(h_req_valid&&h_req_ready),.h_req_ready(m_req_ready),.h_req_payload(h_query),
  .h_rsp_valid(m_rsp_valid),.h_rsp_ready(h_rsp_valid&&h_rsp_ready),.h_rsp_payload(h_reply),.h_drained(m_h_drained),
  .d_req_valid(d_req_valid),.d_req_ready(d_req_ready),.d_req_payload(d_query),
  .d_rsp_valid(d_rsp_valid),.d_rsp_ready(d_rsp_ready),.d_rsp_payload(c_reply),.d_drained(m_c_drained)
 );
 // CPU withdrawal is sticky while the sampled query is active, and is
 // observed through a control synchronizer. The HPS still must use its
 // independent current grant/transport authority, including fresh
 // before/after queries. A CDC sample alone cannot authorize an effect.
 always_ff @(posedge h_clk)begin
  if(!h_up)begin
   c_poison_sync<=0;h_rearmed<=0;h_pending<=0;h_poison<=0;h_last_nonce<=0;h_virgin<=1;
   h_nonce<=0;h_id<=0;h_qepoch<=0;h_qboot<=0;h_qlease<=0;h_qowner<=0;
  end else begin
   c_poison_sync<={c_poison_sync[0],c_poison};
   if(!h_req_valid)h_rearmed<=1;
   if(h_req_valid&&h_req_ready)begin
    h_pending<=1;h_virgin<=0;h_poison<=!h_admit;h_nonce<=query_nonce;h_id<=query_request_id;h_qepoch<=h_epoch;
    h_qboot<=query_boot;h_qlease<=query_lease;h_qowner<=query_owner;
    if(h_admit)h_last_nonce<=query_nonce;
   end else if(h_pending)begin
    if(!h_current)h_poison<=1;
    if(h_rsp_valid&&h_rsp_ready)h_pending<=0;
   end
  end
 end
 always_ff @(posedge c_clk)begin
  if(!c_up)begin
   c_pending<=0;c_admitted<=0;c_qactive<=0;c_poison<=0;c_last_nonce<=0;c_virgin<=1;
   c_qnonce<=0;c_qid<=0;c_qepoch<=0;c_qboot<=0;c_qlease<=0;c_qowner<=0;
  end else if(d_req_valid&&d_req_ready)begin
   c_pending<=1;c_virgin<=0;c_admitted<=c_admit;c_qactive<=c_admit;c_poison<=0;
   c_qnonce<=d_query[31:0];c_qid<=d_query[63:32];c_qepoch<=c_epoch;c_qowner<=d_query[79:64];
   c_qlease<=d_query[143:80];c_qboot<=d_query[207:144];
   if(c_admit)c_last_nonce<=d_query[31:0];
  end else begin
   if(c_qactive&&(!c_matches||!source_valid))c_poison<=1;
   if(d_rsp_valid&&d_rsp_ready)c_pending<=0;
  end
 end
endmodule
