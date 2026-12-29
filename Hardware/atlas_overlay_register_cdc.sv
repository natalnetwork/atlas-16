// MIT — logical ATB1 access transport with unrelated clocks.
// Single outstanding relative 32-bit bus operation, no physical HPS
// mapping. Master holds its access until waitrequest drops. Coordinated
// transport reset discards both directions; master must present idle
// after reset before a new operation. Trusted lease request is d_clk
// synchronous and must be withdrawn after reset before fresh grant.
module atlas_overlay_register_cdc(
    input logic h_clk,d_clk,reset,lease_request,
    input logic [5:0] h_avs_address,
    input logic h_avs_read,h_avs_write,
    input logic [3:0] h_avs_byteenable,
    input logic [31:0] h_avs_writedata,
    output logic [31:0] h_avs_readdata,
    output logic h_avs_waitrequest,h_protocol_fault,h_armed,h_drained,
    output logic d_drained,d_session_ready,target_lease_valid,
    output logic [5:0] d_avs_address,
    output logic d_avs_read,d_avs_write,
    output logic [3:0] d_avs_byteenable,
    output logic [31:0] d_avs_writedata,
    input logic [31:0] d_avs_readdata,
    input logic d_avs_waitrequest
);
    (* async_reg = "true" *) logic [1:0] h_release,d_release;
    (* async_reg = "true" *) logic [1:0] armed_sync,fault_sync;
    wire h_up=h_release[1],d_up=d_release[1];
    always_ff @(posedge h_clk or posedge reset)begin
        if(reset)h_release<=0;
        else h_release<={h_release[0],1'b1};
    end
    always_ff @(posedge d_clk or posedge reset)begin
        if(reset)d_release<=0;
        else d_release<={d_release[0],1'b1};
    end
    // Canonicalize unused writedata on pure reads. Dual strobes and
    // invalid byte enables are NOT normalized; ATB1 must reject them.
    wire bus_active=h_avs_read||h_avs_write;
    wire [43:0] bus_payload={h_avs_address,h_avs_read,h_avs_write,
       h_avs_byteenable,h_avs_write?h_avs_writedata:32'b0};
    logic h_armed_reg,h_fault_reg,h_waiting;
    logic [43:0] hold_payload;
    wire h_req_ready,h_rsp_valid,h_rsp_ready,h_mailbox_drained;
    wire [31:0] h_rsp_payload;
    wire h_req_valid=h_armed&&!h_waiting&&bus_active&&!h_protocol_fault;
    wire same_access=bus_active&&bus_payload==hold_payload;
    wire h_complete=h_armed&&h_waiting&&!h_protocol_fault&&same_access&&h_rsp_valid;
    assign h_armed=!reset&&h_up&&h_armed_reg;
    assign h_protocol_fault=!reset&&h_up&&h_fault_reg;
    assign h_avs_waitrequest=!h_complete;
    assign h_avs_readdata=h_complete&&h_avs_read?h_rsp_payload:32'b0;
    assign h_rsp_ready=h_complete;
    assign h_drained=h_armed&&!h_waiting&&!h_protocol_fault&&h_mailbox_drained;
    always_ff @(posedge h_clk)begin
        if(!h_up)begin
            h_armed_reg<=0;h_fault_reg<=0;h_waiting<=0;hold_payload<=0;
        end else begin
            if(!h_armed_reg&&!bus_active)h_armed_reg<=1;
            if(h_req_valid&&h_req_ready)begin
                hold_payload<=bus_payload;h_waiting<=1;
            end else if(h_waiting)begin
                if(!same_access)h_fault_reg<=1; // master violated held-access contract
                else if(h_complete)begin h_waiting<=0;hold_payload<=0;end
            end
        end
    end
    // Propagate source armed/fault levels. An abandoned access must not
    // be acknowledged under a replacement payload; synchronized fault
    // also revokes the target lease. Already-accepted device effects
    // are not magically rolled back by an invalid master.
    always_ff @(posedge d_clk)begin
        if(!d_up)begin armed_sync<=0;fault_sync<=0;end
        else begin
            // Use locally reset-qualified levels, not raw synchronous state:
            // h_clk may have been stopped throughout the reset pulse.
            armed_sync<={armed_sync[0],h_armed};
            fault_sync<={fault_sync[0],h_protocol_fault};
        end
    end
    assign d_session_ready=!reset&&d_up&&armed_sync[1]&&!fault_sync[1];
    // Independent trusted supervisor grant. A held request from before
    // reset cannot grant access, and a revoked session cannot reacquire
    // the lease without a new coordinated transport reset.
    logic lease_armed,lease_active,lease_spent;
    always_ff @(posedge d_clk)begin
        if(!d_up)begin lease_armed<=0;lease_active<=0;lease_spent<=0;end
        else begin
            if(!lease_request&&!lease_active&&!lease_spent)lease_armed<=1;
            if(lease_armed&&!lease_spent&&!lease_active&&lease_request&&d_session_ready)
                lease_active<=1;
            if(fault_sync[1]||(lease_active&&!lease_request))begin
                lease_active<=0;lease_armed<=0;lease_spent<=1;
            end
        end
    end
    assign target_lease_valid=lease_active&&lease_request&&d_session_ready;
    wire d_req_valid,d_req_ready,d_rsp_valid,d_rsp_ready,d_mailbox_drained;
    wire [43:0] d_req_payload;
    logic d_reply_pending;
    logic [31:0] d_reply_data;
    // Target interface has no absolute map. Existing ATB1 runs in
    // d_clk and accepts its strobes exactly once at !waitrequest.
    wire d_offer=d_req_valid&&d_session_ready&&!d_reply_pending;
    assign d_avs_address=d_req_payload[43:38];
    assign d_avs_read=d_offer&&d_req_payload[37];
    assign d_avs_write=d_offer&&d_req_payload[36];
    assign d_avs_byteenable=d_req_payload[35:32];
    assign d_avs_writedata=d_req_payload[31:0];
    assign d_req_ready=d_offer&&!d_avs_waitrequest;
    assign d_rsp_valid=d_session_ready&&d_reply_pending;
    assign d_drained=d_session_ready&&d_mailbox_drained&&!d_reply_pending;
    always_ff @(posedge d_clk)begin
        if(!d_up)begin d_reply_pending<=0;d_reply_data<=0;end
        else begin
            if(d_req_valid&&d_req_ready)begin
                d_reply_data<=d_avs_read?d_avs_readdata:32'b0;
                d_reply_pending<=1;
            end else if(d_rsp_valid&&d_rsp_ready)begin
                d_reply_pending<=0;d_reply_data<=0;
            end
        end
    end
    atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(44),.RESPONSE_BITS(32)) crossing(
        .h_clk(h_clk),.d_clk(d_clk),.reset(reset),
        .h_stop(!h_armed||h_protocol_fault),
        .h_req_valid(h_req_valid),.h_req_ready(h_req_ready),.h_req_payload(bus_payload),
        .h_rsp_valid(h_rsp_valid),.h_rsp_ready(h_rsp_ready),.h_rsp_payload(h_rsp_payload),
        .h_drained(h_mailbox_drained),
        .d_req_valid(d_req_valid),.d_req_ready(d_req_ready),.d_req_payload(d_req_payload),
        .d_rsp_valid(d_rsp_valid),.d_rsp_ready(d_rsp_ready),.d_rsp_payload(d_reply_data),
        .d_drained(d_mailbox_drained));
endmodule
