// MIT — offline RX-only composition. Synchronous trusted host envelopes.
// No physical link, MMIO or global IRQ route. TX is deliberately disabled:
// local drain must include TX ownership before a combined session can open.
module atlas_ne2000_host_rx_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer CLAIM_WAIT_CYCLES=4096
)(
    input logic clk,rst,quiesce,peer_reset_confirmed,open_valid,
    input logic [63:0] open_session,
    output logic open_ready,open_accepted,open_rejected,active,drained,
    output logic [63:0] active_session,
    input logic msg_valid,
    input logic [2:0] msg_op,
    input logic [63:0] msg_session,msg_sequence,
    input logic [15:0] msg_length,msg_index,
    input logic [7:0] msg_data,
    input logic msg_last,
    output logic msg_ready,msg_accepted,msg_rejected,result_valid,
    output logic [63:0] result_session,result_sequence,
    output logic [3:0] result_code,
    output logic [1:0] result_transport,
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    wire rx_match;
    wire start_valid,start_ready,byte_valid,byte_last,byte_ready,abort_frame,done_valid,done_ready;
    wire [15:0] start_len;
    wire [7:0] byte_data;
    wire [3:0] done_result;
    atlas_ne2000_session_guard session(
        .clk(clk),.rst(rst),.quiesce(quiesce),
        .local_drained(drained),.peer_reset_confirmed(peer_reset_confirmed),
        .open_valid(open_valid),.open_session(open_session),.open_ready(open_ready),
        .open_accepted(open_accepted),.open_rejected(open_rejected),
        .active(active),.active_session(active_session),
        .rx_session(msg_session),.rx_match(rx_match),
        .tx_session(64'b0),.completion_session(64'b0),.tx_match(),.completion_match());
    atlas_ne2000_host_rx_guard rx(
        .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
        .session_match(rx_match),.active_session(active_session),
        .msg_valid(msg_valid),.msg_op(msg_op),.msg_session(msg_session),.msg_sequence(msg_sequence),
        .msg_length(msg_length),.msg_index(msg_index),.msg_data(msg_data),.msg_last(msg_last),
        .msg_ready(msg_ready),.msg_accepted(msg_accepted),.msg_rejected(msg_rejected),
        .result_valid(result_valid),.result_session(result_session),.result_sequence(result_sequence),
        .result_code(result_code),.result_transport(result_transport),.drained(drained),
        .nic_start_valid(start_valid),.nic_start_ready(start_ready),.nic_start_len(start_len),
        .nic_byte_valid(byte_valid),.nic_byte_last(byte_last),.nic_byte_data(byte_data),
        .nic_byte_ready(byte_ready),.nic_abort(abort_frame),
        .nic_done_valid(done_valid),.nic_done_ready(done_ready),.nic_done_result(done_result));
    atlas_ne2000_rx_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .CLAIM_WAIT_CYCLES(CLAIM_WAIT_CYCLES),.ENABLE_TX(0)) nic(
        .clk(clk),.rst(rst),.start_valid(start_valid),.start_ready(start_ready),.start_len(start_len),
        .byte_valid(byte_valid),.byte_last(byte_last),.byte_data(byte_data),.byte_ready(byte_ready),
        .abort_frame(abort_frame),.done_valid(done_valid),.done_ready(done_ready),.done_result(done_result),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
        .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
        .tx_result_valid(),.tx_result_ready(1'b0),.tx_result(),.tx_frame_len(),
        .tx_read_req(1'b0),.tx_read_index(16'b0),.tx_read_ready(),.tx_read_valid(),
        .tx_read_error(),.tx_read_byte(),.tx_result_ticket(),
        .tx_complete_valid(1'b0),.tx_complete_ok(1'b0),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),
        .host_admit(1'b1),.host_abort_valid(1'b0),.host_abort_ticket(64'b0),
        .host_pending(),.host_cancel(),.host_ticket(),.host_drained(),.host_abort_ready(),.host_abort_accepted());
endmodule
