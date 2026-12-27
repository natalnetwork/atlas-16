// MIT — synchronous, transport-neutral bounded output snapshot.
// One source view and one word response. View release is not NIC
// ACK/release/completion except for the opt-in actual held-byte consume.
module atlas_ne2000_host_view_lane #(
    parameter integer PAYLOAD_BITS=88,
    parameter integer CONSUME_ON_RELEASE=0
)(
    input logic clk,rst,session_active,session_open,
    input logic [63:0] active_session,next_session,
    input logic req_valid,
    output logic req_ready,
    input logic [63:0] req_session,req_token,
    input logic [2:0] req_op, // ACQUIRE 0, READ 1, RELEASE 2, DISCARD 3
    input logic [15:0] req_index,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic rsp_accepted,
    output logic [63:0] rsp_session,rsp_token,
    output logic [2:0] rsp_op,
    output logic [31:0] rsp_data,
    input logic source_valid,
    input logic [63:0] source_session,
    input logic [PAYLOAD_BITS-1:0] source_payload,
    output logic source_consume,view_current,view_stale,drained
);
    localparam integer WORDS=(PAYLOAD_BITS+31)/32;
    localparam integer PAD=WORDS*32-PAYLOAD_BITS;
    localparam [1:0] IDLE=0,HELD=1,STALE=2;
    localparam [2:0] ACQUIRE_OP=0,READ_OP=1,RELEASE_OP=2,DISCARD_OP=3;
    logic [1:0] state;
    logic [63:0] epoch,high_water,token_q;
    logic [PAYLOAD_BITS-1:0] payload_q;
    logic [WORDS-1:0] read_mask;
    logic rsp_pending,rsp_ok_q;
    logic [63:0] rsp_session_q,rsp_token_q;
    logic [2:0] rsp_op_q;
    logic [31:0] rsp_data_q;
    wire live=!rst&&session_active&&epoch!=0&&active_session==epoch;
    wire same_session=req_session==epoch;
    wire same_key=same_session&&req_token==token_q;
    wire source_current=source_valid&&source_session==epoch;
    wire source_exact=source_current&&source_payload==payload_q;
    assign view_current=live&&state==HELD&&source_exact;
    assign view_stale=live&&(state==STALE||(state==HELD&&!source_exact));
    wire [WORDS*32-1:0] padded={{PAD{1'b0}},payload_q};
    wire [WORDS-1:0] read_select;
    genvar w;
    generate for(w=0;w<WORDS;w=w+1)begin:word_select
        assign read_select[w]=req_index==16'(w);
    end endgenerate
    logic [31:0] read_data;
    integer j;
    always_comb begin
        read_data=0;
        for(j=0;j<WORDS;j=j+1)if(read_select[j])read_data=padded[32*j+:32];
    end
    wire op_ok=same_session&&(
        (req_op==ACQUIRE_OP&&state==IDLE&&req_token>high_water&&source_current)||
        (req_op==READ_OP&&view_current&&same_key&&(|read_select))||
        (req_op==RELEASE_OP&&view_current&&same_key&&(&read_mask))||
        (req_op==DISCARD_OP&&(state==HELD||state==STALE)&&same_key));
    assign req_ready=live&&!rsp_pending;
    wire request_fire=req_valid&&req_ready;
    assign rsp_valid=live&&rsp_pending;
    assign rsp_accepted=rsp_valid&&rsp_ok_q;
    assign rsp_session=rsp_valid?rsp_session_q:64'b0;
    assign rsp_token=rsp_valid?rsp_token_q:64'b0;
    assign rsp_op=rsp_valid?rsp_op_q:3'b0;
    assign rsp_data=rsp_valid?rsp_data_q:32'b0;
    // The local source must present held valid independently of consume.
    // Source withdrawal or same-edge cancellation wins over RELEASE.
    generate if(CONSUME_ON_RELEASE)begin:consume_enabled
        assign source_consume=request_fire&&op_ok&&req_op==RELEASE_OP;
    end else begin:passive_view
        assign source_consume=1'b0;
    end endgenerate
    assign drained=!rst&&state==IDLE&&!rsp_pending;
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;epoch<=0;high_water<=0;token_q<=0;payload_q<=0;read_mask<=0;
            rsp_pending<=0;rsp_ok_q<=0;rsp_session_q<=0;rsp_token_q<=0;rsp_op_q<=0;rsp_data_q<=0;
        end else if(session_open&&drained&&!session_active&&next_session!=0)begin
            epoch<=next_session;high_water<=0;token_q<=0;read_mask<=0;
        end else if(!live)begin
            // A previously consumed source cannot be undone. Lost response
            // is ambiguous; future host must not replay old release.
            state<=IDLE;token_q<=0;read_mask<=0;rsp_pending<=0;
        end else begin
            // Observed withdrawal latches STALE even if source later returns
            // identical bits. The already-registered response is historical.
            if(state==HELD&&!source_exact)state<=STALE;
            if(rsp_valid&&rsp_ready)rsp_pending<=0;
            if(request_fire)begin
                rsp_pending<=1;rsp_ok_q<=op_ok;rsp_session_q<=req_session;
                rsp_token_q<=req_token;rsp_op_q<=req_op;
                rsp_data_q<=op_ok&&req_op==READ_OP?read_data:32'b0;
                if(op_ok)case(req_op)
                    ACQUIRE_OP:begin
                        token_q<=req_token;high_water<=req_token;payload_q<=source_payload;
                        read_mask<=0;state<=HELD;
                    end
                    READ_OP:read_mask<=read_mask|read_select;
                    RELEASE_OP,DISCARD_OP:begin state<=IDLE;token_q<=0;read_mask<=0;end
                    default:begin end
                endcase
            end
        end
    end
endmodule
