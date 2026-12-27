// MIT — synchronous offline full-duplex host composition. ONE real NIC
// register bank and SRAM; independent envelopes, shared trusted session.
// Administrative abort is separate trusted supervisor action, not host op.
module atlas_ne2000_host_full_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192,
    parameter integer ENABLE_TRANSPORT_DRAIN=0
)(
    input logic clk,rst,quiesce,peer_reset_confirmed,open_valid,
    // Optional additional actual transport owner drain. Legacy direct envelopes do not use it.
    input logic transport_drained,
    input logic [63:0] open_session,
    output logic active,open_ready,open_accepted,open_rejected,drained,
    output logic [63:0] active_session,
    input logic msg_valid,
    input logic [1:0] msg_op,
    input logic [63:0] msg_session,msg_ticket,
    input logic [15:0] msg_index,
    input logic msg_ok,
    output logic msg_ready,msg_accepted,msg_rejected,descriptor_valid,byte_valid,fault,
    output logic [63:0] descriptor_session,descriptor_ticket,byte_session,byte_ticket,
    output logic [15:0] descriptor_length,byte_index,
    output logic [7:0] byte_data,
    input logic byte_ready,
    input logic host_abort_valid,
    input logic [63:0] host_abort_ticket,
    output logic host_pending,host_abort_ready,host_abort_accepted,
    output logic [63:0] host_ticket,
    input logic rx_msg_valid,
    input logic [2:0] rx_msg_op,
    input logic [63:0] rx_msg_session,rx_msg_sequence,
    input logic [15:0] rx_msg_length,rx_msg_index,
    input logic [7:0] rx_msg_data,
    input logic rx_msg_last,
    output logic rx_msg_ready,rx_msg_accepted,rx_msg_rejected,rx_result_valid,
    output logic [63:0] rx_result_session,rx_result_sequence,
    output logic [3:0] rx_result_code,
    output logic [1:0] rx_result_transport,
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    wire tx_match,rx_match,host_cancel,host_drained,rx_drained,tx_drained;
    wire start_valid,start_ready,rx_byte_valid,rx_byte_last,rx_byte_ready,abort_frame,done_valid,done_ready;
    wire [15:0] start_len;
    wire [7:0] rx_byte_data;
    wire [3:0] done_result;
    assign drained=rx_drained&&tx_drained&&(!ENABLE_TRANSPORT_DRAIN||transport_drained);
    wire result_valid,result_ready,read_req,read_ready,read_valid,read_error;
    wire [63:0] result_ticket;
    wire [15:0] frame_len,read_index;
    wire [1:0] result;
    wire [7:0] read_byte;
    wire complete_valid,complete_ok,complete_ready,complete_accepted;
    wire [63:0] complete_ticket;
    atlas_ne2000_session_guard session(
        .clk(clk),.rst(rst),.quiesce(quiesce),
        .local_drained(drained),.peer_reset_confirmed(peer_reset_confirmed),
        .open_valid(open_valid),.open_session(open_session),.open_ready(open_ready),
        .open_accepted(open_accepted),.open_rejected(open_rejected),
        .active(active),.active_session(active_session),
        .rx_session(rx_msg_session),.rx_match(rx_match),.tx_session(msg_session),.tx_match(tx_match),
        .completion_session(64'b0),.completion_match());
    atlas_ne2000_host_tx_guard tx(
        .clk(clk),.rst(rst),.session_active(active),.session_match(tx_match),
        .active_session(active_session),.msg_valid(msg_valid),.msg_op(msg_op),
        .msg_session(msg_session),.msg_ticket(msg_ticket),.msg_index(msg_index),.msg_ok(msg_ok),
        .msg_ready(msg_ready),.msg_accepted(msg_accepted),.msg_rejected(msg_rejected),
        .descriptor_valid(descriptor_valid),.descriptor_session(descriptor_session),
        .descriptor_ticket(descriptor_ticket),.descriptor_length(descriptor_length),
        .byte_valid(byte_valid),.byte_ready(byte_ready),.byte_session(byte_session),
        .byte_ticket(byte_ticket),.byte_index(byte_index),.byte_data(byte_data),
        .fault(fault),.drained(tx_drained),
        .peer_pending(host_pending),.peer_ticket(host_ticket),.peer_cancel(host_cancel),.peer_drained(host_drained),
        .peer_result_valid(result_valid),.peer_result_ticket(result_ticket),.peer_length(frame_len),.peer_result(result),
        .peer_result_ready(result_ready),.peer_read_req(read_req),.peer_read_index(read_index),
        .peer_read_ready(read_ready),.peer_read_valid(read_valid),.peer_read_error(read_error),.peer_read_byte(read_byte),
        .peer_complete_valid(complete_valid),.peer_complete_ok(complete_ok),.peer_complete_ticket(complete_ticket),
        .peer_complete_ready(complete_ready),.peer_complete_accepted(complete_accepted));
    atlas_ne2000_host_rx_guard rx(
        .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
        .session_match(rx_match),.active_session(active_session),
        .msg_valid(rx_msg_valid),.msg_op(rx_msg_op),.msg_session(rx_msg_session),.msg_sequence(rx_msg_sequence),
        .msg_length(rx_msg_length),.msg_index(rx_msg_index),.msg_data(rx_msg_data),.msg_last(rx_msg_last),
        .msg_ready(rx_msg_ready),.msg_accepted(rx_msg_accepted),.msg_rejected(rx_msg_rejected),
        .result_valid(rx_result_valid),.result_session(rx_result_session),.result_sequence(rx_result_sequence),
        .result_code(rx_result_code),.result_transport(rx_result_transport),.drained(rx_drained),
        .nic_start_valid(start_valid),.nic_start_ready(start_ready),.nic_start_len(start_len),
        .nic_byte_valid(rx_byte_valid),.nic_byte_last(rx_byte_last),.nic_byte_data(rx_byte_data),
        .nic_byte_ready(rx_byte_ready),.nic_abort(abort_frame),
        .nic_done_valid(done_valid),.nic_done_ready(done_ready),.nic_done_result(done_result));
    atlas_ne2000_rx_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .ENABLE_TX(1),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),.ENABLE_HOST_CONTROL(1)) nic(
        .clk(clk),.rst(rst),.start_valid(start_valid),.start_ready(start_ready),.start_len(start_len),
        .byte_valid(rx_byte_valid),.byte_last(rx_byte_last),.byte_data(rx_byte_data),.byte_ready(rx_byte_ready),
        .abort_frame(abort_frame),.done_valid(done_valid),.done_ready(done_ready),.done_result(done_result),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
        .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
        .tx_result_valid(result_valid),.tx_result_ready(result_ready),.tx_result(result),.tx_frame_len(frame_len),
        .tx_read_req(read_req),.tx_read_index(read_index),.tx_read_ready(read_ready),.tx_read_valid(read_valid),
        .tx_read_error(read_error),.tx_read_byte(read_byte),.tx_result_ticket(result_ticket),
        .tx_complete_valid(complete_valid),.tx_complete_ok(complete_ok),.tx_complete_ticket(complete_ticket),
        .tx_complete_ready(complete_ready),.tx_complete_accepted(complete_accepted),
        .host_admit(active),.host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
        .host_pending(host_pending),.host_cancel(host_cancel),.host_drained(host_drained),
        .host_ticket(host_ticket),.host_abort_ready(host_abort_ready),.host_abort_accepted(host_abort_accepted));
endmodule
