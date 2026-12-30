// MIT — optional protected pre-effect RX-stage crossing. The two
// authority inputs must be coherent in their respective clock domains.
// No NIC launch, raw physical register mapping or accepted NIC reset.
module atlas_ne2000_bulk_stage_cdc(
    input logic h_clk,d_clk,reset,h_stop,
    input logic h_fence,h_authorized,d_fence,d_authorized,
    input logic [63:0] h_lifetime,h_lease,h_session,d_lifetime,d_lease,d_session,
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
    // Exclusive destination-side local stage port, not another RAM.
    output logic stage_req_valid,
    output logic [2:0] stage_req_op,
    output logic [63:0] stage_req_frame,stage_req_lifetime,stage_req_lease,stage_req_session,
    output logic [10:0] stage_req_length,
    output logic [8:0] stage_req_index,
    output logic [31:0] stage_req_data,
    output logic [3:0] stage_req_be,
    input logic stage_req_ready,stage_req_denied,
    output logic stage_rsp_ready,
    output logic [63:0] stage_rsp_lifetime,stage_rsp_lease,stage_rsp_session,
    input logic stage_rsp_valid,stage_rsp_error,
    input logic [31:0] stage_rsp_data
);
    (* async_reg = "true" *) logic [1:0] h_release,d_release;
    always_ff @(posedge h_clk or posedge reset)begin
        if(reset)h_release<=0;
        else h_release<={h_release[0],1'b1};
    end
    always_ff @(posedge d_clk or posedge reset)begin
        if(reset)d_release<=0;
        else d_release<={d_release[0],1'b1};
    end
    wire h_live=!reset&&h_release[1],d_live=!reset&&d_release[1];
    wire h_authority=h_live&&!h_fence&&h_authorized&&h_lifetime!=0&&h_lease!=0&&h_session!=0;
    wire d_authority=d_live&&!d_fence&&d_authorized&&d_lifetime!=0&&d_lease!=0&&d_session!=0;
    wire h_request_exact=h_req_lifetime==h_lifetime&&h_req_lease==h_lease&&h_req_session==h_session;
    wire h_request_allowed=h_authority&&h_request_exact&&!h_quarantined&&!h_fault;
    wire hm_req_ready,hm_rsp_valid,hm_drained,dm_drained;
    wire dm_req_valid,dm_req_ready,dm_rsp_valid,dm_rsp_ready;
    wire [314:0] request_payload;
    wire [301:0] response_payload,h_raw_response;
    logic h_pending,h_invalidated;
    logic [267:0] h_echo;
    wire [63:0] h_saved_life,h_saved_lease,h_saved_session,h_saved_frame;
    wire [2:0] h_saved_op;wire [8:0] h_saved_index;
    assign {h_saved_op,h_saved_life,h_saved_lease,h_saved_session,h_saved_frame,h_saved_index}=h_echo;
    wire h_bound_same=h_saved_life==h_lifetime&&h_saved_lease==h_lease&&h_saved_session==h_session;
    wire h_owner_current=h_pending&&h_authority&&h_bound_same;
    wire h_reader_exact=h_rsp_lifetime==h_saved_life&&h_rsp_lease==h_saved_lease&&h_rsp_session==h_saved_session;
    wire [267:0] raw_echo=h_raw_response[301:34];
    wire [1:0] raw_status=h_raw_response[33:32];
    wire [31:0] raw_data=h_raw_response[31:0];
    wire echo_exact=h_pending&&raw_echo==h_echo;
    assign h_req_ready=h_request_allowed&&hm_req_ready&&!h_pending;
    assign h_req_denied=h_req_valid&&!h_request_allowed;
    assign h_rsp_valid=h_live&&hm_rsp_valid&&echo_exact&&h_owner_current&&!h_invalidated&&h_reader_exact&&!h_fault;
    assign h_rsp_op=h_rsp_valid?h_saved_op:3'b0;
    assign h_rsp_frame=h_rsp_valid?h_saved_frame:64'b0;
    assign h_rsp_index=h_rsp_valid?h_saved_index:9'b0;
    assign h_rsp_status=h_rsp_valid?raw_status:2'b0;
    assign h_rsp_data=h_rsp_valid?raw_data:32'b0;
    // Exact wrong reader is backpressured, never interpreted as revoke.
    // A genuinely lost owner or malformed echo is internally drained.
    wire discard_reply=hm_rsp_valid&&(!echo_exact||!h_owner_current||h_invalidated||h_fault);
    wire hm_rsp_ready=discard_reply||(h_rsp_valid&&h_rsp_ready);
    assign h_drained=h_live&&hm_drained&&!h_pending;
    always_ff @(posedge h_clk)begin
        if(!h_release[1])begin h_pending<=0;h_invalidated<=0;h_echo<=0;h_quarantined<=0;h_fault<=0;end
        else begin
            if(h_quarantined&&!h_pending&&h_authority&&!h_bound_same)h_quarantined<=0;
            if(h_req_valid&&h_req_ready)begin
                h_pending<=1;h_invalidated<=0;
                h_echo<={h_req_op,h_req_lifetime,h_req_lease,h_req_session,h_req_frame,h_req_index};
            end
            if(h_pending&&!h_owner_current)begin h_invalidated<=1;h_quarantined<=1;end
            if(hm_rsp_valid&&hm_rsp_ready)begin
                if(!echo_exact)h_fault<=1;
                if(!h_owner_current||h_invalidated||raw_status==3)h_quarantined<=1;
                h_pending<=0;h_invalidated<=0;
            end
        end
    end

    wire [2:0] d_op;wire [63:0] d_req_life,d_req_lease,d_req_session,d_frame;
    wire [10:0] d_length;wire [8:0] d_index;wire [31:0] d_data;wire [3:0] d_be;
    assign {d_op,d_req_life,d_req_lease,d_req_session,d_frame,d_length,d_index,d_data,d_be}=request_payload;
    localparam [1:0] IDLE=0,WAIT_REPLY=1,RETURN_REPLY=2;
    logic [1:0] d_state;
    logic [267:0] d_echo;
    logic [1:0] d_status;
    logic [31:0] d_data_q;
    wire d_exact=d_req_life==d_lifetime&&d_req_lease==d_lease&&d_req_session==d_session;
    wire [2:0] d_saved_op;wire [63:0] d_saved_frame;wire [8:0] d_saved_index;
    assign {d_saved_op,stage_rsp_lifetime,stage_rsp_lease,stage_rsp_session,d_saved_frame,d_saved_index}=d_echo;
    wire d_owner_current=d_authority&&stage_rsp_lifetime==d_lifetime&&stage_rsp_lease==d_lease&&stage_rsp_session==d_session;
    assign stage_req_valid=d_live&&d_state==IDLE&&dm_req_valid&&d_authority&&d_exact;
    assign stage_req_op=d_op;assign stage_req_lifetime=d_req_life;assign stage_req_lease=d_req_lease;
    assign stage_req_session=d_req_session;assign stage_req_frame=d_frame;assign stage_req_length=d_length;
    assign stage_req_index=d_index;assign stage_req_data=d_data;assign stage_req_be=d_be;
    // Invalid local authority or a real local rejection consumes only
    // the transport offer, never a stage request handshake.
    assign dm_req_ready=d_live&&d_state==IDLE&&(!d_authority||!d_exact||stage_req_ready||stage_req_denied);
    wire actual_take=stage_req_valid&&stage_req_ready;
    assign stage_rsp_ready=d_live&&d_state==WAIT_REPLY&&d_owner_current;
    assign dm_rsp_valid=d_live&&d_state==RETURN_REPLY;
    // Status 3 distinguishes an actual accepted pre-effect operation
    // whose observation was lost before handing the result to mailbox.
    wire lost_accepted=d_status!=2&&!d_owner_current;
    assign response_payload={d_echo,(lost_accepted?2'd3:d_status),(lost_accepted?32'b0:d_data_q)};
    assign d_drained=d_live&&dm_drained&&d_state==IDLE;
    always_ff @(posedge d_clk)begin
        if(!d_release[1])begin d_state<=IDLE;d_echo<=0;d_status<=0;d_data_q<=0;end
        else case(d_state)
            IDLE:if(dm_req_valid&&dm_req_ready)begin
                d_echo<={d_op,d_req_life,d_req_lease,d_req_session,d_frame,d_index};
                d_data_q<=0;
                if(actual_take)d_state<=WAIT_REPLY;
                else begin d_status<=2;d_state<=RETURN_REPLY;end
            end
            WAIT_REPLY:if(!d_owner_current)begin d_status<=3;d_data_q<=0;d_state<=RETURN_REPLY;end
                else if(stage_rsp_valid&&stage_rsp_ready)begin
                    d_status<=stage_rsp_error?2'd1:2'd0;
                    d_data_q<=stage_rsp_error?32'b0:stage_rsp_data;d_state<=RETURN_REPLY;
                end
            RETURN_REPLY:begin
                if(lost_accepted)begin d_status<=3;d_data_q<=0;end
                if(dm_rsp_valid&&dm_rsp_ready)d_state<=IDLE;
            end
            default:d_state<=IDLE;
        endcase
    end
    atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(315),.RESPONSE_BITS(302)) mailbox_inst(
        .h_clk(h_clk),.d_clk(d_clk),.reset(reset),.h_stop(h_stop||!h_request_allowed),
        .h_req_valid(h_req_valid&&h_request_allowed&&!h_pending),.h_req_ready(hm_req_ready),
        .h_req_payload({h_req_op,h_req_lifetime,h_req_lease,h_req_session,h_req_frame,h_req_length,h_req_index,h_req_data,h_req_be}),
        .h_rsp_valid(hm_rsp_valid),.h_rsp_ready(hm_rsp_ready),.h_rsp_payload(h_raw_response),.h_drained(hm_drained),
        .d_req_valid(dm_req_valid),.d_req_ready(dm_req_ready),.d_req_payload(request_payload),
        .d_rsp_valid(dm_rsp_valid),.d_rsp_ready(dm_rsp_ready),.d_rsp_payload(response_payload),.d_drained(dm_drained)
    );
endmodule
