// MIT — optional managed packet endpoint. No new physical address or clock crossing.
module atlas_ne2000_managed_mmio_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,a_clk,rst,
    input logic hps_reset_active,service_loss,peer_reset_confirmed,
    input logic a_ingress_fence,a_service_authorized,
    input logic [63:0] boot_lifetime,a_lease_lifetime,a_lease_generation,
    output logic [63:0] trusted_lifetime,trusted_generation,
    input logic a_bus_req_valid,a_bus_req_write,
    input logic [5:0] a_bus_req_offset,
    input logic [31:0] a_bus_req_wdata,
    input logic [3:0] a_bus_req_byteenable,
    output logic a_bus_req_ready,a_bus_rsp_valid,a_bus_rsp_error,
    output logic [31:0] a_bus_rsp_rdata,
    input logic a_bus_rsp_ready,
    // Privileged h_clk supervisor inputs. Source must be physically isolated.
    input logic h_external_fence,h_current_session_valid,h_grant_valid,
    input logic [63:0] h_provisioned_lifetime,h_current_session,
    input logic [63:0] h_grant_lifetime,h_grant_expected_lease,h_grant_session,
    output logic h_grant_ready,h_authority_fault,h_lease_exhausted,
    // Coherent privileged observation, not an ordinary bus register.
    output logic h_ingress_fence,h_service_authorized,
    output logic [63:0] h_boot_lifetime,h_lease_token,h_authorized_session,h_last_lease,
    input logic [63:0] h_req_lifetime,h_req_lease,h_req_session,
    input logic [63:0] h_rsp_lifetime,h_rsp_lease,h_rsp_session,
    output logic h_req_denied,
    input logic h_bus_req_valid,h_bus_req_write,
    input logic [5:0] h_bus_req_offset,
    input logic [31:0] h_bus_req_wdata,
    input logic [3:0] h_bus_req_byteenable,
    output logic h_bus_req_ready,h_bus_rsp_valid,h_bus_rsp_error,
    output logic [31:0] h_bus_rsp_rdata,
    input logic h_bus_rsp_ready,
    // These are privileged observations, not proof of external drain.
    output logic host_fault,h_drained,
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    atlas_ne2000_service_authority allocator(
        .clk(h_clk),.rst(rst),.external_fence(h_external_fence),
        .provisioned_lifetime(h_provisioned_lifetime),.current_session(h_current_session),
        .current_session_valid(h_current_session_valid),.grant_valid(h_grant_valid),
        .grant_lifetime(h_grant_lifetime),.grant_expected_lease(h_grant_expected_lease),
        .grant_session(h_grant_session),.grant_ready(h_grant_ready),.authority_fault(h_authority_fault),
        .lease_exhausted(h_lease_exhausted),.boot_lifetime(h_boot_lifetime),
        .lease_token(h_lease_token),.authorized_session(h_authorized_session),.last_lease(h_last_lease),
        .ingress_fence(h_ingress_fence),.service_authorized(h_service_authorized));
    atlas_ne2000_tagged_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) tagged_core(.*);
endmodule
