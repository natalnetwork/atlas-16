// MIT — actual combined NIC with independent protected stage and
// launch/terminal CDC lanes. TX word port remains local.
// No physical address, HPS/ETH0 route or ordinary NIC reset.
module atlas_ne2000_bulk_rx_remote_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192,
    parameter integer ENABLE_TX_DRAIN=0
)(
    input logic clk,h_clk,rst,stop,control_stop,transport_reset,ingress_fence,service_authorized,peer_reset_confirmed,open_valid,
    input logic external_tx_drained, // optional trusted local TX stop/drain proof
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
    wire control_reset=rst||transport_reset;
    (* async_reg = "true" *) logic [1:0] c_h_release,c_d_release;
    (* async_reg = "true" *) logic [1:0] c_run_sync,c_ack_sync,c_idle_sync;
    wire c_h_up=c_h_release[1],c_d_up=c_d_release[1];
    always_ff @(posedge h_clk or posedge control_reset)begin
        if(control_reset)c_h_release<=0;
        else c_h_release<={c_h_release[0],1'b1};
    end
    always_ff @(posedge clk or posedge control_reset)begin
        if(control_reset)c_d_release<=0;
        else c_d_release<={c_d_release[0],1'b1};
    end
    localparam [1:0] STOPPED=0,START=1,RUNNING=2,STOP_WAIT=3;
    logic [1:0] c_state;
    logic c_run_enable,c_ack,c_idle_proof;
    // Operation lane is independent of the mandatory stage stop.
    // Actual session loss nevertheless closes this lane and drains.
    wire c_run_wanted=active&&!control_stop;
    always_ff @(posedge clk or negedge c_d_up)begin
        if(!c_d_up)c_run_enable<=0;
        else case(c_state)
            STOPPED:if(c_run_wanted)c_run_enable<=1;
            START:if(c_ack_sync[1]&&!c_run_wanted)c_run_enable<=0;
            RUNNING:if(!c_run_wanted)c_run_enable<=0;
            default:c_run_enable<=0;
        endcase
    end
    always_ff @(posedge h_clk)begin
        if(!c_h_up)begin c_run_sync<=0;c_ack<=0;c_idle_proof<=0;end
        else begin
            c_run_sync<={c_run_sync[0],c_run_enable};
            c_idle_proof<=!c_run_sync[1]&&!c_ack&&c_drained;
            if(c_run_sync[1])c_ack<=1;
            else if(c_drained)c_ack<=0;
        end
    end
    always_ff @(posedge clk)begin
        if(!c_d_up)begin c_ack_sync<=0;c_idle_sync<=0;c_state<=STOPPED;end
        else begin
            c_ack_sync<={c_ack_sync[0],c_ack};c_idle_sync<={c_idle_sync[0],c_idle_proof};
            case(c_state)
                STOPPED:if(c_run_wanted)c_state<=START;
                START:if(c_ack_sync[1])c_state<=c_run_wanted?RUNNING:STOP_WAIT;
                RUNNING:if(!c_run_wanted)c_state<=STOP_WAIT;
                STOP_WAIT:if(!c_ack_sync[1])c_state<=STOPPED;
                default:c_state<=STOPPED;
            endcase
        end
    end
    assign control_stopped=!control_reset&&c_d_up&&c_state==STOPPED&&c_idle_sync[1]&&cd_drained;
    wire launch_valid,launch_ready,launch_denied;
    wire [63:0] launch_frame,launch_lifetime,launch_lease,launch_session;
    wire [10:0] launch_length;
    wire terminal_ready,terminal_valid,terminal_local_error;
    wire [63:0] terminal_lifetime,terminal_lease,terminal_session,terminal_frame;
    wire [3:0] terminal_code;wire [1:0] terminal_transport;
    atlas_ne2000_bulk_stage_cdc_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),.ENABLE_CONTROL_DRAIN(1)) staged(
        .external_control_drained(control_stopped&&(!ENABLE_TX_DRAIN||external_tx_drained)),.*);
    atlas_ne2000_bulk_launch_cdc control(
        .h_clk(h_clk),.d_clk(clk),.reset(control_reset),.h_stop(!c_h_up||!c_run_sync[1]),
        .h_fence(h_fence),.h_authorized(h_authorized),.h_lifetime(h_lifetime),.h_lease(h_lease),.h_session(h_session),
        .h_req_valid(c_req_valid),.h_req_ready(c_req_ready),.h_req_denied(c_req_denied),
        .h_req_frame(c_req_frame),.h_req_length(c_req_length),.h_req_lifetime(c_req_lifetime),
        .h_req_lease(c_req_lease),.h_req_session(c_req_session),
        .h_rsp_valid(c_rsp_valid),.h_rsp_ready(c_rsp_ready),.h_rsp_lifetime(c_rsp_lifetime),
        .h_rsp_lease(c_rsp_lease),.h_rsp_session(c_rsp_session),.h_rsp_frame(c_rsp_frame),
        .h_rsp_length(c_rsp_length),.h_rsp_status(c_rsp_status),.h_rsp_local_error(c_rsp_local_error),
        .h_rsp_code(c_rsp_code),.h_rsp_transport(c_rsp_transport),
        .h_drained(c_drained),.d_drained(cd_drained),.h_quarantined(c_quarantined),.h_fault(c_fault),.d_fault(cd_fault),
        .d_fence(ingress_fence||transport_reset||!active),.d_authorized(service_authorized),
        .d_lifetime(boot_lifetime),.d_lease(lease_token),.d_session(authorized_session),.*);
endmodule
