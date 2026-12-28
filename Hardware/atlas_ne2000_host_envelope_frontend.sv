// MIT — local synchronous composition only. No physical HPS address/CDC.
// The public ordinary transport has exactly one bounded envelope.
module atlas_ne2000_host_envelope_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,rst,quiesce,peer_reset_confirmed,open_valid,
    input logic [63:0] open_session,
    output logic active,open_ready,open_accepted,open_rejected,drained,
    output logic [63:0] active_session,
    input logic h_req_valid,
    output logic h_req_ready,
    input logic [2:0] h_req_lane,
    input logic [63:0] h_req_session,h_req_token,
    input logic [3:0] h_req_op,
    input logic [15:0] h_req_index,
    input logic [31:0] h_req_data,
    output logic h_rsp_valid,
    input logic h_rsp_ready,
    output logic h_rsp_accepted,host_fault,
    output logic [2:0] h_rsp_lane,
    output logic [63:0] h_rsp_session,h_rsp_token,
    output logic [3:0] h_rsp_op,
    output logic [15:0] h_rsp_index,
    output logic [31:0] h_rsp_data,
    output logic [1:0] h_rsp_result,
    // Separate trusted administration; never ordinary envelope operations.
    input logic host_abort_valid,
    input logic [63:0] host_abort_ticket,
    output logic host_pending,host_abort_ready,host_abort_accepted,
    output logic [63:0] host_ticket,
    // Actual guest NE2000 port interface.
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq
);
    wire [4:0] p_valid,p_ready,p_rvalid,p_rready,p_ok;
    wire [319:0] p_session,p_token,p_rs,p_rt;
    wire [14:0] p_op,p_ro;
    wire [79:0] p_index;
    wire [159:0] p_data,p_rd;
    wire [1:0] result_valid,word_fault;
    wire [127:0] result_session,result_token;
    wire [3:0] result_code;
    wire envelope_fault,envelope_drained,nic_fault;
    assign host_fault=envelope_fault||nic_fault||(|word_fault);
    // A word operation has no read data; op8 observes its separate
    // actual-message result. View lanes provide three 32-bit responses.
    assign p_rd[63:0]=64'b0;
    atlas_ne2000_host_envelope envelope(
        .clk(clk),.rst(rst),.active(active),.open(open_accepted),
        .epoch(active_session),.next_epoch(open_session),
        .req_valid(h_req_valid),.req_ready(h_req_ready),
        .req_lane(h_req_lane),.req_session(h_req_session),.req_token(h_req_token),
        .req_op(h_req_op),.req_index(h_req_index),.req_data(h_req_data),
        .rsp_valid(h_rsp_valid),.rsp_ready(h_rsp_ready),.rsp_accepted(h_rsp_accepted),
        .fault(envelope_fault),.drained(envelope_drained),
        .rsp_lane(h_rsp_lane),.rsp_session(h_rsp_session),.rsp_token(h_rsp_token),
        .rsp_op(h_rsp_op),.rsp_index(h_rsp_index),.rsp_data(h_rsp_data),.rsp_result(h_rsp_result),
        .p_valid(p_valid),.p_ready(p_ready),.p_rvalid(p_rvalid),.p_rready(p_rready),
        .p_ok(p_ok),.p_session(p_session),.p_token(p_token),.p_rs(p_rs),.p_rt(p_rt),
        .p_op(p_op),.p_ro(p_ro),.p_index(p_index),.p_data(p_data),.p_rd(p_rd),
        .result_valid(result_valid),.result_session(result_session),.result_token(result_token),.result_code(result_code));
    atlas_ne2000_host_word_frontend #(
        .SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),
        .ENABLE_VIEWS(1),.ENABLE_EXTERNAL_DRAIN(1)) nic(
        .clk(clk),.rst(rst),.quiesce(quiesce),.peer_reset_confirmed(peer_reset_confirmed),
        .open_valid(open_valid),.open_session(open_session),.active(active),
        .open_ready(open_ready),.open_accepted(open_accepted),.open_rejected(open_rejected),
        .drained(drained),.external_drained(envelope_drained),.active_session(active_session),
        .word_req_valid(p_valid[1:0]),.word_req_ready(p_ready[1:0]),
        .word_req_session(p_session[127:0]),.word_req_token(p_token[127:0]),
        .word_req_op(p_op[5:0]),.word_req_index(p_index[31:0]),.word_req_data(p_data[63:0]),
        .word_rsp_valid(p_rvalid[1:0]),.word_rsp_ready(p_rready[1:0]),
        .word_rsp_accepted(p_ok[1:0]),.word_rsp_session(p_rs[127:0]),.word_rsp_token(p_rt[127:0]),
        .word_rsp_op(p_ro[5:0]),.word_result_valid(result_valid),.word_fault(word_fault),.word_drained(),
        .word_result_session(result_session),.word_result_token(result_token),.word_result_code(result_code),
        .view_req_valid(p_valid[4:2]),.view_req_ready(p_ready[4:2]),
        .view_req_session(p_session[319:128]),.view_req_token(p_token[319:128]),
        .view_req_op(p_op[14:6]),.view_req_index(p_index[79:32]),
        .view_rsp_valid(p_rvalid[4:2]),.view_rsp_ready(p_rready[4:2]),
        .view_rsp_accepted(p_ok[4:2]),.view_rsp_session(p_rs[319:128]),.view_rsp_token(p_rt[319:128]),
        .view_rsp_op(p_ro[14:6]),.view_rsp_data(p_rd[159:64]),.view_current(),.view_stale(),.view_drained(),
        .descriptor_valid(),.byte_valid(),.fault(nic_fault),.descriptor_session(),.descriptor_ticket(),
        .byte_session(),.byte_ticket(),.descriptor_length(),.byte_index(),.byte_data(),.byte_ready(1'b0),
        .host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
        .host_pending(host_pending),.host_abort_ready(host_abort_ready),
        .host_abort_accepted(host_abort_accepted),.host_ticket(host_ticket),
        .rx_result_valid(),.rx_result_session(),.rx_result_sequence(),.rx_result_code(),.rx_result_transport(),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),
        .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq));
endmodule
