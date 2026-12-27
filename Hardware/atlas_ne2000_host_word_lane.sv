// MIT — synchronous transport-neutral command assembly, one slot.
// No MMIO address, CDC, physical link or guest NIC side effects here.
// Session/open signals must come from the trusted real session guard;
// the caller must additionally prove peer transport and NIC drain.
module atlas_ne2000_host_word_lane #(
    parameter integer PAYLOAD_BITS=108
)(
    input logic clk,rst,session_active,session_open,
    input logic [63:0] active_session,next_session,
    input logic req_valid,
    output logic req_ready,
    input logic [63:0] req_session,req_token,
    input logic [2:0] req_op, // BEGIN 0, WRITE 1, SUBMIT 2, ACK 3, CANCEL 4
    input logic [15:0] req_index,
    input logic [31:0] req_data,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic rsp_accepted,
    output logic [63:0] rsp_session,rsp_token,
    output logic [2:0] rsp_op,
    output logic offer_valid,
    output logic [PAYLOAD_BITS-1:0] offer_payload,
    output logic [63:0] offer_session,offer_token,
    input logic peer_ready,peer_accepted,peer_rejected,
    output logic result_valid,
    output logic [63:0] result_session,result_token,
    output logic [1:0] result_code, // 1 accepted, 2 rejected, 3 protocol fault
    output logic fault,drained
);
    localparam integer WORDS=(PAYLOAD_BITS+31)/32;
    localparam [2:0] IDLE=0,STAGE=1,OFFER=2,RESULT=3,FAULT=4;
    localparam [2:0] BEGIN_OP=0,WRITE_OP=1,SUBMIT_OP=2,ACK_OP=3,CANCEL_OP=4;
    logic [2:0] state;
    logic [63:0] epoch,high_water,token_q;
    logic [WORDS*32-1:0] stage;
    logic [WORDS-1:0] written;
    logic [1:0] code_q;
    logic rsp_pending,rsp_ok_q;
    logic [63:0] rsp_session_q,rsp_token_q;
    logic [2:0] rsp_op_q;
    wire live=!rst&&session_active&&epoch!=0&&active_session==epoch;
    wire same_session=req_session==epoch;
    wire same_key=same_session&&req_token==token_q;
    wire pad_ok=(stage>>PAYLOAD_BITS)==0;
    wire [WORDS-1:0] write_select;
    genvar w;
    generate for(w=0;w<WORDS;w=w+1)begin:word_select
        assign write_select[w]=req_index==16'(w)&&!written[w];
    end endgenerate
    wire op_ok=same_session&&(
        (req_op==BEGIN_OP&&state==IDLE&&req_token>high_water)||
        (req_op==WRITE_OP&&state==STAGE&&same_key&&(|write_select))||
        (req_op==SUBMIT_OP&&state==STAGE&&same_key&&(&written)&&pad_ok)||
        (req_op==ACK_OP&&state==RESULT&&same_key)||
        (req_op==CANCEL_OP&&state==STAGE&&same_key));
    assign req_ready=live&&!rsp_pending;
    wire request_fire=req_valid&&req_ready;
    assign rsp_valid=live&&rsp_pending;
    assign rsp_accepted=rsp_valid&&rsp_ok_q;
    assign rsp_session=rsp_valid?rsp_session_q:64'b0;
    assign rsp_token=rsp_valid?rsp_token_q:64'b0;
    assign rsp_op=rsp_valid?rsp_op_q:3'b0;
    // Offer depends on stored phase and session only, never on a peer
    // verdict or readiness: no combinational handshake feedback.
    assign offer_valid=live&&state==OFFER;
    assign offer_payload=offer_valid?stage[PAYLOAD_BITS-1:0]:'0;
    assign offer_session=offer_valid?epoch:64'b0;
    assign offer_token=offer_valid?token_q:64'b0;
    assign result_valid=live&&(state==RESULT||state==FAULT);
    assign result_session=result_valid?epoch:64'b0;
    assign result_token=result_valid?token_q:64'b0;
    assign result_code=result_valid?code_q:2'b0;
    assign fault=live&&state==FAULT;
    assign drained=!rst&&state==IDLE&&!rsp_pending;
    integer i;
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;epoch<=0;high_water<=0;token_q<=0;stage<=0;written<=0;code_q<=0;
            rsp_pending<=0;rsp_ok_q<=0;rsp_session_q<=0;rsp_token_q<=0;rsp_op_q<=0;
        end else if(session_open&&drained&&!session_active&&next_session!=0)begin
            // Actual accepted opening edge precedes active. Old lane slots
            // have drained; only this trusted event installs a new epoch.
            epoch<=next_session;high_water<=0;token_q<=0;written<=0;code_q<=0;
        end else if(!live)begin
            // Revoke loses unobserved verdicts, not accepted peer effects.
            // High-water survives until the next accepted fresh session.
            state<=IDLE;token_q<=0;written<=0;code_q<=0;rsp_pending<=0;
        end else begin
            if(rsp_valid&&rsp_ready)rsp_pending<=0;
            if(request_fire)begin
                rsp_pending<=1;rsp_ok_q<=op_ok;rsp_session_q<=req_session;
                rsp_token_q<=req_token;rsp_op_q<=req_op;
                if(op_ok)case(req_op)
                    BEGIN_OP:begin
                        token_q<=req_token;high_water<=req_token;
                        written<=0;code_q<=0;state<=STAGE;
                    end
                    WRITE_OP:for(i=0;i<WORDS;i=i+1)if(write_select[i])begin
                        stage[32*i+:32]<=req_data;written[i]<=1;
                    end
                    SUBMIT_OP:state<=OFFER;
                    ACK_OP,CANCEL_OP:begin state<=IDLE;token_q<=0;written<=0;code_q<=0;end
                    default:begin end
                endcase
            end
            if(offer_valid&&peer_ready)begin
                if(peer_accepted^peer_rejected)begin
                    code_q<=peer_accepted?2'd1:2'd2;state<=RESULT;
                end else begin
                    code_q<=2'd3;state<=FAULT;
                end
            end
        end
    end
endmodule
