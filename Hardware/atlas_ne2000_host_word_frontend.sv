// MIT — synchronous local word-command bridge to one actual NE2000 NIC.
// Lane 0 RX, lane 1 TX; flat vectors use little lane order (lane 0 low).
// No physical bus address, external transport, CDC or Ethernet service.
// Optional three coherent local output view lanes; legacy direct typed
// outputs remain observable, but only view release consumes in view mode.
module atlas_ne2000_host_word_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192,
    parameter integer ENABLE_VIEWS=0,
    parameter integer ENABLE_EXTERNAL_DRAIN=0
)(
    input logic clk,rst,quiesce,peer_reset_confirmed,open_valid,
    input logic external_drained,
    input logic [63:0] open_session,
    output logic active,open_ready,open_accepted,open_rejected,drained,
    output logic [63:0] active_session,
    input logic [1:0] word_req_valid,
    output logic [1:0] word_req_ready,
    input logic [127:0] word_req_session,word_req_token,
    input logic [5:0] word_req_op,
    input logic [31:0] word_req_index,
    input logic [63:0] word_req_data,
    output logic [1:0] word_rsp_valid,word_rsp_accepted,
    input logic [1:0] word_rsp_ready,
    output logic [127:0] word_rsp_session,word_rsp_token,
    output logic [5:0] word_rsp_op,
    output logic [1:0] word_result_valid,word_fault,word_drained,
    output logic [127:0] word_result_session,word_result_token,
    output logic [3:0] word_result_code,
    // View lanes 0 RX result (70 bits), 1 TX descriptor (80), 2 byte (88).
    // Passive result/descriptor view releases never acknowledge the NIC.
    input logic [2:0] view_req_valid,
    output logic [2:0] view_req_ready,
    input logic [191:0] view_req_session,view_req_token,
    input logic [8:0] view_req_op,
    input logic [47:0] view_req_index,
    output logic [2:0] view_rsp_valid,view_rsp_accepted,
    input logic [2:0] view_rsp_ready,
    output logic [191:0] view_rsp_session,view_rsp_token,
    output logic [8:0] view_rsp_op,
    output logic [95:0] view_rsp_data,
    output logic [2:0] view_current,view_stale,view_drained,
    output logic descriptor_valid,byte_valid,fault,
    output logic [63:0] descriptor_session,descriptor_ticket,byte_session,byte_ticket,
    output logic [15:0] descriptor_length,byte_index,
    output logic [7:0] byte_data,
    input logic byte_ready,
    input logic host_abort_valid,
    input logic [63:0] host_abort_ticket,
    output logic host_pending,host_abort_ready,host_abort_accepted,
    output logic [63:0] host_ticket,
    output logic rx_result_valid,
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
    wire rx_offer_valid,rx_peer_ready,rx_peer_accepted,rx_peer_rejected;
    wire tx_offer_valid,tx_peer_ready,tx_peer_accepted,tx_peer_rejected;
    wire [63:0] rx_offer_session,tx_offer_session;
    wire [107:0] rx_payload;
    wire [82:0] tx_payload;
    atlas_ne2000_host_word_lane #(.PAYLOAD_BITS(108)) rx_lane(
        .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
        .active_session(active_session),.next_session(open_session),
        .req_valid(word_req_valid[0]),.req_ready(word_req_ready[0]),
        .req_session(word_req_session[63:0]),.req_token(word_req_token[63:0]),
        .req_op(word_req_op[2:0]),.req_index(word_req_index[15:0]),.req_data(word_req_data[31:0]),
        .rsp_valid(word_rsp_valid[0]),.rsp_ready(word_rsp_ready[0]),.rsp_accepted(word_rsp_accepted[0]),
        .rsp_session(word_rsp_session[63:0]),.rsp_token(word_rsp_token[63:0]),.rsp_op(word_rsp_op[2:0]),
        .offer_valid(rx_offer_valid),.offer_payload(rx_payload),.offer_session(rx_offer_session),.offer_token(),
        .peer_ready(rx_peer_ready),.peer_accepted(rx_peer_accepted),.peer_rejected(rx_peer_rejected),
        .result_valid(word_result_valid[0]),.result_session(word_result_session[63:0]),
        .result_token(word_result_token[63:0]),.result_code(word_result_code[1:0]),
        .fault(word_fault[0]),.drained(word_drained[0]));
    atlas_ne2000_host_word_lane #(.PAYLOAD_BITS(83)) tx_lane(
        .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
        .active_session(active_session),.next_session(open_session),
        .req_valid(word_req_valid[1]),.req_ready(word_req_ready[1]),
        .req_session(word_req_session[127:64]),.req_token(word_req_token[127:64]),
        .req_op(word_req_op[5:3]),.req_index(word_req_index[31:16]),.req_data(word_req_data[63:32]),
        .rsp_valid(word_rsp_valid[1]),.rsp_ready(word_rsp_ready[1]),.rsp_accepted(word_rsp_accepted[1]),
        .rsp_session(word_rsp_session[127:64]),.rsp_token(word_rsp_token[127:64]),.rsp_op(word_rsp_op[5:3]),
        .offer_valid(tx_offer_valid),.offer_payload(tx_payload),.offer_session(tx_offer_session),.offer_token(),
        .peer_ready(tx_peer_ready),.peer_accepted(tx_peer_accepted),.peer_rejected(tx_peer_rejected),
        .result_valid(word_result_valid[1]),.result_session(word_result_session[127:64]),
        .result_token(word_result_token[127:64]),.result_code(word_result_code[3:2]),
        .fault(word_fault[1]),.drained(word_drained[1]));
    wire [2:0] view_consume;
    wire actual_byte_ready=ENABLE_VIEWS?view_consume[2]:byte_ready;
    generate if(ENABLE_VIEWS)begin:output_views
        atlas_ne2000_host_view_lane #(.PAYLOAD_BITS(70),.CONSUME_ON_RELEASE(0)) rx_result_view(
            .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
            .active_session(active_session),.next_session(open_session),
            .req_valid(view_req_valid[0]),.req_ready(view_req_ready[0]),
            .req_session(view_req_session[63:0]),.req_token(view_req_token[63:0]),
            .req_op(view_req_op[2:0]),.req_index(view_req_index[15:0]),
            .rsp_valid(view_rsp_valid[0]),.rsp_ready(view_rsp_ready[0]),.rsp_accepted(view_rsp_accepted[0]),
            .rsp_session(view_rsp_session[63:0]),.rsp_token(view_rsp_token[63:0]),
            .rsp_op(view_rsp_op[2:0]),.rsp_data(view_rsp_data[31:0]),
            .source_valid(rx_result_valid),.source_session(rx_result_session),.source_payload({rx_result_transport,rx_result_code,rx_result_sequence}),
            .source_consume(view_consume[0]),.view_current(view_current[0]),
            .view_stale(view_stale[0]),.drained(view_drained[0]));
        atlas_ne2000_host_view_lane #(.PAYLOAD_BITS(80),.CONSUME_ON_RELEASE(0)) tx_descriptor_view(
            .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
            .active_session(active_session),.next_session(open_session),
            .req_valid(view_req_valid[1]),.req_ready(view_req_ready[1]),
            .req_session(view_req_session[127:64]),.req_token(view_req_token[127:64]),
            .req_op(view_req_op[5:3]),.req_index(view_req_index[31:16]),
            .rsp_valid(view_rsp_valid[1]),.rsp_ready(view_rsp_ready[1]),.rsp_accepted(view_rsp_accepted[1]),
            .rsp_session(view_rsp_session[127:64]),.rsp_token(view_rsp_token[127:64]),
            .rsp_op(view_rsp_op[5:3]),.rsp_data(view_rsp_data[63:32]),
            .source_valid(descriptor_valid),.source_session(descriptor_session),.source_payload({descriptor_length,descriptor_ticket}),
            .source_consume(view_consume[1]),.view_current(view_current[1]),
            .view_stale(view_stale[1]),.drained(view_drained[1]));
        atlas_ne2000_host_view_lane #(.PAYLOAD_BITS(88),.CONSUME_ON_RELEASE(1)) tx_byte_view(
            .clk(clk),.rst(rst),.session_active(active),.session_open(open_accepted),
            .active_session(active_session),.next_session(open_session),
            .req_valid(view_req_valid[2]),.req_ready(view_req_ready[2]),
            .req_session(view_req_session[191:128]),.req_token(view_req_token[191:128]),
            .req_op(view_req_op[8:6]),.req_index(view_req_index[47:32]),
            .rsp_valid(view_rsp_valid[2]),.rsp_ready(view_rsp_ready[2]),.rsp_accepted(view_rsp_accepted[2]),
            .rsp_session(view_rsp_session[191:128]),.rsp_token(view_rsp_token[191:128]),
            .rsp_op(view_rsp_op[8:6]),.rsp_data(view_rsp_data[95:64]),
            .source_valid(byte_valid),.source_session(byte_session),.source_payload({byte_data,byte_index,byte_ticket}),
            .source_consume(view_consume[2]),.view_current(view_current[2]),
            .view_stale(view_stale[2]),.drained(view_drained[2]));
    end else begin:legacy_outputs
        // No staged output owner in the direct typed/word-only profile.
        assign view_req_ready=0,view_rsp_valid=0,view_rsp_accepted=0;
        assign view_rsp_session=0,view_rsp_token=0,view_rsp_op=0,view_rsp_data=0;
        assign view_current=0,view_stale=0,view_drained=3'b111,view_consume=0;
    end endgenerate
    // Single actual NIC, both word owners, optional views and both NIC owners must drain.
    atlas_ne2000_host_full_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),.ENABLE_TRANSPORT_DRAIN(1)) full(
        .clk(clk),.rst(rst),.quiesce(quiesce),.peer_reset_confirmed(peer_reset_confirmed),
        .open_valid(open_valid),.open_session(open_session),.active(active),.active_session(active_session),
        .open_ready(open_ready),.open_accepted(open_accepted),.open_rejected(open_rejected),
        .drained(drained),.transport_drained((&word_drained)&&(&view_drained)&&(!ENABLE_EXTERNAL_DRAIN||external_drained)),
        .msg_valid(tx_offer_valid),.msg_op(tx_payload[82:81]),.msg_session(tx_offer_session),
        .msg_ticket(tx_payload[63:0]),.msg_index(tx_payload[79:64]),.msg_ok(tx_payload[80]),
        .msg_ready(tx_peer_ready),.msg_accepted(tx_peer_accepted),.msg_rejected(tx_peer_rejected),
        .descriptor_valid(descriptor_valid),.descriptor_session(descriptor_session),
        .descriptor_ticket(descriptor_ticket),.descriptor_length(descriptor_length),
        .byte_valid(byte_valid),.byte_ready(actual_byte_ready),.byte_session(byte_session),
        .byte_ticket(byte_ticket),.byte_index(byte_index),.byte_data(byte_data),.fault(fault),
        .host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
        .host_abort_ready(host_abort_ready),.host_abort_accepted(host_abort_accepted),
        .host_pending(host_pending),.host_ticket(host_ticket),
        .rx_msg_valid(rx_offer_valid),.rx_msg_op(rx_payload[107:105]),.rx_msg_session(rx_offer_session),
        .rx_msg_sequence(rx_payload[63:0]),.rx_msg_length(rx_payload[79:64]),
        .rx_msg_index(rx_payload[95:80]),.rx_msg_data(rx_payload[103:96]),.rx_msg_last(rx_payload[104]),
        .rx_msg_ready(rx_peer_ready),.rx_msg_accepted(rx_peer_accepted),.rx_msg_rejected(rx_peer_rejected),
        .rx_result_valid(rx_result_valid),.rx_result_session(rx_result_session),
        .rx_result_sequence(rx_result_sequence),.rx_result_code(rx_result_code),.rx_result_transport(rx_result_transport),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
        .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
        .rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq));
endmodule
