// MIT — separate protected relative register endpoints for actual NIC.
// admin and packet ports have independent clock/lease/fence. Trusted
// providers (not this module) authorize them, provision a unique boot
// lifetime and transfer an actual accepted session to h_clk coherently.
// Ordinary loss/peer reset proof remain independent of bus state.
module atlas_ne2000_mmio_frontend #(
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
    wire h_req_valid,h_req_ready,h_rsp_valid,h_rsp_ready,h_rsp_accepted;
    wire [182:0] h_req_payload;
    wire [185:0] h_rsp_payload;
    wire [2:0] h_rsp_lane;
    wire [63:0] h_rsp_session,h_rsp_token;
    wire [3:0] h_rsp_op;
    wire [15:0] h_rsp_index;
    wire [31:0] h_rsp_data;
    wire [1:0] h_rsp_result;
    assign h_rsp_payload={h_rsp_lane,h_rsp_session,h_rsp_token,h_rsp_op,h_rsp_index,h_rsp_accepted,h_rsp_data,h_rsp_result};
    atlas_ne2000_packet_mmio packet_adapter(
        .clk(h_clk),.rst(rst),.ingress_fence(h_ingress_fence),.service_authorized(h_service_authorized),
        .lease_token(h_lease_token),.authorized_session(h_authorized_session),
        .bus_req_valid(h_bus_req_valid),.bus_req_write(h_bus_req_write),.bus_req_offset(h_bus_req_offset),
        .bus_req_wdata(h_bus_req_wdata),.bus_req_byteenable(h_bus_req_byteenable),.bus_req_ready(h_bus_req_ready),
        .bus_rsp_valid(h_bus_rsp_valid),.bus_rsp_error(h_bus_rsp_error),.bus_rsp_rdata(h_bus_rsp_rdata),.bus_rsp_ready(h_bus_rsp_ready),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_payload(h_req_payload),
        .h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),.h_rsp_payload(h_rsp_payload),.h_drained(h_drained));
    atlas_ne2000_admin_mmio_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) admin(
        .clk(clk),.h_clk(h_clk),.a_clk(a_clk),.rst(rst),.hps_reset_active(hps_reset_active),
        .service_loss(service_loss),.peer_reset_confirmed(peer_reset_confirmed),
        .ingress_fence(a_ingress_fence),.service_authorized(a_service_authorized),
        .boot_lifetime(boot_lifetime),.lease_lifetime(a_lease_lifetime),.lease_generation(a_lease_generation),
        .trusted_lifetime(trusted_lifetime),.trusted_generation(trusted_generation),
        .bus_req_valid(a_bus_req_valid),.bus_req_write(a_bus_req_write),.bus_req_offset(a_bus_req_offset),
        .bus_req_wdata(a_bus_req_wdata),.bus_req_byteenable(a_bus_req_byteenable),.bus_req_ready(a_bus_req_ready),
        .bus_rsp_valid(a_bus_rsp_valid),.bus_rsp_error(a_bus_rsp_error),.bus_rsp_rdata(a_bus_rsp_rdata),.bus_rsp_ready(a_bus_rsp_ready),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_lane(h_req_payload[182:180]),
        .h_req_session(h_req_payload[179:116]),.h_req_token(h_req_payload[115:52]),.h_req_op(h_req_payload[51:48]),
        .h_req_index(h_req_payload[47:32]),.h_req_data(h_req_payload[31:0]),
        .h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),.h_rsp_accepted(h_rsp_accepted),.host_fault(host_fault),.h_drained(h_drained),
        .h_rsp_lane(h_rsp_lane),.h_rsp_session(h_rsp_session),.h_rsp_token(h_rsp_token),.h_rsp_op(h_rsp_op),
        .h_rsp_index(h_rsp_index),.h_rsp_data(h_rsp_data),.h_rsp_result(h_rsp_result),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),
        .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq));
endmodule
