// MIT — optional trusted grant binding to exactly one actual NIC.
// No live HPS/ETH0 routing or physical provisioning in this wrapper.
// Allocation and destination peer proof are trusted local sidebands.
// Reader permission never authorizes a new request.
module atlas_ne2000_authorized_remote_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,rst,stop,control_stop,tx_stop,transport_reset,peer_reset_confirmed,open_valid,
    // Trusted source inputs, all synchronous to h_clk.
    input logic h_external_fence,h_current_session_valid,h_grant_valid,
    input logic [63:0] h_provisioned_lifetime,h_current_session,h_grant_lifetime,h_grant_expected_lease,h_grant_session,
    output logic h_grant_ready,h_authority_fault,h_lease_exhausted,
    output logic [63:0] h_last_lease,h_last_attempt,d_last_seen,
    // Independently trusted destination inputs synchronous to clk.
    input logic d_local_fence,d_grant_peer_confirmed,
    input logic [63:0] d_provisioned_lifetime,
    output logic h_request_authorized,h_reader_authorized,d_authorized,h_grant_drained,d_grant_drained,h_grant_rejected,
    input logic [63:0] open_session,
    output logic [63:0] boot_lifetime,lease_token,authorized_session,
    output logic open_ready,open_accepted,open_rejected,active,drained,stopped,nic_drained,
    output logic [63:0] active_session,
    output logic [63:0] h_lifetime,h_lease,h_session,
    input logic h_req_valid,
    input logic [2:0] h_req_op,
    input logic [63:0] h_req_frame,h_req_lifetime,h_req_lease,h_req_session,
    input logic [10:0] h_req_length,
    input logic [8:0] h_req_index,
    input logic [31:0] h_req_data,
    input logic [3:0] h_req_be,
    output logic h_req_ready,h_req_denied,
    input logic h_rsp_ready,
    input logic [63:0] h_rsp_lifetime,h_rsp_lease,h_rsp_session,
    output logic h_rsp_valid,
    output logic [2:0] h_rsp_op,
    output logic [63:0] h_rsp_frame,
    output logic [8:0] h_rsp_index,
    output logic [1:0] h_rsp_status,
    output logic [31:0] h_rsp_data,
    output logic h_drained,d_drained,h_quarantined,h_fault,
    input logic c_req_valid,
    input logic [63:0] c_req_frame,c_req_lifetime,c_req_lease,c_req_session,
    input logic [10:0] c_req_length,
    output logic c_req_ready,c_req_denied,
    input logic c_rsp_ready,
    input logic [63:0] c_rsp_lifetime,c_rsp_lease,c_rsp_session,
    output logic c_rsp_valid,
    output logic [63:0] c_rsp_frame,
    output logic [10:0] c_rsp_length,
    output logic [1:0] c_rsp_status,c_rsp_transport,
    output logic c_rsp_local_error,
    output logic [3:0] c_rsp_code,
    output logic c_drained,cd_drained,c_quarantined,c_fault,cd_fault,control_stopped,busy,
    input logic t_req_valid,
    input logic [1:0] t_req_op,
    input logic [63:0] t_req_lifetime,t_req_lease,t_req_session,t_req_ticket,
    input logic [8:0] t_req_index,
    input logic t_req_ok,
    output logic t_req_ready,t_req_denied,
    input logic t_rsp_ready,
    input logic [63:0] t_rsp_lifetime,t_rsp_lease,t_rsp_session,
    output logic t_rsp_valid,
    output logic [1:0] t_rsp_status,t_rsp_op,
    output logic [63:0] t_rsp_ticket,t_descriptor_ticket,
    output logic [8:0] t_rsp_index,
    output logic t_rsp_ok,t_descriptor_valid,t_word_fault,t_release_ready,t_complete_ready,
    output logic [10:0] t_descriptor_length,
    output logic [31:0] t_word_data,
    output logic [3:0] t_word_be,
    output logic t_word_last,
    output logic t_drained,td_drained,t_quarantined,t_fault,td_fault,tx_stopped,word_drained,
    // These are trusted local supervisor lines, not ordinary TX operations.
    input logic host_abort_valid,
    input logic [63:0] host_abort_ticket,
    output logic host_pending,host_abort_ready,host_abort_accepted,
    output logic [63:0] host_ticket,
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    wire h_source_authorized,h_source_fence;
    wire [63:0] h_source_lifetime,h_source_lease,h_source_session;
    atlas_ne2000_service_authority authority(
        .clk(h_clk),.rst(rst),.external_fence(h_external_fence),
        .provisioned_lifetime(h_provisioned_lifetime),.current_session(h_current_session),
        .current_session_valid(h_current_session_valid),.grant_valid(h_grant_valid),
        .grant_lifetime(h_grant_lifetime),.grant_expected_lease(h_grant_expected_lease),.grant_session(h_grant_session),
        .grant_ready(h_grant_ready),.authority_fault(h_authority_fault),.lease_exhausted(h_lease_exhausted),
        .boot_lifetime(h_source_lifetime),.lease_token(h_source_lease),.authorized_session(h_source_session),
        .last_lease(h_last_lease),.ingress_fence(h_source_fence),.service_authorized(h_source_authorized));
    atlas_ne2000_grant_handoff grant(
        .h_clk(h_clk),.d_clk(clk),.rst(rst),.transport_reset(transport_reset),
        .h_source_authorized(h_source_authorized),.h_source_fence(h_source_fence),
        .h_source_lifetime(h_source_lifetime),.h_source_lease(h_source_lease),.h_source_session(h_source_session),
        .d_local_fence(d_local_fence),.d_quiescent(drained),.d_peer_confirmed(d_grant_peer_confirmed),
        .d_provisioned_lifetime(d_provisioned_lifetime),
        .h_request_authorized(h_request_authorized),.h_reader_authorized(h_reader_authorized),
        .h_drained(h_grant_drained),.d_drained(d_grant_drained),.h_rejected(h_grant_rejected),
        .d_authorized(d_authorized),.h_lifetime(h_lifetime),.h_lease(h_lease),.h_session(h_session),
        .d_lifetime(boot_lifetime),.d_lease(lease_token),.d_session(authorized_session),
        .h_last_attempt(h_last_attempt),.d_last_seen(d_last_seen));
    wire core_h_ready,core_h_denied,core_c_ready,core_c_denied,core_t_ready,core_t_denied;
    assign h_req_ready=h_request_authorized&&core_h_ready;
    assign c_req_ready=h_request_authorized&&core_c_ready;
    assign t_req_ready=h_request_authorized&&core_t_ready;
    assign h_req_denied=h_req_valid&&(!h_request_authorized||core_h_denied);
    assign c_req_denied=c_req_valid&&(!h_request_authorized||core_c_denied);
    assign t_req_denied=t_req_valid&&(!h_request_authorized||core_t_denied);
    // Historical reply readers retain their exact grants independently
    // of request admission. Actual link owners retain their lifetimes
    // across transport reset and require true drain before a new grant.
    atlas_ne2000_bulk_remote_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) core(
        .ingress_fence(!d_authorized||d_local_fence),.service_authorized(d_authorized),
        .h_fence(!h_reader_authorized),.h_authorized(h_reader_authorized),
        .h_req_valid(h_req_valid&&h_request_authorized),.h_req_ready(core_h_ready),.h_req_denied(core_h_denied),
        .c_req_valid(c_req_valid&&h_request_authorized),.c_req_ready(core_c_ready),.c_req_denied(core_c_denied),
        .t_req_valid(t_req_valid&&h_request_authorized),.t_req_ready(core_t_ready),.t_req_denied(core_t_denied),.*);
endmodule
