// MIT — actual combined NIC with three independent protected CDC lanes.
// Shared session open requires actual owner and all three stop proofs.
// No physical address, HPS/ETH0 route or ordinary NIC reset.
module atlas_ne2000_bulk_remote_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192
)(
    input logic clk,h_clk,rst,stop,control_stop,tx_stop,transport_reset,ingress_fence,service_authorized,peer_reset_confirmed,open_valid,
    input logic [63:0] open_session,boot_lifetime,lease_token,authorized_session,
    output logic open_ready,open_accepted,open_rejected,active,drained,stopped,nic_drained,
    output logic [63:0] active_session,
    input logic h_fence,h_authorized,
    input logic [63:0] h_lifetime,h_lease,h_session,
    input logic h_req_valid,
    input logic [2:0] h_req_op,
    input logic [63:0] h_req_frame,h_req_lifetime,h_req_lease,h_req_session,
    input logic [10:0] h_req_length,
    input logic [8:0] h_req_index,
    input logic [31:0] h_req_data,
    input logic [3:0] h_req_be,
    output logic h_req_ready,h_req_denied,
    input logic h_rsp_ready,
    input logic [63:0] h_rsp_lifetime,h_rsp_lease,h_rsp_session,
    output logic h_rsp_valid,
    output logic [2:0] h_rsp_op,
    output logic [63:0] h_rsp_frame,
    output logic [8:0] h_rsp_index,
    output logic [1:0] h_rsp_status,
    output logic [31:0] h_rsp_data,
    output logic h_drained,d_drained,h_quarantined,h_fault,
    input logic c_req_valid,
    input logic [63:0] c_req_frame,c_req_lifetime,c_req_lease,c_req_session,
    input logic [10:0] c_req_length,
    output logic c_req_ready,c_req_denied,
    input logic c_rsp_ready,
    input logic [63:0] c_rsp_lifetime,c_rsp_lease,c_rsp_session,
    output logic c_rsp_valid,
    output logic [63:0] c_rsp_frame,
    output logic [10:0] c_rsp_length,
    output logic [1:0] c_rsp_status,c_rsp_transport,
    output logic c_rsp_local_error,
    output logic [3:0] c_rsp_code,
    output logic c_drained,cd_drained,c_quarantined,c_fault,cd_fault,control_stopped,busy,
    input logic t_req_valid,
    input logic [1:0] t_req_op,
    input logic [63:0] t_req_lifetime,t_req_lease,t_req_session,t_req_ticket,
    input logic [8:0] t_req_index,
    input logic t_req_ok,
    output logic t_req_ready,t_req_denied,
    input logic t_rsp_ready,
    input logic [63:0] t_rsp_lifetime,t_rsp_lease,t_rsp_session,
    output logic t_rsp_valid,
    output logic [1:0] t_rsp_status,t_rsp_op,
    output logic [63:0] t_rsp_ticket,t_descriptor_ticket,
    output logic [8:0] t_rsp_index,
    output logic t_rsp_ok,t_descriptor_valid,t_word_fault,t_release_ready,t_complete_ready,
    output logic [10:0] t_descriptor_length,
    output logic [31:0] t_word_data,
    output logic [3:0] t_word_be,
    output logic t_word_last,
    output logic t_drained,td_drained,t_quarantined,t_fault,td_fault,tx_stopped,word_drained,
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
    wire tx_reset=rst||transport_reset;
    (* async_reg = "true" *) logic [1:0] t_h_release,t_d_release;
    (* async_reg = "true" *) logic [1:0] t_run_sync,t_ack_sync,t_idle_sync;
    wire t_h_up=t_h_release[1],t_d_up=t_d_release[1];
    always_ff @(posedge h_clk or posedge tx_reset)begin
        if(tx_reset)t_h_release<=0;
        else t_h_release<={t_h_release[0],1'b1};
    end
    always_ff @(posedge clk or posedge tx_reset)begin
        if(tx_reset)t_d_release<=0;
        else t_d_release<={t_d_release[0],1'b1};
    end
    localparam [1:0] STOPPED=0,START=1,RUNNING=2,STOP_WAIT=3;
    logic [1:0] t_state;
    logic t_run_enable,t_ack,t_idle_proof;
    // TX lane is independent of the mandatory RX stage stop.
    // Actual session loss nevertheless closes this lane and drains.
    wire t_run_wanted=active&&!tx_stop;
    always_ff @(posedge clk or negedge t_d_up)begin
        if(!t_d_up)t_run_enable<=0;
        else case(t_state)
            STOPPED:if(t_run_wanted)t_run_enable<=1;
            START:if(t_ack_sync[1]&&!t_run_wanted)t_run_enable<=0;
            RUNNING:if(!t_run_wanted)t_run_enable<=0;
            default:t_run_enable<=0;
        endcase
    end
    always_ff @(posedge h_clk)begin
        if(!t_h_up)begin t_run_sync<=0;t_ack<=0;t_idle_proof<=0;end
        else begin
            t_run_sync<={t_run_sync[0],t_run_enable};
            t_idle_proof<=!t_run_sync[1]&&!t_ack&&t_drained;
            if(t_run_sync[1])t_ack<=1;
            else if(t_drained)t_ack<=0;
        end
    end
    always_ff @(posedge clk)begin
        if(!t_d_up)begin t_ack_sync<=0;t_idle_sync<=0;t_state<=STOPPED;end
        else begin
            t_ack_sync<={t_ack_sync[0],t_ack};t_idle_sync<={t_idle_sync[0],t_idle_proof};
            case(t_state)
                STOPPED:if(t_run_wanted)t_state<=START;
                START:if(t_ack_sync[1])t_state<=t_run_wanted?RUNNING:STOP_WAIT;
                RUNNING:if(!t_run_wanted)t_state<=STOP_WAIT;
                STOP_WAIT:if(!t_ack_sync[1])t_state<=STOPPED;
                default:t_state<=STOPPED;
            endcase
        end
    end
    assign tx_stopped=!tx_reset&&t_d_up&&t_state==STOPPED&&t_idle_sync[1]&&td_drained;
    wire word_req_valid,word_req_ok,word_ready;
    wire [1:0] word_req_op;
    wire [8:0] word_req_index;
    wire [63:0] word_req_lifetime,word_req_lease,word_req_session,word_req_ticket;
    wire [63:0] word_rsp_lifetime,word_rsp_lease,word_rsp_session;
    wire word_req_ready,word_req_accepted,word_req_rejected,word_req_denied;
    wire word_descriptor_valid,word_valid,word_fault,word_release_ready,word_complete_ready;
    wire [63:0] word_descriptor_ticket,word_ticket;
    wire [10:0] word_descriptor_length;
    wire [8:0] word_index;
    wire [31:0] word_data;
    wire [3:0] word_be;
    wire word_last;
    // The existing dual RX composition retains the single actual NIC.
    // Extra proof is accepted only through its local drain gate, not
    // by masking the independently tracked raw peer confirmation.
    atlas_ne2000_bulk_rx_remote_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),.ENABLE_TX_DRAIN(1)) rx(
        .external_tx_drained(tx_stopped),.*);
    atlas_ne2000_bulk_tx_cdc tx(
        .h_clk(h_clk),.d_clk(clk),.reset(tx_reset),.h_stop(!t_h_up||!t_run_sync[1]),
        .h_fence(h_fence),.h_authorized(h_authorized),.h_lifetime(h_lifetime),.h_lease(h_lease),.h_session(h_session),
        .h_req_valid(t_req_valid),.h_req_ready(t_req_ready),.h_req_denied(t_req_denied),
        .h_req_op(t_req_op),.h_req_ticket(t_req_ticket),.h_req_index(t_req_index),.h_req_ok(t_req_ok),
        .h_req_lifetime(t_req_lifetime),.h_req_lease(t_req_lease),.h_req_session(t_req_session),
        .h_rsp_valid(t_rsp_valid),.h_rsp_ready(t_rsp_ready),.h_rsp_lifetime(t_rsp_lifetime),
        .h_rsp_lease(t_rsp_lease),.h_rsp_session(t_rsp_session),.h_rsp_status(t_rsp_status),
        .h_rsp_op(t_rsp_op),.h_rsp_ticket(t_rsp_ticket),.h_rsp_index(t_rsp_index),.h_rsp_ok(t_rsp_ok),
        .h_descriptor_valid(t_descriptor_valid),.h_descriptor_ticket(t_descriptor_ticket),
        .h_descriptor_length(t_descriptor_length),.h_word_fault(t_word_fault),
        .h_release_ready(t_release_ready),.h_complete_ready(t_complete_ready),
        .h_word_data(t_word_data),.h_word_be(t_word_be),.h_word_last(t_word_last),
        .h_drained(t_drained),.d_drained(td_drained),.h_quarantined(t_quarantined),.h_fault(t_fault),.d_fault(td_fault),
        .d_fence(ingress_fence||transport_reset||!active),.d_authorized(service_authorized),
        .d_lifetime(boot_lifetime),.d_lease(lease_token),.d_session(authorized_session),.*);
endmodule
