// MIT — trusted administrative transport separate from ordinary NIC data.
// Only coordinated system reset resets this mailbox. Local loss is a
// synchronous NIC-domain admission fence, never a mailbox reset.
module atlas_ne2000_admin_cdc(
    input logic clk,a_clk,rst,loss,
    input logic a_cmd_valid,
    output logic a_cmd_ready,
    input logic [63:0] a_cmd_epoch,a_cmd_id,a_cmd_arg,
    input logic [2:0] a_cmd_op,
    output logic a_rsp_valid,
    input logic a_rsp_ready,
    output logic [63:0] a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,
    output logic [2:0] a_rsp_op,
    output logic [1:0] a_rsp_result,
    output logic [7:0] a_rsp_status,
    output logic [63:0] a_rsp_session,a_rsp_ticket,
    output logic a_drained,
    output logic admin_valid,
    input logic admin_ready,
    output logic [63:0] admin_epoch,admin_id,admin_arg,
    output logic [2:0] admin_op,
    input logic admin_rsp_valid,
    output logic admin_rsp_ready,
    input logic [63:0] admin_rsp_epoch,admin_rsp_id,admin_rsp_arg,admin_rsp_next_epoch,
    input logic [2:0] admin_rsp_op,
    input logic [1:0] admin_rsp_result,
    input logic [7:0] admin_rsp_status,
    input logic [63:0] admin_rsp_session,admin_rsp_ticket
);
    // A queued request must not remain continuously offered over local
    // loss: the real supervisor disarms on loss and requires valid low
    // on a later NIC edge. Preserve the request in the mailbox and
    // reopen the offer only AFTER that low-valid edge. Both handshake
    // directions are gated, so no mailbox-only or supervisor-only take.
    logic offer_enable;
    always_ff @(posedge clk)begin
        if(rst||loss)offer_enable<=0;
        else offer_enable<=1;
    end
    wire d_valid,d_ready,d_drained;
    wire offer_allowed=!rst&&!loss&&offer_enable;
    assign admin_valid=d_valid&&offer_allowed;
    assign d_ready=admin_ready&&offer_allowed;
    atlas_ne2000_cdc_mailbox #(.REQUEST_BITS(195),.RESPONSE_BITS(397)) admin_mailbox(
        .h_clk(a_clk),.d_clk(clk),.reset(rst),.h_stop(1'b0),
        .h_req_valid(a_cmd_valid),.h_req_ready(a_cmd_ready),
        .h_req_payload({a_cmd_epoch,a_cmd_id,a_cmd_arg,a_cmd_op}),
        .h_rsp_valid(a_rsp_valid),.h_rsp_ready(a_rsp_ready),
        .h_rsp_payload({a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,
                         a_rsp_op,a_rsp_result,a_rsp_status,a_rsp_session,a_rsp_ticket}),
        .h_drained(a_drained),.d_req_valid(d_valid),.d_req_ready(d_ready),
        .d_req_payload({admin_epoch,admin_id,admin_arg,admin_op}),
        .d_rsp_valid(admin_rsp_valid),.d_rsp_ready(admin_rsp_ready),
        .d_rsp_payload({admin_rsp_epoch,admin_rsp_id,admin_rsp_arg,admin_rsp_next_epoch,
                         admin_rsp_op,admin_rsp_result,admin_rsp_status,admin_rsp_session,admin_rsp_ticket}),
        .d_drained(d_drained));
endmodule
