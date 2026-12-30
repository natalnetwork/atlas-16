// MIT — optional protected actual RX launch/terminal CDC lane.
// Distinct from pre-effect stage commands. Local actual NIC owns
// accepted operations, even when the transport observation is lost.
module atlas_ne2000_bulk_launch_cdc(
    input logic h_clk,d_clk,reset,h_stop,
    input logic h_fence,h_authorized,d_fence,d_authorized,
    input logic [63:0] h_lifetime,h_lease,h_session,d_lifetime,d_lease,d_session,
    input logic h_req_valid,
    input logic [63:0] h_req_frame,h_req_lifetime,h_req_lease,h_req_session,
    input logic [10:0] h_req_length,
    output logic h_req_ready,h_req_denied,
    input logic h_rsp_ready,
    input logic [63:0] h_rsp_lifetime,h_rsp_lease,h_rsp_session,
    output logic h_rsp_valid,
    output logic [63:0] h_rsp_frame,
    output logic [10:0] h_rsp_length,
    output logic [1:0] h_rsp_status,
    output logic h_rsp_local_error,
    output logic [3:0] h_rsp_code,
    output logic [1:0] h_rsp_transport,
    output logic h_drained,d_drained,h_quarantined,h_fault,d_fault,
    // Existing actual scheduler, already gated by stage stop proof.
    output logic launch_valid,
    output logic [63:0] launch_frame,launch_lifetime,launch_lease,launch_session,
    output logic [10:0] launch_length,
    input logic launch_ready,launch_denied,
    output logic terminal_ready,
    output logic [63:0] terminal_lifetime,terminal_lease,terminal_session,
    input logic terminal_valid,terminal_local_error,
    input logic [63:0] terminal_frame,
    input logic [3:0] terminal_code,
    input logic [1:0] terminal_transport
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
    wire hm_req_ready,hm_rsp_valid,hm_drained,dm_drained,dm_req_valid,dm_req_ready,dm_rsp_valid,dm_rsp_ready;
    wire [266:0] request_payload;
    wire [275:0] response_payload,h_raw_response;
    logic h_pending,h_invalidated;
    logic [266:0] h_echo;
    wire [63:0] h_saved_life,h_saved_lease,h_saved_session,h_saved_frame;
    wire [10:0] h_saved_length;
    assign {h_saved_life,h_saved_lease,h_saved_session,h_saved_frame,h_saved_length}=h_echo;
    wire h_bound_same=h_saved_life==h_lifetime&&h_saved_lease==h_lease&&h_saved_session==h_session;
    wire h_owner_current=h_pending&&h_authority&&h_bound_same;
    wire h_reader_exact=h_rsp_lifetime==h_saved_life&&h_rsp_lease==h_saved_lease&&h_rsp_session==h_saved_session;
    wire [266:0] raw_echo=h_raw_response[275:9];
    wire [1:0] raw_status=h_raw_response[8:7];
    wire raw_local_error=h_raw_response[6];
    wire [3:0] raw_code=h_raw_response[5:2];
    wire [1:0] raw_transport=h_raw_response[1:0];
    wire echo_exact=h_pending&&raw_echo==h_echo;
    assign h_req_ready=h_request_allowed&&hm_req_ready&&!h_pending;
    assign h_req_denied=h_req_valid&&!h_request_allowed;
    assign h_rsp_valid=h_live&&hm_rsp_valid&&echo_exact&&h_owner_current&&!h_invalidated&&h_reader_exact&&!h_fault;
    assign h_rsp_frame=h_rsp_valid?h_saved_frame:64'b0;
    assign h_rsp_length=h_rsp_valid?h_saved_length:11'b0;
    assign h_rsp_status=h_rsp_valid?raw_status:2'b0;
    assign h_rsp_local_error=h_rsp_valid&&raw_status==0&&raw_local_error;
    assign h_rsp_code=h_rsp_valid&&raw_status==0?raw_code:4'b0;
    assign h_rsp_transport=h_rsp_valid&&raw_status==0?raw_transport:2'b0;
    wire discard_reply=hm_rsp_valid&&(!echo_exact||!h_owner_current||h_invalidated||h_fault);
    wire hm_rsp_ready=discard_reply||(h_rsp_valid&&h_rsp_ready);
    assign h_drained=h_live&&hm_drained&&!h_pending;
    always_ff @(posedge h_clk)begin
        if(!h_release[1])begin h_pending<=0;h_invalidated<=0;h_echo<=0;h_quarantined<=0;h_fault<=0;end
        else begin
            if(h_quarantined&&!h_pending&&h_authority&&!h_bound_same)h_quarantined<=0;
            if(h_req_valid&&h_req_ready)begin
                h_pending<=1;h_invalidated<=0;
                h_echo<={h_req_lifetime,h_req_lease,h_req_session,h_req_frame,h_req_length};
            end
            if(h_pending&&!h_owner_current)begin h_invalidated<=1;h_quarantined<=1;end
            if(hm_rsp_valid&&hm_rsp_ready)begin
                if(!echo_exact)h_fault<=1;
                if(!h_owner_current||h_invalidated||raw_status==3)h_quarantined<=1;
                h_pending<=0;h_invalidated<=0;
            end
        end
    end

    wire [63:0] d_req_life,d_req_lease,d_req_session,d_frame;
    wire [10:0] d_length;
    assign {d_req_life,d_req_lease,d_req_session,d_frame,d_length}=request_payload;
    localparam [1:0] IDLE=0,WAIT_TERMINAL=1,RETURN_REPLY=2;
    logic [1:0] d_state;
    logic [266:0] d_echo;
    logic [1:0] d_status,d_transport;
    logic [3:0] d_code;
    logic d_local_error;
    wire d_exact=d_req_life==d_lifetime&&d_req_lease==d_lease&&d_req_session==d_session;
    wire [63:0] d_saved_frame;wire [10:0] d_saved_length;
    assign {terminal_lifetime,terminal_lease,terminal_session,d_saved_frame,d_saved_length}=d_echo;
    wire d_owner_current=d_authority&&terminal_lifetime==d_lifetime&&terminal_lease==d_lease&&terminal_session==d_session;
    assign launch_valid=d_live&&d_state==IDLE&&dm_req_valid&&d_authority&&d_exact&&!d_fault;
    assign launch_frame=d_frame;assign launch_lifetime=d_req_life;assign launch_lease=d_req_lease;
    assign launch_session=d_req_session;assign launch_length=d_length;
    assign dm_req_ready=d_live&&d_state==IDLE&&(!d_authority||!d_exact||d_fault||launch_ready||launch_denied);
    wire actual_take=launch_valid&&launch_ready;
    wire terminal_exact=terminal_frame==d_saved_frame;
    assign terminal_ready=d_live&&d_state==WAIT_TERMINAL&&d_owner_current&&terminal_valid&&terminal_exact&&!d_fault;
    assign dm_rsp_valid=d_live&&d_state==RETURN_REPLY;
    // A genuinely observed actual terminal is historical, not current
    // grant. Preserve it exactly; no fabricated result on loss.
    assign response_payload={d_echo,d_status,d_local_error,d_code,d_transport};
    assign d_drained=d_live&&dm_drained&&d_state==IDLE;
    always_ff @(posedge d_clk)begin
        if(!d_release[1])begin d_state<=IDLE;d_echo<=0;d_status<=0;d_local_error<=0;d_code<=0;d_transport<=0;d_fault<=0;end
        else case(d_state)
            IDLE:if(dm_req_valid&&dm_req_ready)begin
                d_echo<={d_req_life,d_req_lease,d_req_session,d_frame,d_length};
                d_local_error<=0;d_code<=0;d_transport<=0;
                if(actual_take)d_state<=WAIT_TERMINAL;
                else begin d_status<=2;d_state<=RETURN_REPLY;end
            end
            WAIT_TERMINAL:if(!d_owner_current)begin d_status<=3;d_state<=RETURN_REPLY;end
                else if(terminal_valid)begin
                    if(terminal_ready)begin
                        d_status<=0;d_local_error<=terminal_local_error;
                        d_code<=terminal_code;d_transport<=terminal_transport;d_state<=RETURN_REPLY;
                    end else begin
                        // Malformed actual terminal is not ACKed. Real
                        // ownership remains for separate local revoke.
                        d_fault<=1;d_status<=3;d_state<=RETURN_REPLY;
                    end
                end
            RETURN_REPLY:if(dm_rsp_valid&&dm_rsp_ready)d_state<=IDLE;
            default:d_state<=IDLE;
        endcase
    end
    atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(267),.RESPONSE_BITS(276)) mailbox_inst(
        .h_clk(h_clk),.d_clk(d_clk),.reset(reset),.h_stop(h_stop||!h_request_allowed),
        .h_req_valid(h_req_valid&&h_request_allowed&&!h_pending),.h_req_ready(hm_req_ready),
        .h_req_payload({h_req_lifetime,h_req_lease,h_req_session,h_req_frame,h_req_length}),
        .h_rsp_valid(hm_rsp_valid),.h_rsp_ready(hm_rsp_ready),.h_rsp_payload(h_raw_response),.h_drained(hm_drained),
        .d_req_valid(dm_req_valid),.d_req_ready(dm_req_ready),.d_req_payload(request_payload),
        .d_rsp_valid(dm_rsp_valid),.d_rsp_ready(dm_rsp_ready),.d_rsp_payload(response_payload),.d_drained(dm_drained)
    );
endmodule
