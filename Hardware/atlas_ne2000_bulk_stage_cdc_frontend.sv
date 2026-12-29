// MIT — actual local combined NIC with one protected pre-effect
// staging CDC lane. Launch/terminal/TX/administration stay in clk.
// Transport loss fences but never resets accepted actual NIC owners.
module atlas_ne2000_bulk_stage_cdc_frontend #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192,
    parameter integer ENABLE_CONTROL_DRAIN=0
)(
    input logic clk,h_clk,rst,stop,transport_reset,ingress_fence,service_authorized,peer_reset_confirmed,open_valid,
    input logic [63:0] open_session,boot_lifetime,lease_token,authorized_session,
    input logic external_control_drained, // optional trusted local separate lane proof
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
    wire mailbox_reset=rst||transport_reset;
    (* async_reg = "true" *) logic [1:0] h_control_release,d_control_release;
    (* async_reg = "true" *) logic [1:0] run_sync,ack_sync,idle_sync;
    wire h_control_up=h_control_release[1],d_control_up=d_control_release[1];
    always_ff @(posedge h_clk or posedge mailbox_reset)begin
        if(mailbox_reset)h_control_release<=0;
        else h_control_release<={h_control_release[0],1'b1};
    end
    always_ff @(posedge clk or posedge mailbox_reset)begin
        if(mailbox_reset)d_control_release<=0;
        else d_control_release<={d_control_release[0],1'b1};
    end
    // Four-phase run/ack stop proof: a stop during START waits for
    // rising ack; falling ack proves host gate closed AND raw drained.
    localparam [1:0] STOPPED=0,START=1,RUNNING=2,STOP_WAIT=3;
    logic [1:0] control_state;
    logic ack,run_enable,h_idle_proof;
    wire run_wanted=active&&!stop&&!busy;
    always_ff @(posedge clk or negedge d_control_up)begin
        if(!d_control_up)run_enable<=0;
        else case(control_state)
            STOPPED:if(run_wanted)run_enable<=1;
            START:if(ack_sync[1]&&!run_wanted)run_enable<=0;
            RUNNING:if(!run_wanted)run_enable<=0;
            default:run_enable<=0;
        endcase
    end
    // Stop proof carries the exact host grant at the host drain edge.
    // Stable bundled register held until next completed stop. Only the
    // ack toggle is synchronized; routed delay/skew must be constrained.
    logic [192:0] h_stop_bundle,d_stop_bundle;
    wire h_stop_healthy=h_authorized&&!h_fence&&!h_fault&&!h_quarantined&&
                        h_lifetime!=0&&h_lease!=0&&h_session!=0;
    always_ff @(posedge h_clk)begin
        if(!h_control_up)begin run_sync<=0;ack<=0;h_stop_bundle<=0;h_idle_proof<=0;end
        else begin
            run_sync<={run_sync[0],run_enable};
            h_idle_proof<=!run_sync[1]&&!ack&&h_drained;
            if(run_sync[1])ack<=1;
            else if(h_drained&&ack)begin
                h_stop_bundle<={h_stop_healthy,h_lifetime,h_lease,h_session};ack<=0;
            end
        end
    end
    always_ff @(posedge clk)begin
        if(!d_control_up)begin ack_sync<=0;idle_sync<=0;control_state<=STOPPED;end
        else begin
            ack_sync<={ack_sync[0],ack};idle_sync<={idle_sync[0],h_idle_proof};
            case(control_state)
                STOPPED:if(run_wanted)control_state<=START;
                START:if(ack_sync[1])control_state<=run_wanted?RUNNING:STOP_WAIT;
                RUNNING:if(!run_wanted)control_state<=STOP_WAIT;
                STOP_WAIT:if(!ack_sync[1])control_state<=STOPPED;
                default:begin control_state<=STOPPED;end
            endcase
        end
    end
    // Independent enabled capture register, reset/clear only local.
    // Avoid a state-dependent data mux obscuring one-to-one bundle D.
    always_ff @(posedge clk)begin
        if(!d_control_up||(control_state==STOPPED&&run_wanted))d_stop_bundle<=0;
        else if(control_state==STOP_WAIT&&!ack_sync[1])d_stop_bundle<=h_stop_bundle;
    end
    assign stopped=!mailbox_reset&&d_control_up&&control_state==STOPPED&&idle_sync[1]&&d_drained;
    assign drained=stopped&&nic_drained&&(!ENABLE_CONTROL_DRAIN||external_control_drained);
    wire stop_tuple_match=d_stop_bundle=={1'b1,boot_lifetime,lease_token,authorized_session};
    wire launch_allowed=stop&&stopped&&stop_tuple_match;
    wire core_launch_ready,core_launch_denied;
    assign launch_ready=launch_allowed&&core_launch_ready;
    assign launch_denied=launch_valid&&(!launch_allowed||core_launch_denied);

    // Prior high peer proof is not fresh after any actual session loss.
    // Opening is trusted local, requires current stop proof and actual
    // owner drains. No data/control from h clock directly resets NIC.
    logic proof_armed,active_prev;
    always_ff @(posedge clk)begin
        if(rst||transport_reset||ingress_fence||!service_authorized||(active_prev&&!active))proof_armed<=0;
        else if(!peer_reset_confirmed)proof_armed<=1;
        if(rst)active_prev<=0;else active_prev<=active;
    end
    wire stage_req_valid,stage_req_ready,stage_req_denied,stage_rsp_ready,stage_rsp_valid,stage_rsp_error;
    wire [2:0] stage_req_op;wire [63:0] stage_req_frame,stage_req_lifetime,stage_req_lease,stage_req_session;
    wire [10:0] stage_req_length;wire [8:0] stage_req_index;wire [31:0] stage_req_data;wire [3:0] stage_req_be;
    wire [63:0] stage_rsp_lifetime,stage_rsp_lease,stage_rsp_session;wire [31:0] stage_rsp_data;
    atlas_ne2000_bulk_stage_cdc staging(
        .h_clk(h_clk),.d_clk(clk),.reset(mailbox_reset),.h_stop(!h_control_up||!run_sync[1]),
        .d_fence(ingress_fence||transport_reset||!active),.d_authorized(service_authorized),
        .d_lifetime(boot_lifetime),.d_lease(lease_token),.d_session(authorized_session),.*);
    atlas_ne2000_bulk_duplex_word_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
        .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES)) core(
        .ingress_fence(ingress_fence||transport_reset),
        .peer_reset_confirmed(peer_reset_confirmed&&proof_armed&&stopped&&stop&&(!ENABLE_CONTROL_DRAIN||external_control_drained)),
        .drained(nic_drained),.launch_valid(launch_valid&&launch_allowed),
        .launch_ready(core_launch_ready),.launch_denied(core_launch_denied),
        .stage_req_wdata(stage_req_data),.*);
endmodule
