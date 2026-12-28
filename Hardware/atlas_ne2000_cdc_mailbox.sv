// MIT — bundled-data single transaction CDC. No physical address or NIC
// session administration here. Common coordinated reset is mandatory;
// valid/ready outputs mask immediately, each local reset releases with
// its own clock. Actual physical timing constraints are a separate gate.
module atlas_ne2000_cdc_mailbox #(
    parameter integer REQUEST_BITS=183,
    parameter integer RESPONSE_BITS=186
)(
    input logic h_clk,d_clk,reset,h_stop,
    input logic h_req_valid,
    output logic h_req_ready,
    input logic [REQUEST_BITS-1:0] h_req_payload,
    output logic h_rsp_valid,
    input logic h_rsp_ready,
    output logic [RESPONSE_BITS-1:0] h_rsp_payload,
    output logic h_drained,
    output logic d_req_valid,
    input logic d_req_ready,
    output logic [REQUEST_BITS-1:0] d_req_payload,
    input logic d_rsp_valid,
    output logic d_rsp_ready,
    input logic [RESPONSE_BITS-1:0] d_rsp_payload,
    output logic d_drained
);
    // These annotations document control synchronizer intent. The
    // target fitter/constraints must identify and review actual chains.
    (* async_reg = "true" *) logic [1:0] h_reset_release,d_reset_release;
    (* async_reg = "true" *) logic [1:0] d_up_sync,h_up_sync;
    (* async_reg = "true" *) logic [1:0] request_sync,response_sync;
    wire h_up=h_reset_release[1],d_up=d_reset_release[1];
    wire h_live=!reset&&h_up&&d_up_sync[1];
    wire d_live=!reset&&d_up&&h_up_sync[1];
    always_ff @(posedge h_clk or posedge reset)begin
        if(reset)h_reset_release<=0;
        else h_reset_release<={h_reset_release[0],1'b1};
    end
    always_ff @(posedge d_clk or posedge reset)begin
        if(reset)d_reset_release<=0;
        else d_reset_release<={d_reset_release[0],1'b1};
    end
    // Payload banks are intentionally NOT bitwise synchronized. Launch
    // stays immutable across control synchronizers plus capture edge.
    logic req_toggle,reply_toggle,d_seen;
    logic [REQUEST_BITS-1:0] h_launch,d_capture;
    logic [RESPONSE_BITS-1:0] d_launch,h_capture;
    always_ff @(posedge h_clk)begin
        if(!h_up)begin
            d_up_sync<=0;response_sync<=0;
        end else begin
            d_up_sync<={d_up_sync[0],d_up};
            response_sync<={response_sync[0],reply_toggle};
        end
    end
    always_ff @(posedge d_clk)begin
        if(!d_up)begin
            h_up_sync<=0;request_sync<=0;
        end else begin
            h_up_sync<={h_up_sync[0],h_up};
            request_sync<={request_sync[0],req_toggle};
        end
    end
    localparam [1:0] H_IDLE=0,H_WAIT=1,H_REPLY=2;
    localparam [1:0] D_IDLE=0,D_OFFER=1,D_WAIT=2;
    logic [1:0] h_state,d_state;
    assign h_req_ready=h_live&&!h_stop&&h_state==H_IDLE;
    assign h_rsp_valid=h_live&&h_state==H_REPLY;
    assign h_rsp_payload=h_rsp_valid?h_capture:'0;
    assign h_drained=h_live&&h_state==H_IDLE;
    assign d_req_valid=d_live&&d_state==D_OFFER;
    assign d_req_payload=d_req_valid?d_capture:'0;
    assign d_rsp_ready=d_live&&d_state==D_WAIT;
    // Local observation only; a new source request may be in flight.
    assign d_drained=d_live&&d_state==D_IDLE&&request_sync[1]==d_seen;
    always_ff @(posedge h_clk)begin
        if(!h_up)begin
            h_state<=H_IDLE;req_toggle<=0;h_launch<=0;h_capture<=0;
        end else if(h_live)begin
            case(h_state)
                H_IDLE:if(h_req_valid&&h_req_ready)begin
                    h_launch<=h_req_payload;req_toggle<=~req_toggle;h_state<=H_WAIT;
                end
                H_WAIT:if(response_sync[1]==req_toggle)begin
                    h_capture<=d_launch;h_state<=H_REPLY;
                end
                H_REPLY:if(h_rsp_valid&&h_rsp_ready)h_state<=H_IDLE;
                default:begin end
            endcase
        end
    end
    always_ff @(posedge d_clk)begin
        if(!d_up)begin
            d_state<=D_IDLE;d_seen<=0;reply_toggle<=0;d_capture<=0;d_launch<=0;
        end else if(d_live)begin
            case(d_state)
                D_IDLE:if(request_sync[1]!=d_seen)begin
                    d_capture<=h_launch;d_seen<=request_sync[1];d_state<=D_OFFER;
                end
                D_OFFER:if(d_req_valid&&d_req_ready)d_state<=D_WAIT;
                D_WAIT:if(d_rsp_valid&&d_rsp_ready)begin
                    d_launch<=d_rsp_payload;reply_toggle<=d_seen;d_state<=D_IDLE;
                end
                default:begin end
            endcase
        end
    end
endmodule
