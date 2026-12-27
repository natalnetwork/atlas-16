// MIT — offline guest-port TX snapshot composition; no wire transmission,
// host endpoint or Atlas MMIO. Raw RX lease remains
// available for future composed RX writer, not for untrusted host access.
module atlas_ne2000_tx_frontend #(
    parameter [47:0] MAC = 48'h024154160001,
    parameter ENABLE_HOST_CONTROL=0
)(
    input  logic clk,rst,
    input  logic req_valid,req_write,req_word,
    input  logic [4:0] req_port,
    input  logic [15:0] req_wdata,
    output logic req_ready,
    output logic rsp_valid,
    input  logic rsp_ready,
    output logic rsp_error,
    output logic [15:0] rsp_rdata,
    output logic irq,
    // Optional internal frame engine lease. No external pin, CPU or HPS
    // mapping. Frame owner may use only NIC SRAM bytes; no host address.
    input logic frame_begin_valid,frame_end_valid,
    output logic frame_begin_ready,frame_end_ready,frame_owned,
    input logic frame_req_valid,frame_req_write,
    input logic [15:0] frame_addr,
    input logic [7:0] frame_wdata,
    output logic frame_req_ready,frame_rsp_valid,frame_rsp_error,
    output logic [7:0] frame_rdata,
    input logic frame_rsp_ready,
    input logic frame_commit_valid,
    output logic frame_commit_ready,
    input logic [7:0] frame_commit_next_page,frame_commit_status,
    input logic [15:0] frame_commit_count,
    // Separate trusted fault publication: 1=RXE (malformed), 2=OVW.
    // Requires the same exclusive drained lease as a successful commit.
    input logic frame_fault_valid,
    input logic [1:0] frame_fault_kind,
    output logic frame_fault_ready,
    output logic [7:0] rx_pstart,rx_pstop,rx_bnry,rx_curr,
    output logic [47:0] rx_station_mac,
    output logic rx_allow_broadcast,rx_monitor,rx_started,
    output logic result_valid,
    input logic result_ready,
    output logic [1:0] result,
    output logic [15:0] frame_len,
    input logic read_req,
    input logic [15:0] read_index,
    output logic read_ready,read_valid,read_error,
    output logic [7:0] read_byte,
    output logic [63:0] result_ticket,
    input logic complete_valid,complete_ok,
    input logic [63:0] complete_ticket,
    output logic complete_ready,complete_accepted,
    // Optional trusted session control, not a guest register or host opcode.
    // Close admission before requesting a matching local abort. Keep the
    // guest response and all existing SRAM leases intact until drained.
    input logic host_admit,host_abort_valid,
    input logic [63:0] host_abort_ticket,
    output logic host_pending,host_cancel,host_drained,
    output logic [63:0] host_ticket,
    output logic host_abort_ready,host_abort_accepted
);
    wire tx_reserved,tx_pending,tx_cancel_now,tx_armed;
    wire [63:0] tx_ticket;
    wire [7:0] tx_tpsr,tx_rdata;
    wire [15:0] tx_tbcr,tx_addr;
    wire tx_begin_valid,tx_begin_ready,tx_end_valid,tx_end_ready,tx_owned;
    wire tx_req_valid,tx_req_ready,tx_rsp_valid,tx_rsp_ready,tx_rsp_error;
    wire stage_start_ready,stage_result_valid,stage_read_ready,stage_read_valid,stage_read_error;
    wire [1:0] stage_result;
    wire [15:0] stage_len;
    wire [7:0] stage_byte;
    wire local_abort_ready,local_abort_accepted,normal_complete_ready;
    wire admission_open=!ENABLE_HOST_CONTROL||host_admit;
    assign host_pending=tx_pending&&!rst;
    assign host_ticket=host_pending?tx_ticket:64'b0;
    assign host_cancel=tx_cancel_now&&!rst;
    assign host_drained=!rst&&!tx_pending&&!tx_reserved&&!tx_owned&&
        stage_start_ready&&!stage_read_valid&&!tx_rsp_valid;
    assign host_abort_ready=ENABLE_HOST_CONTROL&&!host_admit&&local_abort_ready;
    assign host_abort_accepted=local_abort_accepted;
    assign complete_ready=admission_open&&normal_complete_ready;
    wire tx_snapshot_valid=stage_result_valid&&tx_pending&&!tx_armed&&!tx_cancel_now&&!rst;
    // Launch exactly once because the stage leaves IDLE on the first
    // reserved edge and the reservation clears before RESULT. Admission
    // requires an idle stage, and CPU response drain is independent of
    // stage/consumer readiness. No pre-claim timeout can strand a lease.
    // Do not release an unreported stage on consumer ready. A matching
    // success report arms on its own edge; a failed copy reports TXE
    // internally and pending clears. On cancellation/completion all
    // external snapshot handshakes are suppressed on that edge.
    wire keep_stage=tx_pending&&!tx_cancel_now&&!complete_accepted&&!rst;
    wire live_result=keep_stage&&tx_armed;
    assign result_ticket=result_valid?tx_ticket:64'b0;
    assign result_valid=live_result&&stage_result_valid;
    assign result=result_valid?stage_result:2'b0;
    assign frame_len=result_valid?stage_len:16'b0;
    assign read_ready=live_result&&stage_read_ready;
    assign read_valid=live_result&&stage_read_valid;
    assign read_error=read_valid&&stage_read_error;
    assign read_byte=read_valid?stage_byte:8'b0;
    atlas_ne2000_probe #(.MAC(MAC),.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1),.ENABLE_TX(1),.ENABLE_LOCAL_TX_ABORT(ENABLE_HOST_CONTROL))
        nic(
        .clk(clk),.rst(rst),.req_valid(req_valid),.req_write(req_write),
        .req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),.req_ready(req_ready),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_error(rsp_error),.rsp_rdata(rsp_rdata),
        .irq(irq),.frame_begin_valid(frame_begin_valid),.frame_end_valid(frame_end_valid),.frame_begin_ready(frame_begin_ready),
        .frame_end_ready(frame_end_ready),.frame_owned(frame_owned),.frame_req_valid(frame_req_valid),.frame_req_write(frame_req_write),
        .frame_addr(frame_addr),.frame_wdata(frame_wdata),.frame_req_ready(frame_req_ready),.frame_rsp_valid(frame_rsp_valid),
        .frame_rsp_error(frame_rsp_error),.frame_rdata(frame_rdata),.frame_rsp_ready(frame_rsp_ready),.frame_commit_valid(frame_commit_valid),
        .frame_commit_ready(frame_commit_ready),.frame_commit_next_page(frame_commit_next_page),.frame_commit_status(frame_commit_status),.frame_commit_count(frame_commit_count),
        .frame_fault_valid(frame_fault_valid),.frame_fault_kind(frame_fault_kind),.frame_fault_ready(frame_fault_ready),.rx_pstart(rx_pstart),
        .rx_pstop(rx_pstop),.rx_bnry(rx_bnry),.rx_curr(rx_curr),.rx_station_mac(rx_station_mac),
        .rx_allow_broadcast(rx_allow_broadcast),.rx_monitor(rx_monitor),.rx_started(rx_started),
        .tx_ticket(tx_ticket),.tx_armed(tx_armed),.tx_snapshot_valid(tx_snapshot_valid),.tx_snapshot_ok(stage_result==2'd1),
        .tx_snapshot_ticket(tx_ticket),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(complete_valid&&admission_open),.tx_complete_ok(complete_ok),.tx_complete_ticket(complete_ticket),
        .tx_complete_ready(normal_complete_ready),.tx_complete_accepted(complete_accepted),
        .tx_local_abort_valid(ENABLE_HOST_CONTROL&&!host_admit&&host_abort_valid),
        .tx_local_abort_ticket(host_abort_ticket),.tx_local_abort_ready(local_abort_ready),.tx_local_abort_accepted(local_abort_accepted),
        .tx_admit_ready(stage_start_ready&&admission_open),.tx_pending(tx_pending),.tx_cancel_now(tx_cancel_now),
        .tx_reserved(tx_reserved),.tx_tpsr(tx_tpsr),.tx_tbcr(tx_tbcr),
        .tx_begin_valid(tx_begin_valid),.tx_begin_ready(tx_begin_ready),
        .tx_end_valid(tx_end_valid),.tx_end_ready(tx_end_ready),.tx_owned(tx_owned),
        .tx_req_valid(tx_req_valid),.tx_addr(tx_addr),.tx_req_ready(tx_req_ready),
        .tx_rsp_valid(tx_rsp_valid),.tx_rsp_ready(tx_rsp_ready),.tx_rsp_error(tx_rsp_error),.tx_rdata(tx_rdata));
    atlas_ne2000_tx_snapshot stage(.clk(clk),.rst(rst),
        .start_valid(tx_reserved),.start_ready(stage_start_ready),.cancel_pending(1'b0),
        .start_tpsr(tx_tpsr),.start_tbcr(tx_tbcr),
        .pstart(rx_pstart),.pstop(rx_pstop),.bnry(rx_bnry),.curr(rx_curr),
        .frame_begin_valid(tx_begin_valid),.frame_begin_ready(tx_begin_ready),
        .frame_end_valid(tx_end_valid),.frame_end_ready(tx_end_ready),.frame_owned(tx_owned),
        .frame_req_valid(tx_req_valid),.frame_req_write(),.frame_addr(tx_addr),.frame_wdata(),
        .frame_req_ready(tx_req_ready),.frame_rsp_valid(tx_rsp_valid),.frame_rsp_ready(tx_rsp_ready),
        .frame_rsp_error(tx_rsp_error),.frame_rdata(tx_rdata),
        .result_valid(stage_result_valid),.result_ready((result_ready&&result_valid)||!keep_stage),
        .result(stage_result),.frame_len(stage_len),
        .read_req(read_req&&live_result),.read_index(read_index),.read_ready(stage_read_ready),
        .read_valid(stage_read_valid),.read_error(stage_read_error),.read_byte(stage_byte));
endmodule
