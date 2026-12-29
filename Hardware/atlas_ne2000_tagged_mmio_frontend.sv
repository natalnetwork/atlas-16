// MIT — opt-in source-tagged ordinary packet endpoint. Existing defaults remain unchanged.
// Independent trusted h_clk lifetime, lease and session are inputs, not authentication.
module atlas_ne2000_tagged_mmio_frontend #(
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
    input logic h_ingress_fence,h_service_authorized,
    input logic [63:0] h_lease_token,h_authorized_session,
    // Independently coherent h_clk-domain boot identity and source tags.
    input logic [63:0] h_boot_lifetime,h_req_lifetime,h_req_lease,h_req_session,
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
    // Ordinary packet ingress is independently tagged. The existing
    // administrative port remains separate and unchanged. No physical map.
    wire h_protected_fence,gate_busy;
    wire p_req_valid,p_req_write,p_req_ready,p_rsp_valid,p_rsp_error,p_rsp_ready;
    wire [5:0] p_req_offset;
    wire [31:0] p_req_wdata,p_rsp_rdata;
    wire [3:0] p_req_byteenable;
    atlas_ne2000_packet_ingress_gate gate(
        .clk(h_clk),.rst(rst),.ingress_fence(h_ingress_fence),.service_authorized(h_service_authorized),
        .boot_lifetime(h_boot_lifetime),.lease_token(h_lease_token),.authorized_session(h_authorized_session),
        .req_valid(h_bus_req_valid),.req_write(h_bus_req_write),.req_offset(h_bus_req_offset),
        .req_wdata(h_bus_req_wdata),.req_byteenable(h_bus_req_byteenable),
        .req_lifetime(h_req_lifetime),.req_lease(h_req_lease),.req_session(h_req_session),
        .req_ready(h_bus_req_ready),.req_denied(h_req_denied),
        .rsp_ready(h_bus_rsp_ready),.rsp_lifetime(h_rsp_lifetime),.rsp_lease(h_rsp_lease),.rsp_session(h_rsp_session),
        .rsp_valid(h_bus_rsp_valid),.rsp_error(h_bus_rsp_error),.rsp_rdata(h_bus_rsp_rdata),
        .adapter_fence(h_protected_fence),.gate_busy(gate_busy),
        .down_req_valid(p_req_valid),.down_req_write(p_req_write),.down_req_offset(p_req_offset),
        .down_req_wdata(p_req_wdata),.down_req_byteenable(p_req_byteenable),.down_req_ready(p_req_ready),
        .down_rsp_valid(p_rsp_valid),.down_rsp_error(p_rsp_error),.down_rsp_rdata(p_rsp_rdata),.down_rsp_ready(p_rsp_ready));
    atlas_ne2000_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) core(
        .h_ingress_fence(h_protected_fence),.h_bus_req_valid(p_req_valid),.h_bus_req_write(p_req_write),
        .h_bus_req_offset(p_req_offset),.h_bus_req_wdata(p_req_wdata),.h_bus_req_byteenable(p_req_byteenable),
        .h_bus_req_ready(p_req_ready),.h_bus_rsp_valid(p_rsp_valid),.h_bus_rsp_error(p_rsp_error),
        .h_bus_rsp_rdata(p_rsp_rdata),.h_bus_rsp_ready(p_rsp_ready),.*);
endmodule
