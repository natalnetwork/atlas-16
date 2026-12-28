// MIT — actual NE2000 ordinary envelope, independent host/NIC clocks.
// Trusted administration and guest ports remain exclusively in clk domain.
// stop is normal admission fence (not revoke); transport_reset is loss,
// intentionally revoking NIC session but preserving pending NIC tickets.

module atlas_ne2000_host_cdc_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,rst,quiesce,peer_reset_confirmed,open_valid,
    input logic stop,transport_reset,
    output logic stopped,h_drained,nic_drained,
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

    wire mailbox_reset=rst||transport_reset;
    // Separate supervisor controls: run is a four-phase level handshake.
    // Its acknowledgment remains high until the host gate is closed AND
    // its final reply consumed. A stop during START still waits for the
    // rising acknowledgment before withdrawing run. No stale low proof.
    (* async_reg = "true" *) logic [1:0] h_control_release,d_control_release;
    (* async_reg = "true" *) logic [1:0] run_sync,ack_sync;
    wire h_control_up=h_control_release[1],d_control_up=d_control_release[1];
    always_ff @(posedge h_clk or posedge mailbox_reset)begin
        if(mailbox_reset)h_control_release<=0;
        else h_control_release<={h_control_release[0],1'b1};
    end
    always_ff @(posedge clk or posedge mailbox_reset)begin
        if(mailbox_reset)d_control_release<=0;
        else d_control_release<={d_control_release[0],1'b1};
    end
    localparam [1:0] STOPPED=0,START=1,RUNNING=2,STOP_WAIT=3;
    logic [1:0] state;
    logic ack;
    // A dedicated NIC-clock launch flop avoids combinational state
    // decoder/reset glitches at the host synchronizer input. Reset is
    // asserted by the local release chain; its deassertion is local-clock
    // synchronous and its recovery/removal must remain timed.
    logic run_enable;
    always_ff @(posedge clk or negedge d_control_up)begin
        if(!d_control_up)run_enable<=0;
        else case(state)
            STOPPED:if(active&&!stop)run_enable<=1;
            START:if(ack_sync[1]&&(stop||!active))run_enable<=0;
            RUNNING:if(stop||!active)run_enable<=0;
            default:run_enable<=0;
        endcase
    end
    always_ff @(posedge h_clk)begin
        if(!h_control_up)begin run_sync<=0;ack<=0;end
        else begin
            run_sync<={run_sync[0],run_enable};
            if(run_sync[1])ack<=1;
            else if(h_drained)ack<=0;
        end
    end
    always_ff @(posedge clk)begin
        if(!d_control_up)begin ack_sync<=0;state<=STOPPED;end
        else begin
            ack_sync<={ack_sync[0],ack};
            case(state)
                STOPPED:if(active&&!stop)state<=START;
                START:if(ack_sync[1])state<=stop||!active?STOP_WAIT:RUNNING;
                RUNNING:if(stop||!active)state<=STOP_WAIT;
                STOP_WAIT:if(!ack_sync[1])state<=STOPPED;
                default:state<=STOPPED;
            endcase
        end
    end
    wire d_drained,d_req_valid,d_req_ready,d_rsp_valid,d_rsp_ready;
    wire [182:0] d_req_payload;
    wire [185:0] d_rsp_payload;
    // STOPPED describes a completed round trip, not the destination slot alone.
    assign stopped=!mailbox_reset&&d_control_up&&state==STOPPED&&d_drained;
    assign drained=stopped&&nic_drained;
    atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(183),.RESPONSE_BITS(186)) transport(
        .h_clk(h_clk),.d_clk(clk),.reset(mailbox_reset),
        .h_stop(!h_control_up||!run_sync[1]),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),
        .h_req_payload({h_req_lane,h_req_session,h_req_token,h_req_op,h_req_index,h_req_data}),
        .h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),
        .h_rsp_payload({h_rsp_lane,h_rsp_session,h_rsp_token,h_rsp_op,h_rsp_index,h_rsp_accepted,h_rsp_data,h_rsp_result}),
        .h_drained(h_drained),.d_req_valid(d_req_valid),.d_req_ready(d_req_ready),.d_req_payload(d_req_payload),
        .d_rsp_valid(d_rsp_valid),.d_rsp_ready(d_rsp_ready),.d_rsp_payload(d_rsp_payload),.d_drained(d_drained));

    // A reset-confirmed level from the old session is not fresh proof.
    // The trusted NIC-domain supervisor must first withdraw it after
    // every reset/revoke, then supply new confirmation. This records
    // the protocol transition, not independent proof of physical reset.
    logic proof_armed;
    always_ff @(posedge clk)begin
        if(rst||quiesce||transport_reset)proof_armed<=0;
        else if(!peer_reset_confirmed)proof_armed<=1;
    end

    // Never reset the NIC on ordinary transport loss. A pending TX ticket
    // survives, requires exact trusted abort, and blocks aggregate drain.
    // Gate evidence, not open_valid: a held old offer must not re-arm.
    atlas_ne2000_host_envelope_frontend #(
        .SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),.TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) nic(
        .clk(clk),.rst(rst),.quiesce(quiesce||transport_reset),
        .peer_reset_confirmed(peer_reset_confirmed&&proof_armed&&stop&&drained),
        .open_valid(open_valid),.open_session(open_session),.active(active),
        .open_ready(open_ready),.open_accepted(open_accepted),.open_rejected(open_rejected),
        .drained(nic_drained),.active_session(active_session),
        .h_req_valid(d_req_valid),.h_req_ready(d_req_ready),
        .h_req_lane(d_req_payload[182:180]),.h_req_session(d_req_payload[179:116]),
        .h_req_token(d_req_payload[115:52]),.h_req_op(d_req_payload[51:48]),
        .h_req_index(d_req_payload[47:32]),.h_req_data(d_req_payload[31:0]),
        .h_rsp_valid(d_rsp_valid),.h_rsp_ready(d_rsp_ready),.host_fault(host_fault),
        .h_rsp_lane(d_rsp_payload[185:183]),.h_rsp_session(d_rsp_payload[182:119]),
        .h_rsp_token(d_rsp_payload[118:55]),.h_rsp_op(d_rsp_payload[54:51]),
        .h_rsp_index(d_rsp_payload[50:35]),.h_rsp_accepted(d_rsp_payload[34]),
        .h_rsp_data(d_rsp_payload[33:2]),.h_rsp_result(d_rsp_payload[1:0]),
        .host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
        .host_pending(host_pending),.host_abort_ready(host_abort_ready),
        .host_abort_accepted(host_abort_accepted),.host_ticket(host_ticket),
        .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),.req_wdata(req_wdata),
        .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq));
endmodule
