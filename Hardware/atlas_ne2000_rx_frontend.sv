// MIT — offline NIC RX front end with opt-in local TX composition.
// One RX transaction in flight; trusted local single-clock
// byte producer, no physical PHY, HPS endpoint, or Atlas CPU MMIO.
// Ready/valid descriptor may be rejected before any bytes; producer
// must discard the rest of a rejected/aborted frame before next start.
module atlas_ne2000_rx_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer CLAIM_WAIT_CYCLES=4096,
    parameter integer ENABLE_TX=0,
    // A maximum 1514-byte TX copy takes more than 4096 clocks.
    // Allow it to drain before giving up an already staged RX frame.
    parameter integer TX_CLAIM_WAIT_CYCLES=8192,
    parameter integer ENABLE_HOST_CONTROL=0
)(
    input logic clk,rst,
    input logic start_valid,
    output logic start_ready,
    input logic [15:0] start_len,
    input logic byte_valid,byte_last,
    input logic [7:0] byte_data,
    output logic byte_ready,
    input logic abort_frame,
    output logic done_valid,
    input logic done_ready,
    // 0 malformed/explicit source abort, 1 filtered, 2 invalid geometry,
    // 3 overflow, 4 stale filter, 5 canceled/claim timeout, 6 I/O error,
    // 7 committed, 8 stopped at descriptor, 9 busy at descriptor,
    // 10 source idle timeout. Actual malformed/overflow publish RXE/OVW
    // only inside the exclusive drained lease; intentional abort/timeout do not.
    output logic [3:0] done_result,
    input logic req_valid,req_write,req_word,
    input logic [4:0] req_port,
    input logic [15:0] req_wdata,
    output logic req_ready,rsp_valid,rsp_error,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic irq,
    // Optional local immutable TX snapshot and matching completion.
    output logic tx_result_valid,
    input logic tx_result_ready,
    output logic [1:0] tx_result,
    output logic [15:0] tx_frame_len,
    input logic tx_read_req,
    input logic [15:0] tx_read_index,
    output logic tx_read_ready,tx_read_valid,tx_read_error,
    output logic [7:0] tx_read_byte,
    output logic [63:0] tx_result_ticket,
    input logic tx_complete_valid,tx_complete_ok,
    input logic [63:0] tx_complete_ticket,
    output logic tx_complete_ready,tx_complete_accepted,
    // Optional real TX lifecycle. Ignored in legacy/RX-only mode.
    input logic host_admit,host_abort_valid,
    input logic [63:0] host_abort_ticket,
    output logic host_pending,host_cancel,host_drained,host_abort_ready,host_abort_accepted,
    output logic [63:0] host_ticket
);
    localparam IDLE=2'd0,ACTIVE=2'd1,REJECT=2'd2;
    logic [1:0] state;
    logic [3:0] reject_result;
    localparam integer SOURCE_LIMIT=SOURCE_IDLE_CYCLES<1?1:SOURCE_IDLE_CYCLES;
    localparam integer CLAIM_BUDGET=ENABLE_TX?TX_CLAIM_WAIT_CYCLES:CLAIM_WAIT_CYCLES;
    localparam integer CLAIM_LIMIT=CLAIM_BUDGET<1?1:CLAIM_BUDGET;
    localparam integer SW=$clog2(SOURCE_LIMIT+1),CW=$clog2(CLAIM_LIMIT+1);
    logic [SW-1:0] source_count;
    logic [CW-1:0] claim_count;
    logic receiving,stop_seen,source_timed_out,source_aborted,ever_owned;
    logic [47:0] saved_mac;
    logic saved_ab,saved_mon;

    wire [7:0] pstart,pstop,bnry,curr;
    wire [47:0] station_mac;
    wire allow_broadcast,monitor,rx_started;
    wire frame_begin_valid,frame_end_valid,frame_begin_ready,frame_end_ready,frame_owned;
    wire frame_req_valid,frame_req_write,frame_req_ready,frame_rsp_valid,frame_rsp_error,frame_rsp_ready;
    wire [15:0] frame_addr;
    wire [7:0] frame_wdata,frame_rdata;
    wire commit_valid,commit_ready;
    wire fault_valid,fault_ready;
    wire [1:0] fault_kind;
    wire [7:0] commit_next_page,commit_status;
    wire [15:0] commit_count;
    wire stage_start_ready,stage_byte_ready,stage_valid,stage_ready;
    wire stage_read_req,stage_read_ready,stage_read_valid,stage_read_error;
    wire [1:0] stage_result;
    wire [15:0] stage_len,stage_read_index;
    wire [7:0] stage_status,stage_read_byte;
    wire [31:0] stage_fcs;
    wire writer_done_valid,writer_done_ready;
    wire [2:0] writer_done_result;

    wire ring_ok=pstart>8'h40&&pstart<pstop&&pstop<=8'h80&&
        bnry>=pstart&&bnry<pstop&&curr>=pstart&&curr<pstop;
    // CPU request/active DMA/undrained response takes precedence before
    // accepting a source descriptor. The lease-ready condition is the
    // actual probe admission gate, not a duplicate guess at its state.
    wire admission_ok=rx_started&&frame_begin_ready&&ring_ok;
    assign start_ready=!rst&&state==IDLE&&stage_start_ready;
    wire start_fire=start_valid&&start_ready;
    wire filter_unchanged=saved_mac==station_mac&&saved_ab==allow_broadcast&&saved_mon==monitor;
    // A real byte at the last allowed idle edge wins over timeout.
    // Avoid feedback through stage_byte_ready (which itself observes abort).
    wire receiving_active=state==ACTIVE&&receiving&&!stage_valid;
    wire source_expire=receiving_active&&!byte_valid&&source_count>=SW'(SOURCE_LIMIT-1);
    wire stage_abort=receiving_active&&(abort_frame||stop_seen||!rx_started||source_expire);
    assign byte_ready=!rst&&receiving_active&&stage_byte_ready;
    wire claim_expired=claim_count>=CW'(CLAIM_LIMIT);
    wire cancel_pending=stop_seen||!rx_started||claim_expired;
    // The stage uses result 0 for both malformed input and intentional
    // abort. Keep the explicit source reason until writer consumption.
    // STOP takes precedence in done_result; no error event for cancellation.
    wire suppress_fault=source_aborted||source_timed_out||stop_seen||!rx_started;

    atlas_ne2000_rx_stage stage(.clk(clk),.rst(rst),.abort_frame(stage_abort),
        .start_valid(start_fire&&admission_ok),.start_ready(stage_start_ready),.start_len(start_len),
        .station_mac(station_mac),.allow_broadcast(allow_broadcast),.monitor(monitor),
        .byte_valid(byte_valid&&receiving_active),.byte_last(byte_last),.byte_data(byte_data),.byte_ready(stage_byte_ready),
        .result_valid(stage_valid),.result_ready(stage_ready),.result(stage_result),.frame_len(stage_len),
        .receive_status(stage_status),.fcs(stage_fcs),.read_req(stage_read_req),.read_index(stage_read_index),
        .read_ready(stage_read_ready),.read_valid(stage_read_valid),.read_error(stage_read_error),.read_byte(stage_read_byte));

    atlas_ne2000_rx_writer #(.ENABLE_FAULT(1)) writer(.clk(clk),.rst(rst),
        .suppress_fault(suppress_fault),.fault_valid(fault_valid),.fault_kind(fault_kind),.fault_ready(fault_ready),
        .stage_valid(stage_valid),.stage_ready(stage_ready),.stage_result(stage_result),
        .stage_len(stage_len),.stage_status(stage_status),.stage_fcs(stage_fcs),
        .stage_read_req(stage_read_req),.stage_read_index(stage_read_index),
        .stage_read_ready(stage_read_ready),.stage_read_valid(stage_read_valid),
        .stage_read_error(stage_read_error),.stage_read_byte(stage_read_byte),
        .pstart(pstart),.pstop(pstop),.bnry(bnry),.curr(curr),
        .filter_unchanged(filter_unchanged),.cancel_pending(cancel_pending),
        .frame_begin_valid(frame_begin_valid),.frame_end_valid(frame_end_valid),
        .frame_begin_ready(frame_begin_ready),.frame_end_ready(frame_end_ready),.frame_owned(frame_owned),
        .frame_req_valid(frame_req_valid),.frame_req_write(frame_req_write),
        .frame_addr(frame_addr),.frame_wdata(frame_wdata),.frame_req_ready(frame_req_ready),
        .frame_rsp_valid(frame_rsp_valid),.frame_rsp_error(frame_rsp_error),.frame_rsp_ready(frame_rsp_ready),
        .commit_valid(commit_valid),.commit_ready(commit_ready),.commit_next_page(commit_next_page),
        .commit_status(commit_status),.commit_count(commit_count),
        .done_valid(writer_done_valid),.done_ready(writer_done_ready),.done_result(writer_done_result));

    generate if(ENABLE_TX)begin:with_tx
        atlas_ne2000_tx_frontend #(.ENABLE_HOST_CONTROL(ENABLE_HOST_CONTROL)) nic(
            .result_valid(tx_result_valid),.result_ready(tx_result_ready),.result(tx_result),.frame_len(tx_frame_len),
            .read_req(tx_read_req),.read_index(tx_read_index),.read_ready(tx_read_ready),
            .read_valid(tx_read_valid),.read_error(tx_read_error),.read_byte(tx_read_byte),
            .result_ticket(tx_result_ticket),.complete_valid(tx_complete_valid),.complete_ok(tx_complete_ok),
            .complete_ticket(tx_complete_ticket),.complete_ready(tx_complete_ready),.complete_accepted(tx_complete_accepted),
            .host_admit(host_admit),.host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
            .host_pending(host_pending),.host_ticket(host_ticket),.host_cancel(host_cancel),.host_drained(host_drained),
            .host_abort_ready(host_abort_ready),.host_abort_accepted(host_abort_accepted),
            .clk(clk),.rst(rst),
            .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
            .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
            .rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
            .frame_begin_valid(frame_begin_valid),.frame_begin_ready(frame_begin_ready),
            .frame_end_valid(frame_end_valid),.frame_end_ready(frame_end_ready),.frame_owned(frame_owned),
            .frame_req_valid(frame_req_valid),.frame_req_ready(frame_req_ready),
            .frame_req_write(frame_req_write),.frame_addr(frame_addr),.frame_wdata(frame_wdata),
            .frame_rsp_valid(frame_rsp_valid),.frame_rsp_error(frame_rsp_error),.frame_rdata(frame_rdata),.frame_rsp_ready(frame_rsp_ready),
            .frame_fault_valid(fault_valid),.frame_fault_kind(fault_kind),.frame_fault_ready(fault_ready),.frame_commit_valid(commit_valid),.frame_commit_ready(commit_ready),
            .frame_commit_next_page(commit_next_page),.frame_commit_status(commit_status),.frame_commit_count(commit_count),
            .rx_pstart(pstart),.rx_pstop(pstop),.rx_bnry(bnry),.rx_curr(curr),
            .rx_station_mac(station_mac),.rx_allow_broadcast(allow_broadcast),.rx_monitor(monitor),.rx_started(rx_started));
    end else begin:rx_only
        atlas_ne2000_probe #(.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1)) nic(
            .tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b0),.tx_snapshot_ok(1'b0),
            .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
            .tx_complete_valid(1'b0),.tx_complete_ok(1'b0),.tx_complete_ticket(64'b0),
            .tx_complete_ready(),.tx_complete_accepted(),
            .tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),
            .tx_admit_ready(1'b0),.tx_pending(),.tx_cancel_now(),.tx_reserved(),.tx_tpsr(),.tx_tbcr(),.tx_begin_valid(1'b0),.tx_end_valid(1'b0),
            .tx_begin_ready(),.tx_end_ready(),.tx_owned(),.tx_req_valid(1'b0),
            .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b0),.clk(clk),.rst(rst),
            .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
            .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),
            .rsp_error(rsp_error),.rsp_rdata(rsp_rdata),.irq(irq),
            .frame_begin_valid(frame_begin_valid),.frame_begin_ready(frame_begin_ready),
            .frame_end_valid(frame_end_valid),.frame_end_ready(frame_end_ready),.frame_owned(frame_owned),
            .frame_req_valid(frame_req_valid),.frame_req_ready(frame_req_ready),
            .frame_req_write(frame_req_write),.frame_addr(frame_addr),.frame_wdata(frame_wdata),
            .frame_rsp_valid(frame_rsp_valid),.frame_rsp_error(frame_rsp_error),.frame_rdata(frame_rdata),.frame_rsp_ready(frame_rsp_ready),
            .frame_fault_valid(fault_valid),.frame_fault_kind(fault_kind),.frame_fault_ready(fault_ready),.frame_commit_valid(commit_valid),.frame_commit_ready(commit_ready),
            .frame_commit_next_page(commit_next_page),.frame_commit_status(commit_status),.frame_commit_count(commit_count),
            .rx_pstart(pstart),.rx_pstop(pstop),.rx_bnry(bnry),.rx_curr(curr),
            .rx_station_mac(station_mac),.rx_allow_broadcast(allow_broadcast),.rx_monitor(monitor),.rx_started(rx_started));
        assign tx_result_valid=0,tx_result=0,tx_frame_len=0,tx_read_ready=0,
            tx_read_valid=0,tx_read_error=0,tx_read_byte=0,tx_result_ticket=0,
            tx_complete_ready=0,tx_complete_accepted=0;
        assign host_pending=0,host_cancel=0,host_ticket=0,host_drained=!rst,
            host_abort_ready=0,host_abort_accepted=0;
    end endgenerate

    assign done_valid=!rst&&(state==REJECT||(state==ACTIVE&&writer_done_valid));
    assign writer_done_ready=!rst&&state==ACTIVE&&done_ready;
    assign done_result=!done_valid?4'b0:state==REJECT?reject_result:
        stop_seen?4'd5:source_timed_out?4'd10:{1'b0,writer_done_result};
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;reject_result<=0;source_count<=0;claim_count<=0;
            receiving<=0;stop_seen<=0;source_timed_out<=0;source_aborted<=0;ever_owned<=0;
            saved_mac<=0;saved_ab<=0;saved_mon<=0;
        end else case(state)
            IDLE:if(start_fire)begin
                source_count<=0;claim_count<=0;stop_seen<=0;source_timed_out<=0;source_aborted<=0;ever_owned<=0;
                if(!admission_ok)begin
                    receiving<=0;state<=REJECT;
                    reject_result<=!rx_started?4'd8:!frame_begin_ready?4'd9:4'd2;
                end else begin
                    state<=ACTIVE;receiving<=1;
                    saved_mac<=station_mac;saved_ab<=allow_broadcast;saved_mon<=monitor;
                end
            end
            ACTIVE:begin
                if(frame_begin_valid&&frame_begin_ready)ever_owned<=1;
                // STOP or reset-port stop observed before claim cancels;
                // a later START cannot resurrect the staged descriptor.
                if(!ever_owned&&!writer_done_valid&&!rx_started)stop_seen<=1;
                if(receiving_active)begin
                    if(abort_frame)source_aborted<=1;
                    if(source_expire&&!abort_frame&&rx_started&&!stop_seen)source_timed_out<=1;
                    if(byte_ready&&byte_valid)source_count<=0;
                    else if(source_count<SW'(SOURCE_LIMIT))source_count<=source_count+1'b1;
                end
                if(stage_valid)receiving<=0;
                if(stage_valid&&!(stage_result==0&&suppress_fault)&&!ever_owned&&!frame_begin_ready&&claim_count<CW'(CLAIM_LIMIT))
                    claim_count<=claim_count+1'b1;
                if(writer_done_valid&&writer_done_ready)begin state<=IDLE;receiving<=0;end
            end
            REJECT:if(done_ready)state<=IDLE;
            default:state<=IDLE;
        endcase
    end
endmodule
