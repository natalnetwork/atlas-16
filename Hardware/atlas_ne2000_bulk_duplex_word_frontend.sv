// MIT — optional local actual combined RX upload and TX word path.
// Shared immutable guard composition; no CDC/physical HPS mapping.
module atlas_ne2000_bulk_duplex_word_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,rst,ingress_fence,service_authorized,peer_reset_confirmed,open_valid,
    input logic [63:0] open_session,boot_lifetime,lease_token,authorized_session,
    output logic open_ready,open_accepted,open_rejected,active,drained,
    output logic [63:0] active_session,
    input logic stage_req_valid,
    input logic [2:0] stage_req_op,
    input logic [63:0] stage_req_frame,stage_req_lifetime,stage_req_lease,stage_req_session,
    input logic [10:0] stage_req_length,
    input logic [8:0] stage_req_index,
    input logic [31:0] stage_req_wdata,
    input logic [3:0] stage_req_be,
    output logic stage_req_ready,stage_req_denied,
    input logic stage_rsp_ready,
    input logic [63:0] stage_rsp_lifetime,stage_rsp_lease,stage_rsp_session,
    output logic stage_rsp_valid,stage_rsp_error,
    output logic [31:0] stage_rsp_data,
    input logic launch_valid,
    input logic [63:0] launch_frame,launch_lifetime,launch_lease,launch_session,
    input logic [10:0] launch_length,
    output logic launch_ready,launch_denied,
    input logic terminal_ready,
    input logic [63:0] terminal_lifetime,terminal_lease,terminal_session,
    output logic terminal_valid,terminal_local_error,busy,
    output logic [63:0] terminal_frame,
    output logic [3:0] terminal_code,
    output logic [1:0] terminal_transport,
    input logic word_req_valid,
    input logic [1:0] word_req_op, // 0 next word, 1 release, 2 complete
    input logic [63:0] word_req_lifetime,word_req_lease,word_req_session,word_req_ticket,
    input logic [8:0] word_req_index,
    input logic word_req_ok,
    output logic word_req_ready,word_req_accepted,word_req_rejected,word_req_denied,
    input logic [63:0] word_rsp_lifetime,word_rsp_lease,word_rsp_session,
    input logic word_ready,
    output logic word_descriptor_valid,word_valid,word_fault,word_release_ready,word_complete_ready,
    output logic [63:0] word_descriptor_ticket,word_ticket,
    output logic [10:0] word_descriptor_length,
    output logic [8:0] word_index,
    output logic [31:0] word_data,
    output logic [3:0] word_be,
    output logic word_last,word_drained,
    // These are trusted local supervisor lines, not ordinary TX operations.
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
    wire tx_req_valid,tx_req_ok,tx_byte_ready;
    wire [1:0] tx_req_op;wire [15:0] tx_req_index;
    wire [63:0] tx_req_lifetime,tx_req_lease,tx_req_session,tx_req_ticket;
    wire [63:0] tx_rsp_lifetime,tx_rsp_lease,tx_rsp_session;
    wire tx_req_ready,tx_req_accepted,tx_req_rejected,tx_req_denied;
    wire tx_descriptor_valid,tx_byte_valid,tx_fault;
    wire [63:0] tx_descriptor_session,tx_descriptor_ticket,tx_byte_session,tx_byte_ticket;
    wire [15:0] tx_descriptor_length,tx_byte_index;wire [7:0] tx_byte_data;
    atlas_ne2000_bulk_rx_handoff #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .ENABLE_TX(1),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),.ENABLE_EXTRA_DRAIN(1)) nic(
        .extra_transport_drained(word_drained),.*);
    atlas_ne2000_bulk_tx_word tx_words(.tx_byte_index(tx_byte_index),.*);
endmodule
