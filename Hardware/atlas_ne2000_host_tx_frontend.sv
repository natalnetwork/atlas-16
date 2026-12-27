// MIT — synchronous, offline TX-only composition. Real NIC register bank
// and SRAM; trusted host envelopes, no Ethernet wire or guest MMIO route.
// Administrative abort is separate trusted supervisor action, not host op.
module atlas_ne2000_host_tx_frontend(
    input logic clk,rst,quiesce,peer_reset_confirmed,open_valid,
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
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    wire tx_match,host_cancel,host_drained;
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
        .rx_session(64'b0),.rx_match(),.tx_session(msg_session),.tx_match(tx_match),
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
        .fault(fault),.drained(drained),
        .peer_pending(host_pending),.peer_ticket(host_ticket),.peer_cancel(host_cancel),.peer_drained(host_drained),
        .peer_result_valid(result_valid),.peer_result_ticket(result_ticket),.peer_length(frame_len),.peer_result(result),
        .peer_result_ready(result_ready),.peer_read_req(read_req),.peer_read_index(read_index),
        .peer_read_ready(read_ready),.peer_read_valid(read_valid),.peer_read_error(read_error),.peer_read_byte(read_byte),
        .peer_complete_valid(complete_valid),.peer_complete_ok(complete_ok),.peer_complete_ticket(complete_ticket),
        .peer_complete_ready(complete_ready),.peer_complete_accepted(complete_accepted));
    atlas_ne2000_tx_frontend #(.ENABLE_HOST_CONTROL(1)) nic(
        .clk(clk),.rst(rst),.req_valid(req_valid),.req_write(req_write),.req_word(req_word),
        .req_port(req_port),.req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),
        .rsp_ready(rsp_ready),.rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
        // No RX owner in this composition. Future shared RX/TX session
        // must additionally prove RX drain on the same physical SRAM.
        .frame_begin_valid(1'b0),.frame_end_valid(1'b0),.frame_begin_ready(),.frame_end_ready(),.frame_owned(),
        .frame_req_valid(1'b0),.frame_req_write(1'b0),.frame_addr(16'b0),.frame_wdata(8'b0),
        .frame_req_ready(),.frame_rsp_valid(),.frame_rsp_error(),.frame_rdata(),.frame_rsp_ready(1'b0),
        .frame_commit_valid(1'b0),.frame_commit_ready(),.frame_commit_next_page(8'b0),
        .frame_commit_status(8'b0),.frame_commit_count(16'b0),.frame_fault_valid(1'b0),.frame_fault_kind(2'b0),.frame_fault_ready(),
        .rx_pstart(),.rx_pstop(),.rx_bnry(),.rx_curr(),.rx_station_mac(),.rx_allow_broadcast(),.rx_monitor(),.rx_started(),
        .result_valid(result_valid),.result_ready(result_ready),.result(result),.frame_len(frame_len),
        .read_req(read_req),.read_index(read_index),.read_ready(read_ready),.read_valid(read_valid),
        .read_error(read_error),.read_byte(read_byte),.result_ticket(result_ticket),
        .complete_valid(complete_valid),.complete_ok(complete_ok),.complete_ticket(complete_ticket),
        .complete_ready(complete_ready),.complete_accepted(complete_accepted),
        .host_admit(active),.host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
        .host_pending(host_pending),.host_cancel(host_cancel),.host_drained(host_drained),
        .host_ticket(host_ticket),.host_abort_ready(host_abort_ready),.host_abort_accepted(host_abort_accepted));
endmodule
