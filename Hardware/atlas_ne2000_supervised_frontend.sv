// MIT — optional actual dual-clock NE2000 data plane with local trusted
// administrative endpoint. There is no physical HPS adapter or address.
// Admin and loss/proof belong to clk; ordinary envelope belongs to h_clk.
module atlas_ne2000_supervised_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,rst,loss,peer_reset_confirmed,
    input logic admin_valid,
    output logic admin_ready,
    input logic [63:0] admin_epoch,admin_id,admin_arg,
    input logic [2:0] admin_op,
    output logic admin_rsp_valid,
    input logic admin_rsp_ready,
    output logic [63:0] admin_rsp_epoch,admin_rsp_id,admin_rsp_arg,admin_rsp_next_epoch,
    output logic [2:0] admin_rsp_op,
    output logic [1:0] admin_rsp_result,
    output logic [7:0] admin_rsp_status,
    output logic [63:0] admin_rsp_session,admin_rsp_ticket,admin_live_epoch,
    output logic admin_exhausted,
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
    wire stop,quiesce,transport_reset,peer_proof,stopped,drained,nic_drained;
    wire active,open_valid,open_ready,open_accepted,open_rejected;
    wire [63:0] active_session,open_session;
    wire host_pending,host_abort_valid,host_abort_ready,host_abort_accepted;
    wire [63:0] host_ticket,host_abort_ticket;
    atlas_ne2000_supervisor supervisor(
        .clk(clk),.rst(rst),.loss(loss),.peer_reset_confirmed(peer_reset_confirmed),
        .cmd_valid(admin_valid),.cmd_ready(admin_ready),.cmd_epoch(admin_epoch),
        .cmd_id(admin_id),.cmd_arg(admin_arg),.cmd_op(admin_op),
        .rsp_valid(admin_rsp_valid),.rsp_ready(admin_rsp_ready),
        .rsp_epoch(admin_rsp_epoch),.rsp_id(admin_rsp_id),.rsp_arg(admin_rsp_arg),
        .rsp_next_epoch(admin_rsp_next_epoch),.rsp_op(admin_rsp_op),.rsp_result(admin_rsp_result),
        .rsp_status(admin_rsp_status),.rsp_session(admin_rsp_session),.rsp_ticket(admin_rsp_ticket),
        .epoch(admin_live_epoch),.exhausted(admin_exhausted),.stop(stop),
        .quiesce(quiesce),.transport_reset(transport_reset),.peer_proof(peer_proof),
        .open_valid(open_valid),.host_abort_valid(host_abort_valid),.open_session(open_session),
        .host_abort_ticket(host_abort_ticket),.stopped(stopped),.drained(drained),.active(active),
        .host_pending(host_pending),.open_ready(open_ready),.host_abort_ready(host_abort_ready),
        .active_session(active_session),.host_ticket(host_ticket),.open_accepted(open_accepted),
        .host_abort_accepted(host_abort_accepted));
    // The ordinary host cannot directly drive privileged pins. Actual
    // return predicates are wired directly, not predicted by the wrapper.
    atlas_ne2000_host_cdc_frontend #(
        .SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) nic(
        .clk(clk),.h_clk(h_clk),.rst(rst),.quiesce(quiesce),
        .peer_reset_confirmed(peer_proof),.open_valid(open_valid),
        .stop(stop),.transport_reset(transport_reset),.stopped(stopped),
        .h_drained(h_drained),.nic_drained(nic_drained),.open_session(open_session),
        .active(active),.open_ready(open_ready),.open_accepted(open_accepted),
        .open_rejected(open_rejected),.drained(drained),.active_session(active_session),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_lane(h_req_lane),
        .h_req_session(h_req_session),.h_req_token(h_req_token),.h_req_op(h_req_op),
        .h_req_index(h_req_index),.h_req_data(h_req_data),.h_rsp_valid(h_rsp_valid),
        .h_rsp_ready(h_rsp_ready),.h_rsp_accepted(h_rsp_accepted),.host_fault(host_fault),
        .h_rsp_lane(h_rsp_lane),.h_rsp_session(h_rsp_session),.h_rsp_token(h_rsp_token),
        .h_rsp_op(h_rsp_op),.h_rsp_index(h_rsp_index),.h_rsp_data(h_rsp_data),.h_rsp_result(h_rsp_result),
        .host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
        .host_pending(host_pending),.host_abort_ready(host_abort_ready),
        .host_abort_accepted(host_abort_accepted),.host_ticket(host_ticket),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),
        .req_port(req_port),.req_wdata(req_wdata),.req_ready(req_ready),
        .rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),
        .rsp_rdata(rsp_rdata),.irq(irq));
endmodule
