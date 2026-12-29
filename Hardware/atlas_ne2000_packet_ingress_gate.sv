// MIT — synchronous, optional tagged ingress in front of ordinary packet MMIO.
// Tags convey independently established identity, not authentication. All
// authority fields, fence and tags are coherent h_clk-domain inputs from
// the future trusted provider, not raw asynchronous bus values.
module atlas_ne2000_packet_ingress_gate(
    input logic clk,rst,ingress_fence,service_authorized,
    input logic [63:0] boot_lifetime,lease_token,authorized_session,
    input logic req_valid,req_write,
    input logic [5:0] req_offset,
    input logic [31:0] req_wdata,
    input logic [3:0] req_byteenable,
    input logic [63:0] req_lifetime,req_lease,req_session,
    output logic req_ready,req_denied,
    input logic rsp_ready,
    input logic [63:0] rsp_lifetime,rsp_lease,rsp_session,
    output logic rsp_valid,rsp_error,
    output logic [31:0] rsp_rdata,
    output logic adapter_fence,gate_busy,
    output logic down_req_valid,down_req_write,
    output logic [5:0] down_req_offset,
    output logic [31:0] down_req_wdata,
    output logic [3:0] down_req_byteenable,
    input logic down_req_ready,down_rsp_valid,down_rsp_error,
    input logic [31:0] down_rsp_rdata,
    output logic down_rsp_ready
);
    logic [63:0] sampled_lifetime,sampled_lease,sampled_session;
    logic [63:0] last_lifetime,last_lease,last_session;
    logic active_q,revoked_q,busy_q;
    logic [63:0] owner_lifetime,owner_lease,owner_session;
    wire authority_nonzero=boot_lifetime!=0&&lease_token!=0&&authorized_session!=0;
    wire stable=boot_lifetime==sampled_lifetime&&lease_token==sampled_lease&&authorized_session==sampled_session;
    wire same_grant=boot_lifetime==last_lifetime&&lease_token==last_lease&&authorized_session==last_session;
    // Within a boot lifetime a replacement must have a greater lease and
    // must not regress the independently established accepted session.
    // Lifetime non-reuse across coordinated boots remains a provider duty.
    wire fresh=last_lifetime==0||boot_lifetime!=last_lifetime||
        (lease_token>last_lease&&authorized_session>=last_session);
    wire allowed=!rst&&!ingress_fence&&service_authorized&&authority_nonzero&&stable&&
        ((same_grant&&!revoked_q)||fresh);
    assign adapter_fence=!allowed;
    wire req_exact=req_lifetime==boot_lifetime&&req_lease==lease_token&&req_session==authorized_session;
    wire owner_live=owner_lifetime==boot_lifetime&&owner_lease==lease_token&&owner_session==authorized_session;
    wire rsp_exact=rsp_lifetime==owner_lifetime&&rsp_lease==owner_lease&&rsp_session==owner_session;
    assign gate_busy=busy_q; // trusted observation only
    assign req_denied=req_valid&&(!allowed||!req_exact);
    assign req_ready=allowed&&req_exact&&!busy_q&&down_req_ready;
    assign down_req_valid=allowed&&req_exact&&!busy_q&&req_valid;
    assign down_req_write=down_req_valid&&req_write;
    assign down_req_offset=down_req_valid?req_offset:6'b0;
    assign down_req_wdata=down_req_valid?req_wdata:32'b0;
    assign down_req_byteenable=down_req_valid?req_byteenable:4'b0;
    assign rsp_valid=allowed&&busy_q&&owner_live&&rsp_exact&&down_rsp_valid;
    assign rsp_error=rsp_valid&&down_rsp_error;
    assign rsp_rdata=rsp_valid?down_rsp_rdata:32'b0;
    assign down_rsp_ready=rsp_valid&&rsp_ready;

    always_ff @(posedge clk)begin
        if(rst)begin
            sampled_lifetime<=0;sampled_lease<=0;sampled_session<=0;
            last_lifetime<=0;last_lease<=0;last_session<=0;active_q<=0;revoked_q<=0;
            busy_q<=0;owner_lifetime<=0;owner_lease<=0;owner_session<=0;
        end else begin
            sampled_lifetime<=boot_lifetime;sampled_lease<=lease_token;sampled_session<=authorized_session;
            if(allowed)begin
                last_lifetime<=boot_lifetime;last_lease<=lease_token;last_session<=authorized_session;
                active_q<=1;revoked_q<=0;
            end else begin
                if(active_q)revoked_q<=1;
                active_q<=0;
            end
            if(!allowed||(busy_q&&!owner_live))begin
                // Adapter simultaneously receives a fence. It flushes its
                // bus staging/reply but retains any accepted NIC envelope.
                busy_q<=0;owner_lifetime<=0;owner_lease<=0;owner_session<=0;
            end else if(down_req_valid&&down_req_ready)begin
                busy_q<=1;owner_lifetime<=boot_lifetime;owner_lease<=lease_token;owner_session<=authorized_session;
            end else if(down_rsp_valid&&down_rsp_ready)begin
                busy_q<=0;owner_lifetime<=0;owner_lease<=0;owner_session<=0;
            end
        end
    end
endmodule
