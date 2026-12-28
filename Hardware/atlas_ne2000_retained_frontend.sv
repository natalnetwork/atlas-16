// MIT — optional retained admin owner with actual three-clock NIC.
// The external protected ingress and independent peer proof are prerequisites.
// No physical HPS addresses, board wiring or guest privileged bypass.
module atlas_ne2000_retained_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,a_clk,rst,
    input logic hps_reset_active,service_loss,peer_reset_confirmed,
    input logic ingress_fence,
    input logic [63:0] boot_lifetime,access_lifetime,access_generation,
    input logic offer_valid,
    output logic offer_ready,
    input logic [63:0] offer_epoch,offer_arg,offer_expected_last,
    input logic [2:0] offer_op,
    input logic retire_valid,
    output logic retire_ready,
    input logic [194:0] retire_key,
    output logic [63:0] view_lifetime,view_generation,last_id,
    output logic [2:0] view_state,
    output logic [194:0] view_key,
    output logic [396:0] view_response,
    output logic view_response_valid,ingress_locked,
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
    wire loss;
    atlas_ne2000_hps_loss reset_source(
        .clk(clk),.rst(rst),.hps_reset_active(hps_reset_active),
        .service_loss(service_loss),.loss(loss));
    wire command_valid,command_ready,response_valid,response_ready,a_drained;
    wire [194:0] command;
    wire [396:0] response;
    atlas_ne2000_admin_owner owner(
        .clk(a_clk),.rst(rst),.ingress_fence(ingress_fence),
        .boot_lifetime(boot_lifetime),.access_lifetime(access_lifetime),
        .access_generation(access_generation),.offer_valid(offer_valid),.offer_ready(offer_ready),
        .offer_epoch(offer_epoch),.offer_arg(offer_arg),.offer_expected_last(offer_expected_last),
        .offer_op(offer_op),.retire_valid(retire_valid),.retire_ready(retire_ready),.retire_key(retire_key),
        .command_valid(command_valid),.command_ready(command_ready),.command(command),
        .response_valid(response_valid),.response_ready(response_ready),.response(response),
        .view_lifetime(view_lifetime),.view_generation(view_generation),.last_id(last_id),
        .view_state(view_state),.view_key(view_key),.view_response(view_response),
        .view_response_valid(view_response_valid),.ingress_locked(ingress_locked));

    atlas_ne2000_three_clock_frontend #(
        .SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)
    ) nic(
        .clk(clk),.h_clk(h_clk),.a_clk(a_clk),.rst(rst),.loss(loss),
        .peer_reset_confirmed(peer_reset_confirmed),
        .a_cmd_valid(command_valid),.a_cmd_ready(command_ready),
        .a_cmd_epoch(command[194:131]),.a_cmd_id(command[130:67]),
        .a_cmd_arg(command[66:3]),.a_cmd_op(command[2:0]),
        .a_rsp_valid(response_valid),.a_rsp_ready(response_ready),
        .a_rsp_epoch(response[396:333]),.a_rsp_id(response[332:269]),
        .a_rsp_arg(response[268:205]),.a_rsp_next_epoch(response[204:141]),
        .a_rsp_op(response[140:138]),.a_rsp_result(response[137:136]),
        .a_rsp_status(response[135:128]),.a_rsp_session(response[127:64]),
        .a_rsp_ticket(response[63:0]),.a_drained(a_drained),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_lane(h_req_lane),
        .h_req_session(h_req_session),.h_req_token(h_req_token),.h_req_op(h_req_op),.h_req_index(h_req_index),.h_req_data(h_req_data),
        .h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),.h_rsp_accepted(h_rsp_accepted),.host_fault(host_fault),.h_drained(h_drained),
        .h_rsp_lane(h_rsp_lane),.h_rsp_session(h_rsp_session),.h_rsp_token(h_rsp_token),.h_rsp_op(h_rsp_op),.h_rsp_index(h_rsp_index),.h_rsp_data(h_rsp_data),.h_rsp_result(h_rsp_result),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),.req_ready(req_ready),
        .rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq));
endmodule
