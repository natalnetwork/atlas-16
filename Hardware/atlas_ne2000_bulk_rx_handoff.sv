// MIT — optional synchronous block-uploader to actual RX guard.
// RX-only default, optional shared RX/TX composition. No physical or CDC.
module atlas_ne2000_bulk_rx_handoff #(
    parameter integer SOURCE_IDLE_CYCLES=4096,
    parameter integer CLAIM_WAIT_CYCLES=4096,
    parameter integer ENABLE_TX=0,
    parameter integer TX_CLAIM_WAIT_CYCLES=8192,
    parameter integer ENABLE_EXTRA_DRAIN=0
)(
    input logic clk,rst,ingress_fence,service_authorized,peer_reset_confirmed,open_valid,
    input logic extra_transport_drained, // optional trusted full-mode local owner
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
    // Optional ordinary TX guard envelope; independent exact source/reader tags.
    input logic tx_req_valid,
    input logic [1:0] tx_req_op,
    input logic [63:0] tx_req_lifetime,tx_req_lease,tx_req_session,tx_req_ticket,
    input logic [15:0] tx_req_index,
    input logic tx_req_ok,
    output logic tx_req_ready,tx_req_accepted,tx_req_rejected,tx_req_denied,
    input logic [63:0] tx_rsp_lifetime,tx_rsp_lease,tx_rsp_session,
    output logic tx_descriptor_valid,tx_byte_valid,tx_fault,
    output logic [63:0] tx_descriptor_session,tx_descriptor_ticket,tx_byte_session,tx_byte_ticket,
    output logic [15:0] tx_descriptor_length,tx_byte_index,
    output logic [7:0] tx_byte_data,
    input logic tx_byte_ready,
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
    localparam [3:0] IDLE=0,CHECK_SEND=1,CHECK_WAIT=2,BEGIN_SEND=3,
        READ_SEND=4,READ_WAIT=5,BYTE_SEND=6,COMMIT_SEND=7,
        WAIT_RESULT=8,LOCAL_ERROR=9,DROP_SEND=10,DROP_WAIT=11,ABORT_SEND=12;
    logic [3:0] state;
    logic bound,external_pending;
    logic [63:0] bound_lifetime,bound_lease,bound_session,frame_q;
    logic [10:0] length_q,pos;
    logic [31:0] word_q;
    wire authority=!rst&&!ingress_fence&&service_authorized&&boot_lifetime!=0&&lease_token!=0&&authorized_session!=0;
    wire bound_same=boot_lifetime==bound_lifetime&&lease_token==bound_lease&&authorized_session==bound_session;
    wire quiesce=!authority||(bound&&!bound_same);
    wire open_match=authority&&open_session==authorized_session;
    wire nic_open_ready,nic_drained;
    assign open_ready=nic_open_ready&&open_match;
    wire live=active&&bound&&bound_same&&authority;
    assign busy=state!=IDLE;
    assign drained=nic_drained&&!busy&&!external_pending&&(!ENABLE_EXTRA_DRAIN||extra_transport_drained);
    wire launch_exact=launch_lifetime==bound_lifetime&&launch_lease==bound_lease&&launch_session==bound_session;
    wire terminal_exact=terminal_lifetime==bound_lifetime&&terminal_lease==bound_lease&&terminal_session==bound_session;
    // External upload and launch are mutually exclusive. Wait for the
    // prior stage response to be consumed before borrowing its port.
    assign launch_ready=live&&launch_exact&&!busy&&!external_pending&&!stage_req_valid;
    assign launch_denied=launch_valid&&(!live||!launch_exact);
    wire take_launch=launch_valid&&launch_ready;
    wire stage_ready_i,stage_denied_i,stage_valid_i,stage_error_i;
    wire [31:0] stage_data_i;
    wire result_valid;
    wire [63:0] result_session,result_sequence;
    wire [3:0] result_code;
    wire [1:0] result_transport;
    wire actual_terminal=result_valid&&result_session==bound_session&&result_sequence==frame_q;
    assign terminal_valid=live&&terminal_exact&&((state==WAIT_RESULT&&actual_terminal)||state==LOCAL_ERROR);
    assign terminal_local_error=terminal_valid&&state==LOCAL_ERROR;
    assign terminal_frame=terminal_valid?frame_q:64'b0;
    assign terminal_code=terminal_valid&&!terminal_local_error?result_code:4'b0;
    assign terminal_transport=terminal_valid&&!terminal_local_error?result_transport:2'b0;
    wire take_terminal=terminal_valid&&terminal_ready;

    wire inner_request=live&&(state==CHECK_SEND||(state==READ_SEND&&!result_valid)||state==DROP_SEND);
    wire inner_reply=state==CHECK_WAIT||state==READ_WAIT||state==DROP_WAIT;
    assign stage_req_ready=live&&!busy&&stage_ready_i;
    assign stage_req_denied=stage_req_valid&&(!live||busy||stage_denied_i);
    assign stage_rsp_valid=live&&!busy&&stage_valid_i;
    assign stage_rsp_error=stage_rsp_valid&&stage_error_i;
    assign stage_rsp_data=stage_rsp_valid?stage_data_i:32'b0;
    atlas_ne2000_bulk_rx_stage stage(
        .clk(clk),.rst(rst),.ingress_fence(!live),.service_authorized(service_authorized),
        .boot_lifetime(boot_lifetime),.lease_token(lease_token),.authorized_session(authorized_session),
        .req_valid(busy?inner_request:(live&&stage_req_valid)),
        .req_op(busy?(state==CHECK_SEND?3'd5:state==DROP_SEND?3'd4:3'd3):stage_req_op),
        .req_frame_id(busy?frame_q:stage_req_frame),
        .req_lifetime(busy?bound_lifetime:stage_req_lifetime),
        .req_lease(busy?bound_lease:stage_req_lease),
        .req_session(busy?bound_session:stage_req_session),
        .req_length(busy?11'b0:stage_req_length),
        .req_index(busy?(state==READ_SEND?pos[10:2]:9'b0):stage_req_index),
        .req_wdata(busy?32'b0:stage_req_wdata),.req_be(busy?4'hf:stage_req_be),
        .req_ready(stage_ready_i),.req_denied(stage_denied_i),
        .rsp_ready(busy?(live&&inner_reply):(live&&stage_rsp_ready)),
        .rsp_lifetime(busy?bound_lifetime:stage_rsp_lifetime),
        .rsp_lease(busy?bound_lease:stage_rsp_lease),
        .rsp_session(busy?bound_session:stage_rsp_session),
        .rsp_valid(stage_valid_i),.rsp_error(stage_error_i),.rsp_rdata(stage_data_i),
        .stage_state(),.last_frame_id()
    );
    logic msg_valid;
    logic [2:0] msg_op;
    wire msg_ready,msg_accepted,msg_rejected;
    wire [7:0] msg_data=word_q[{pos[1:0],3'b0}+:8];
    wire msg_last=pos==length_q-11'd1;
    always_comb begin
        msg_valid=0;msg_op=0;
        if(live)begin
            if(state==BEGIN_SEND&&!result_valid)begin msg_valid=1;msg_op=0;end
            else if(state==BYTE_SEND&&!result_valid)begin msg_valid=1;msg_op=1;end
            else if(state==COMMIT_SEND&&!result_valid)begin msg_valid=1;msg_op=2;end
            else if(state==ABORT_SEND&&!result_valid)begin msg_valid=1;msg_op=3;end
            else if(state==WAIT_RESULT&&actual_terminal&&take_terminal)begin msg_valid=1;msg_op=4;end
        end
    end
    generate if(ENABLE_TX)begin: full
        wire tx_req_exact=tx_req_lifetime==bound_lifetime&&tx_req_lease==bound_lease&&tx_req_session==bound_session;
        wire tx_rsp_exact=tx_rsp_lifetime==bound_lifetime&&tx_rsp_lease==bound_lease&&tx_rsp_session==bound_session;
        wire tx_request_allowed=live&&tx_req_exact;
        wire tx_response_allowed=live&&tx_rsp_exact;
        wire tx_ready_i,tx_accepted_i,tx_rejected_i,descriptor_valid_i,byte_valid_i,tx_fault_i;
        wire [63:0] descriptor_session_i,descriptor_ticket_i,byte_session_i,byte_ticket_i;
        wire [15:0] descriptor_length_i,byte_index_i;
        wire [7:0] byte_data_i;
        assign tx_req_ready=tx_request_allowed&&tx_ready_i;
        assign tx_req_accepted=tx_request_allowed&&tx_accepted_i;
        assign tx_req_rejected=tx_request_allowed&&tx_rejected_i;
        assign tx_req_denied=tx_req_valid&&!tx_request_allowed;
        assign tx_descriptor_valid=tx_response_allowed&&descriptor_valid_i;
        assign tx_byte_valid=tx_response_allowed&&byte_valid_i;
        assign tx_fault=tx_response_allowed&&tx_fault_i;
        assign tx_descriptor_session=tx_descriptor_valid?descriptor_session_i:64'b0;
        assign tx_descriptor_ticket=tx_descriptor_valid?descriptor_ticket_i:64'b0;
        assign tx_descriptor_length=tx_descriptor_valid?descriptor_length_i:16'b0;
        assign tx_byte_session=tx_byte_valid?byte_session_i:64'b0;
        assign tx_byte_ticket=tx_byte_valid?byte_ticket_i:64'b0;
        assign tx_byte_index=tx_byte_valid?byte_index_i:16'b0;
        assign tx_byte_data=tx_byte_valid?byte_data_i:8'b0;
        atlas_ne2000_host_full_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
            .TX_CLAIM_WAIT_CYCLES(TX_CLAIM_WAIT_CYCLES),.ENABLE_TRANSPORT_DRAIN(1)) nic(
            .clk(clk),.rst(rst),.quiesce(quiesce),.peer_reset_confirmed(peer_reset_confirmed),
            .open_valid(open_valid&&open_match),.open_session(open_session),
            .transport_drained(!busy&&!external_pending&&(!ENABLE_EXTRA_DRAIN||extra_transport_drained)),
            .open_ready(nic_open_ready),.open_accepted(open_accepted),.open_rejected(open_rejected),
            .active(active),.active_session(active_session),.drained(nic_drained),
            .msg_valid(tx_req_valid&&tx_request_allowed),.msg_op(tx_req_op),
            .msg_session(tx_req_session),.msg_ticket(tx_req_ticket),.msg_index(tx_req_index),.msg_ok(tx_req_ok),
            .msg_ready(tx_ready_i),.msg_accepted(tx_accepted_i),.msg_rejected(tx_rejected_i),
            .descriptor_valid(descriptor_valid_i),.descriptor_session(descriptor_session_i),
            .descriptor_ticket(descriptor_ticket_i),.descriptor_length(descriptor_length_i),
            .byte_valid(byte_valid_i),.byte_ready(tx_byte_ready&&tx_response_allowed),
            .byte_session(byte_session_i),.byte_ticket(byte_ticket_i),.byte_index(byte_index_i),.byte_data(byte_data_i),
            .fault(tx_fault_i),.host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket),
            .host_pending(host_pending),.host_ticket(host_ticket),.host_abort_ready(host_abort_ready),
            .host_abort_accepted(host_abort_accepted),
            .rx_msg_valid(msg_valid),.rx_msg_op(msg_op),.rx_msg_session(bound_session),.rx_msg_sequence(frame_q),
            .rx_msg_length({5'b0,length_q}),.rx_msg_index({5'b0,pos}),.rx_msg_data(msg_data),.rx_msg_last(msg_last),
            .rx_msg_ready(msg_ready),.rx_msg_accepted(msg_accepted),.rx_msg_rejected(msg_rejected),
            .rx_result_valid(result_valid),.rx_result_session(result_session),.rx_result_sequence(result_sequence),
            .rx_result_code(result_code),.rx_result_transport(result_transport),
            .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
            .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),
            .rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq)
        );
    end else begin: rx_only
        assign tx_req_ready=0;assign tx_req_accepted=0;assign tx_req_rejected=0;
        assign tx_req_denied=tx_req_valid;assign tx_descriptor_valid=0;assign tx_byte_valid=0;assign tx_fault=0;
        assign tx_descriptor_session=0;assign tx_descriptor_ticket=0;assign tx_descriptor_length=0;
        assign tx_byte_session=0;assign tx_byte_ticket=0;assign tx_byte_index=0;assign tx_byte_data=0;
        assign host_pending=0;assign host_ticket=0;assign host_abort_ready=0;assign host_abort_accepted=0;
        atlas_ne2000_host_rx_frontend #(.SOURCE_IDLE_CYCLES(SOURCE_IDLE_CYCLES),
            .CLAIM_WAIT_CYCLES(CLAIM_WAIT_CYCLES)) nic(
            .clk(clk),.rst(rst),.quiesce(quiesce),.peer_reset_confirmed(peer_reset_confirmed),
            .open_valid(open_valid&&open_match),.open_session(open_session),
            .open_ready(nic_open_ready),.open_accepted(open_accepted),.open_rejected(open_rejected),
            .active(active),.active_session(active_session),.drained(nic_drained),
            .msg_valid(msg_valid),.msg_op(msg_op),.msg_session(bound_session),.msg_sequence(frame_q),
            .msg_length({5'b0,length_q}),.msg_index({5'b0,pos}),.msg_data(msg_data),.msg_last(msg_last),
            .msg_ready(msg_ready),.msg_accepted(msg_accepted),.msg_rejected(msg_rejected),
            .result_valid(result_valid),.result_session(result_session),.result_sequence(result_sequence),
            .result_code(result_code),.result_transport(result_transport),
            .req_valid(req_valid),.req_write(req_write),.req_word(req_word),.req_port(req_port),
            .req_wdata(req_wdata),.req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),
            .rsp_ready(rsp_ready),.rsp_rdata(rsp_rdata),.irq(irq)
        );
    end endgenerate
    always_ff @(posedge clk)begin
        if(rst)begin bound<=0;bound_lifetime<=0;bound_lease<=0;bound_session<=0;end
        else if(quiesce)bound<=0;
        else if(open_accepted)begin
            bound<=1;bound_lifetime<=boot_lifetime;bound_lease<=lease_token;bound_session<=authorized_session;
        end
        if(rst||!live)begin
            state<=IDLE;external_pending<=0;frame_q<=0;length_q<=0;pos<=0;word_q<=0;
        end else begin
            if(stage_req_valid&&stage_req_ready)external_pending<=1;
            if(stage_rsp_valid&&stage_rsp_ready)external_pending<=0;
            case(state)
                IDLE:if(take_launch)begin
                    frame_q<=launch_frame;length_q<=launch_length;pos<=0;word_q<=0;state<=CHECK_SEND;
                end
                CHECK_SEND:if(stage_ready_i)state<=CHECK_WAIT;
                CHECK_WAIT:if(stage_valid_i)begin
                    if(!stage_error_i&&stage_data_i[1:0]==2&&stage_data_i[12:2]==length_q&&
                       length_q>=60&&length_q<=1514)state<=BEGIN_SEND;
                    else state<=LOCAL_ERROR;
                end
                BEGIN_SEND:if(msg_accepted)state<=READ_SEND;else if(msg_rejected)state<=LOCAL_ERROR;
                READ_SEND:if(result_valid)state<=WAIT_RESULT;else if(stage_ready_i)state<=READ_WAIT;
                READ_WAIT:if(stage_valid_i)begin
                    if(result_valid)state<=WAIT_RESULT;
                    else if(stage_error_i)state<=ABORT_SEND;
                    else begin word_q<=stage_data_i;state<=BYTE_SEND;end
                end
                BYTE_SEND:if(result_valid||msg_rejected)state<=WAIT_RESULT;
                    else if(msg_accepted)begin
                        if(msg_last)state<=COMMIT_SEND;
                        else begin pos<=pos+1'b1;if(pos[1:0]==3)state<=READ_SEND;end
                    end
                COMMIT_SEND:if(result_valid||msg_accepted||msg_rejected)state<=WAIT_RESULT;
                ABORT_SEND:if(result_valid||msg_accepted||msg_rejected)state<=WAIT_RESULT;
                WAIT_RESULT:if(take_terminal&&msg_accepted)state<=DROP_SEND;
                DROP_SEND:if(stage_ready_i)state<=DROP_WAIT;
                DROP_WAIT:if(stage_valid_i)state<=IDLE;
                LOCAL_ERROR:if(take_terminal)state<=IDLE;
                default:state<=IDLE;
            endcase
        end
    end
endmodule
