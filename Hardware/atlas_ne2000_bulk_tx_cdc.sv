// MIT — isolated optional protected TX word/descriptor CDC. A
// transport observation is never actual NIC ownership or wire success.
// Query is side-effect-free; READ takes exactly one actual word; RELEASE
// and COMPLETE require the real guard verdict on the accepting edge.
module atlas_ne2000_bulk_tx_cdc(
    input logic h_clk,d_clk,reset,h_stop,
    input logic h_fence,h_authorized,d_fence,d_authorized,
    input logic [63:0] h_lifetime,h_lease,h_session,d_lifetime,d_lease,d_session,
    input logic h_req_valid,
    input logic [1:0] h_req_op, // 0 read, 1 release, 2 complete, 3 query
    input logic [63:0] h_req_ticket,h_req_lifetime,h_req_lease,h_req_session,
    input logic [8:0] h_req_index,
    input logic h_req_ok,
    output logic h_req_ready,h_req_denied,
    input logic h_rsp_ready,
    input logic [63:0] h_rsp_lifetime,h_rsp_lease,h_rsp_session,
    output logic h_rsp_valid,
    output logic [1:0] h_rsp_status,h_rsp_op,
    output logic [63:0] h_rsp_ticket,h_descriptor_ticket,
    output logic [8:0] h_rsp_index,
    output logic h_rsp_ok,h_descriptor_valid,h_word_fault,h_release_ready,h_complete_ready,
    output logic [10:0] h_descriptor_length,
    output logic [31:0] h_word_data,
    output logic [3:0] h_word_be,
    output logic h_word_last,
    output logic h_drained,d_drained,h_quarantined,h_fault,d_fault,
    // Existing actual TX packer and independently trusted owner.
    input logic host_pending,
    input logic [63:0] host_ticket,
    output logic word_req_valid,
    output logic [1:0] word_req_op,
    output logic [63:0] word_req_lifetime,word_req_lease,word_req_session,word_req_ticket,
    output logic [8:0] word_req_index,
    output logic word_req_ok,
    input logic word_req_ready,word_req_accepted,word_req_rejected,word_req_denied,
    output logic [63:0] word_rsp_lifetime,word_rsp_lease,word_rsp_session,
    output logic word_ready,
    input logic word_descriptor_valid,word_valid,word_fault,word_release_ready,word_complete_ready,
    input logic [63:0] word_descriptor_ticket,word_ticket,
    input logic [10:0] word_descriptor_length,
    input logic [8:0] word_index,
    input logic [31:0] word_data,
    input logic [3:0] word_be,
    input logic word_last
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
    wire [267:0] request_payload;
    wire [385:0] response_payload,h_raw_response;
    logic h_pending,h_invalidated;
    logic [267:0] h_echo;
    wire [63:0] h_saved_life,h_saved_lease,h_saved_session,h_saved_ticket;
    wire [1:0] h_saved_op; wire [8:0] h_saved_index; wire h_saved_ok;
    assign {h_saved_life,h_saved_lease,h_saved_session,h_saved_ticket,h_saved_op,h_saved_index,h_saved_ok}=h_echo;
    wire h_bound_same=h_saved_life==h_lifetime&&h_saved_lease==h_lease&&h_saved_session==h_session;
    wire h_owner_current=h_pending&&h_authority&&h_bound_same;
    wire h_reader_exact=h_rsp_lifetime==h_saved_life&&h_rsp_lease==h_saved_lease&&h_rsp_session==h_saved_session;
    wire [267:0] raw_echo=h_raw_response[385:118];
    wire [1:0] raw_status=h_raw_response[117:116];
    wire [115:0] raw_data=h_raw_response[115:0];
    wire echo_exact=h_pending&&raw_echo==h_echo;
    assign h_req_ready=h_request_allowed&&hm_req_ready&&!h_pending;
    assign h_req_denied=h_req_valid&&!h_request_allowed;
    assign h_rsp_valid=h_live&&hm_rsp_valid&&echo_exact&&h_owner_current&&!h_invalidated&&h_reader_exact&&!h_fault;
    assign h_rsp_op=h_rsp_valid?h_saved_op:2'b0;
    assign h_rsp_ticket=h_rsp_valid?h_saved_ticket:64'b0;
    assign h_rsp_index=h_rsp_valid?h_saved_index:9'b0;
    assign h_rsp_ok=h_rsp_valid&&h_saved_ok;
    assign h_rsp_status=h_rsp_valid?raw_status:2'b0;
    assign {h_descriptor_valid,h_word_fault,h_release_ready,h_complete_ready,
            h_descriptor_ticket,h_descriptor_length,h_word_data,h_word_be,h_word_last}
        =h_rsp_valid&&raw_status==0?raw_data:116'b0;
    wire discard_reply=hm_rsp_valid&&(!echo_exact||!h_owner_current||h_invalidated||h_fault);
    wire hm_rsp_ready=discard_reply||(h_rsp_valid&&h_rsp_ready);
    assign h_drained=h_live&&hm_drained&&!h_pending;
    always_ff @(posedge h_clk)begin
        if(!h_release[1])begin h_pending<=0;h_invalidated<=0;h_echo<=0;h_quarantined<=0;h_fault<=0;end
        else begin
            if(h_quarantined&&!h_pending&&h_authority&&!h_bound_same)h_quarantined<=0;
            if(h_req_valid&&h_req_ready)begin
                h_pending<=1;h_invalidated<=0;
                h_echo<={h_req_lifetime,h_req_lease,h_req_session,h_req_ticket,h_req_op,h_req_index,h_req_ok};
            end
            if(h_pending&&!h_owner_current)begin h_invalidated<=1;h_quarantined<=1;end
            if(hm_rsp_valid&&hm_rsp_ready)begin
                if(!echo_exact)h_fault<=1;
                if(!h_owner_current||h_invalidated||raw_status==3)h_quarantined<=1;
                h_pending<=0;h_invalidated<=0;
            end
        end
    end


    wire [63:0] d_req_life,d_req_lease,d_req_session,d_ticket;
    wire [1:0] d_op;wire [8:0] d_index;wire d_ok;
    assign {d_req_life,d_req_lease,d_req_session,d_ticket,d_op,d_index,d_ok}=request_payload;
    localparam [1:0] IDLE=0,WAIT_WORD=1,RETURN_REPLY=2;
    logic [1:0] d_state,d_status;
    logic [267:0] d_echo;
    logic [115:0] d_data;
    logic [10:0] d_length_q;
    wire [63:0] d_saved_life,d_saved_lease,d_saved_session,d_saved_ticket;
    wire [1:0] d_saved_op;wire [8:0] d_saved_index;wire d_saved_ok;
    assign {d_saved_life,d_saved_lease,d_saved_session,d_saved_ticket,d_saved_op,d_saved_index,d_saved_ok}=d_echo;
    wire d_exact=d_req_life==d_lifetime&&d_req_lease==d_lease&&d_req_session==d_session;
    wire d_owner_current=d_authority&&d_saved_life==d_lifetime&&d_saved_lease==d_lease&&d_saved_session==d_session;
    wire actual_owner=host_pending&&host_ticket==d_saved_ticket;
    wire d_request_allowed=d_live&&d_state==IDLE&&dm_req_valid&&d_authority&&d_exact&&!d_fault;
    wire query=d_op==3;
    wire query_exact=d_ticket==0&&d_index==0&&!d_ok;
    assign word_req_valid=d_request_allowed&&!query;
    assign word_req_lifetime=d_req_life;assign word_req_lease=d_req_lease;assign word_req_session=d_req_session;
    assign word_req_ticket=d_ticket;assign word_req_op=d_op;assign word_req_index=d_index;assign word_req_ok=d_ok;
    // Local reader uses trusted current authority; request comparison
    // and saved word identity are independently checked before take.
    assign word_rsp_lifetime=d_lifetime;assign word_rsp_lease=d_lease;assign word_rsp_session=d_session;
    assign dm_req_ready=d_live&&d_state==IDLE&&(!d_authority||!d_exact||d_fault||query||
                        word_req_ready||word_req_denied||word_fault);
    wire [10:0] word_start={d_saved_index,2'b0};
    wire [10:0] remaining=d_length_q-word_start;
    wire [3:0] expected_be=remaining>=4?4'b1111:remaining==3?4'b0111:remaining==2?4'b0011:4'b0001;
    wire expected_last=remaining<=4;
    wire metadata_exact=word_ticket==d_saved_ticket&&word_index==d_saved_index&&
        word_start<d_length_q&&word_be==expected_be&&word_last==expected_last;
    assign word_ready=d_live&&d_state==WAIT_WORD&&d_owner_current&&actual_owner&&word_valid&&metadata_exact&&!d_fault;
    assign dm_rsp_valid=d_live&&d_state==RETURN_REPLY;
    // Data observed but not yet launched is masked if its authority
    // disappears. Accepted RELEASE/COMPLETE are historical real edges.
    wire data_lost=d_status==0&&(d_saved_op==0||d_saved_op==3)&&
        (!d_owner_current||(d_saved_op==0&&!actual_owner));
    assign response_payload={d_echo,(data_lost?2'd3:d_status),(data_lost?116'b0:d_data)};
    assign d_drained=d_live&&dm_drained&&d_state==IDLE;
    always_ff @(posedge d_clk)begin
        if(!d_release[1])begin d_state<=IDLE;d_echo<=0;d_status<=0;d_data<=0;d_length_q<=0;d_fault<=0;end
        else case(d_state)
            IDLE:if(dm_req_valid&&dm_req_ready)begin
                d_echo<=request_payload;d_data<=0;
                if(!d_request_allowed)begin d_status<=2;d_state<=RETURN_REPLY;end
                else if(query)begin
                    d_status<=query_exact?2'd0:2'd1;d_state<=RETURN_REPLY;
                    if(query_exact)d_data<={word_descriptor_valid,word_fault,word_release_ready,word_complete_ready,
                        word_descriptor_ticket,word_descriptor_length,37'b0};
                end else if(word_req_accepted)begin
                    if(d_op==0)begin d_length_q<=word_descriptor_length;d_state<=WAIT_WORD;end
                    else begin d_status<=0;d_state<=RETURN_REPLY;end
                end else begin
                    d_status<=word_req_denied?2'd2:2'd1;d_state<=RETURN_REPLY;
                end
            end
            WAIT_WORD:if(!d_owner_current||!actual_owner||word_fault)begin d_status<=3;d_state<=RETURN_REPLY;end
                else if(word_valid)begin
                    if(word_ready)begin
                        d_status<=0;d_data<={79'b0,word_data,word_be,word_last};d_state<=RETURN_REPLY;
                    end else begin
                        d_fault<=1;d_status<=3;d_state<=RETURN_REPLY;
                    end
                end
            RETURN_REPLY:if(dm_rsp_valid&&dm_rsp_ready)d_state<=IDLE;
            default:d_state<=IDLE;
        endcase
    end
    atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(268),.RESPONSE_BITS(386)) mailbox_inst(
        .h_clk(h_clk),.d_clk(d_clk),.reset(reset),.h_stop(h_stop||!h_request_allowed),
        .h_req_valid(h_req_valid&&h_request_allowed&&!h_pending),.h_req_ready(hm_req_ready),
        .h_req_payload({h_req_lifetime,h_req_lease,h_req_session,h_req_ticket,h_req_op,h_req_index,h_req_ok}),
        .h_rsp_valid(hm_rsp_valid),.h_rsp_ready(hm_rsp_ready),.h_rsp_payload(h_raw_response),.h_drained(hm_drained),
        .d_req_valid(dm_req_valid),.d_req_ready(dm_req_ready),.d_req_payload(request_payload),
        .d_rsp_valid(dm_rsp_valid),.d_rsp_ready(dm_rsp_ready),.d_rsp_payload(response_payload),.d_drained(dm_drained)
    );
endmodule
