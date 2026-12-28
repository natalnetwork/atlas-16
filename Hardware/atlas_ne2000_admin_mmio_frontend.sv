// MIT — offline protected relative MMIO wrapper for actual retained NIC.
// The trusted lease provider is external, separate from ordinary host
// traffic and peer reset proof. No physical HPS address or board profile.
module atlas_ne2000_admin_mmio_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,a_clk,rst,
    input logic hps_reset_active,service_loss,peer_reset_confirmed,
    input logic ingress_fence,service_authorized,
    input logic [63:0] boot_lifetime,lease_lifetime,lease_generation,
    output logic [63:0] trusted_lifetime,trusted_generation,
    input logic bus_req_valid,bus_req_write,
    input logic [5:0] bus_req_offset,
    input logic [31:0] bus_req_wdata,
    input logic [3:0] bus_req_byteenable,
    output logic bus_req_ready,bus_rsp_valid,bus_rsp_error,
    output logic [31:0] bus_rsp_rdata,
    input logic bus_rsp_ready,
    input logic h_req_valid,
    output logic h_req_ready,
    input logic [2:0] h_req_lane,
    input logic [63:0] h_req_session,h_req_token,
    input logic [3:0] h_req_op,
    input logic [15:0] h_req_index,
    input logic [31:0] h_req_data,
    output logic h_rsp_valid,
    input logic h_rsp_ready,
    output logic h_rsp_accepted,host_fault,h_drained,
    output logic [2:0] h_rsp_lane,
    output logic [63:0] h_rsp_session,h_rsp_token,
    output logic [3:0] h_rsp_op,
    output logic [15:0] h_rsp_index,
    output logic [31:0] h_rsp_data,
    output logic [1:0] h_rsp_result,
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    wire owner_fence;
    wire [63:0] access_lifetime,access_generation,offer_epoch,offer_arg,offer_expected_last;
    wire offer_valid,offer_ready,retire_valid,retire_ready;
    wire [2:0] offer_op;
    wire [194:0] retire_key,view_key;
    wire [63:0] view_lifetime,view_generation,last_id;
    wire [2:0] view_state;
    wire [396:0] view_response;
    wire view_response_valid,ingress_locked;
    assign trusted_lifetime=view_lifetime;
    assign trusted_generation=view_generation;
    atlas_ne2000_admin_mmio adapter(
        .clk(a_clk),.rst(rst),.ingress_fence(ingress_fence),.service_authorized(service_authorized),
        .lease_lifetime(lease_lifetime),.lease_generation(lease_generation),
        .bus_req_valid(bus_req_valid),.bus_req_write(bus_req_write),.bus_req_offset(bus_req_offset),
        .bus_req_wdata(bus_req_wdata),.bus_req_byteenable(bus_req_byteenable),.bus_req_ready(bus_req_ready),
        .bus_rsp_valid(bus_rsp_valid),.bus_rsp_error(bus_rsp_error),.bus_rsp_rdata(bus_rsp_rdata),.bus_rsp_ready(bus_rsp_ready),
        .owner_fence(owner_fence),.access_lifetime(access_lifetime),.access_generation(access_generation),
        .offer_valid(offer_valid),.offer_ready(offer_ready),.offer_epoch(offer_epoch),.offer_arg(offer_arg),
        .offer_expected_last(offer_expected_last),.offer_op(offer_op),
        .retire_valid(retire_valid),.retire_ready(retire_ready),.retire_key(retire_key),
        .view_lifetime(view_lifetime),.view_generation(view_generation),.last_id(last_id),.view_state(view_state),
        .view_key(view_key),.view_response(view_response),.view_response_valid(view_response_valid),.ingress_locked(ingress_locked));
    atlas_ne2000_retained_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) retained(
        .clk(clk),.h_clk(h_clk),.a_clk(a_clk),.rst(rst),.hps_reset_active(hps_reset_active),
        .service_loss(service_loss),.peer_reset_confirmed(peer_reset_confirmed),.ingress_fence(owner_fence),
        .boot_lifetime(boot_lifetime),.access_lifetime(access_lifetime),.access_generation(access_generation),
        .offer_valid(offer_valid),.offer_ready(offer_ready),.offer_epoch(offer_epoch),.offer_arg(offer_arg),
        .offer_expected_last(offer_expected_last),.offer_op(offer_op),
        .retire_valid(retire_valid),.retire_ready(retire_ready),.retire_key(retire_key),
        .view_lifetime(view_lifetime),.view_generation(view_generation),.last_id(last_id),.view_state(view_state),
        .view_key(view_key),.view_response(view_response),.view_response_valid(view_response_valid),.ingress_locked(ingress_locked),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_lane(h_req_lane),
        .h_req_session(h_req_session),.h_req_token(h_req_token),.h_req_op(h_req_op),.h_req_index(h_req_index),.h_req_data(h_req_data),
        .h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),.h_rsp_accepted(h_rsp_accepted),.host_fault(host_fault),.h_drained(h_drained),
        .h_rsp_lane(h_rsp_lane),.h_rsp_session(h_rsp_session),.h_rsp_token(h_rsp_token),.h_rsp_op(h_rsp_op),
        .h_rsp_index(h_rsp_index),.h_rsp_data(h_rsp_data),.h_rsp_result(h_rsp_result),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),
        .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq));
endmodule
