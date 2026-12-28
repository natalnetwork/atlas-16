// MIT — optional three-clock actual NIC with independent trusted admin.
// No physical HPS address/PHY or external loss/peer-reset proof source.
module atlas_ne2000_three_clock_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,a_clk,rst,loss,peer_reset_confirmed,
    input logic a_cmd_valid,
    output logic a_cmd_ready,
    input logic [63:0] a_cmd_epoch,a_cmd_id,a_cmd_arg,
    input logic [2:0] a_cmd_op,
    output logic a_rsp_valid,
    input logic a_rsp_ready,
    output logic [63:0] a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,
    output logic [2:0] a_rsp_op,
    output logic [1:0] a_rsp_result,
    output logic [7:0] a_rsp_status,
    output logic [63:0] a_rsp_session,a_rsp_ticket,
    output logic a_drained,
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
    // All raw admin signals remain NIC-clock internal. In particular,
    // live epoch/exhausted is not presented for async source sampling.
    wire admin_valid,admin_ready,admin_rsp_valid,admin_rsp_ready;
    wire [63:0] admin_epoch,admin_id,admin_arg,admin_rsp_epoch,admin_rsp_id,
                admin_rsp_arg,admin_rsp_next_epoch,admin_rsp_session,admin_rsp_ticket,admin_live_epoch;
    wire [2:0] admin_op,admin_rsp_op;
    wire [1:0] admin_rsp_result;
    wire [7:0] admin_rsp_status;
    wire admin_exhausted;
    atlas_ne2000_admin_cdc admin_transport(
        .clk(clk),.a_clk(a_clk),.rst(rst),.loss(loss),
        .a_cmd_valid(a_cmd_valid),.a_cmd_ready(a_cmd_ready),
        .a_cmd_epoch(a_cmd_epoch),.a_cmd_id(a_cmd_id),.a_cmd_arg(a_cmd_arg),.a_cmd_op(a_cmd_op),
        .a_rsp_valid(a_rsp_valid),.a_rsp_ready(a_rsp_ready),
        .a_rsp_epoch(a_rsp_epoch),.a_rsp_id(a_rsp_id),.a_rsp_arg(a_rsp_arg),.a_rsp_next_epoch(a_rsp_next_epoch),
        .a_rsp_op(a_rsp_op),.a_rsp_result(a_rsp_result),.a_rsp_status(a_rsp_status),
        .a_rsp_session(a_rsp_session),.a_rsp_ticket(a_rsp_ticket),.a_drained(a_drained),
        .admin_valid(admin_valid),.admin_ready(admin_ready),
        .admin_epoch(admin_epoch),.admin_id(admin_id),.admin_arg(admin_arg),.admin_op(admin_op),
        .admin_rsp_valid(admin_rsp_valid),.admin_rsp_ready(admin_rsp_ready),
        .admin_rsp_epoch(admin_rsp_epoch),.admin_rsp_id(admin_rsp_id),.admin_rsp_arg(admin_rsp_arg),
        .admin_rsp_next_epoch(admin_rsp_next_epoch),.admin_rsp_op(admin_rsp_op),.admin_rsp_result(admin_rsp_result),
        .admin_rsp_status(admin_rsp_status),.admin_rsp_session(admin_rsp_session),.admin_rsp_ticket(admin_rsp_ticket));
    atlas_ne2000_supervised_frontend #(
        .SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) core(
        .clk(clk),.h_clk(h_clk),.rst(rst),.loss(loss),.peer_reset_confirmed(peer_reset_confirmed),
        .admin_valid(admin_valid),.admin_ready(admin_ready),
        .admin_epoch(admin_epoch),.admin_id(admin_id),.admin_arg(admin_arg),.admin_op(admin_op),
        .admin_rsp_valid(admin_rsp_valid),.admin_rsp_ready(admin_rsp_ready),
        .admin_rsp_epoch(admin_rsp_epoch),.admin_rsp_id(admin_rsp_id),.admin_rsp_arg(admin_rsp_arg),
        .admin_rsp_next_epoch(admin_rsp_next_epoch),.admin_rsp_op(admin_rsp_op),.admin_rsp_result(admin_rsp_result),
        .admin_rsp_status(admin_rsp_status),.admin_rsp_session(admin_rsp_session),.admin_rsp_ticket(admin_rsp_ticket),
        .admin_live_epoch(admin_live_epoch),.admin_exhausted(admin_exhausted),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_lane(h_req_lane),
        .h_req_session(h_req_session),.h_req_token(h_req_token),.h_req_op(h_req_op),
        .h_req_index(h_req_index),.h_req_data(h_req_data),.h_rsp_valid(h_rsp_valid),
        .h_rsp_ready(h_rsp_ready),.h_rsp_accepted(h_rsp_accepted),.host_fault(host_fault),.h_drained(h_drained),
        .h_rsp_lane(h_rsp_lane),.h_rsp_session(h_rsp_session),.h_rsp_token(h_rsp_token),
        .h_rsp_op(h_rsp_op),.h_rsp_index(h_rsp_index),.h_rsp_data(h_rsp_data),.h_rsp_result(h_rsp_result),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),
        .req_port(req_port),.req_wdata(req_wdata),.req_ready(req_ready),
        .rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),
        .rsp_rdata(rsp_rdata),.irq(irq));
endmodule
