// MIT — local host RX envelope/ownership fence. No physical transport.
// Synchronous session signals come from atlas_ne2000_session_guard;
// session_open is its accepted activation edge, connected only when
// this bridge and other local owners have actually drained.
// One frame in flight, no additional packet RAM: the final byte alone
// is held until an explicit matching COMMIT. Earlier bytes enter only
// the NIC's private stage. The real NIC retains all publication rights.
module atlas_ne2000_host_rx_guard(
    input logic clk,rst,session_active,session_open,session_match,
    input logic [63:0] active_session,
    input logic msg_valid,
    input logic [2:0] msg_op, // 0 begin, 1 byte, 2 commit, 3 abort, 4 ACK
    input logic [63:0] msg_session,msg_sequence,
    input logic [15:0] msg_length,msg_index,
    input logic [7:0] msg_data,
    input logic msg_last,
    output logic msg_ready,msg_accepted,msg_rejected,
    output logic result_valid,
    output logic [63:0] result_session,result_sequence,
    output logic [3:0] result_code, // exact NIC terminal result
    output logic [1:0] result_transport, // 0 normal, 1 explicit abort, 2 malformed
    output logic drained,
    output logic nic_start_valid,
    output logic [15:0] nic_start_len,
    input logic nic_start_ready,
    output logic nic_byte_valid,nic_byte_last,
    output logic [7:0] nic_byte_data,
    input logic nic_byte_ready,
    output logic nic_abort,
    input logic nic_done_valid,
    output logic nic_done_ready,
    input logic [3:0] nic_done_result
);
    localparam [2:0] IDLE=0,STREAM=1,HELD=2,WAIT_DONE=3,DRAIN=4,RESULT=5;
    localparam [2:0] BEGIN_OP=0,BYTE_OP=1,COMMIT_OP=2,ABORT_OP=3,ACK_OP=4;
    logic [2:0] state;
    logic [63:0] high_water,session_q,sequence_q;
    logic [15:0] length_q,pos;
    logic [7:0] last_byte;
    logic [3:0] code_q;
    logic [1:0] reason_q;
    wire owns_nic=state==STREAM||state==HELD||state==WAIT_DONE||state==DRAIN;
    wire live=session_active&&active_session==session_q;
    wire matching=session_match&&msg_session==session_q&&msg_sequence==sequence_q;
    wire new_descriptor=session_match&&msg_sequence>high_water&&msg_length>=16'd60&&msg_length<=16'd1514;
    wire final_index=pos==length_q-16'd1;
    wire byte_ok=msg_index==pos&&msg_last==final_index;
    assign drained=!rst&&state==IDLE&&!nic_done_valid&&nic_start_ready;
    assign nic_done_ready=!rst&&owns_nic; // remains true during external revoke
    assign result_valid=!rst&&state==RESULT&&live;
    assign result_session=result_valid?session_q:64'b0;
    assign result_sequence=result_valid?sequence_q:64'b0;
    assign result_code=result_valid?code_q:4'b0;
    assign result_transport=result_valid?reason_q:2'b0;

    // Ready and both verdicts refer to the current offered message.
    // The host must assert valid independently of ready and hold the
    // envelope under backpressure until handshake or session revoke.
    // A real terminal has priority over an otherwise concurrent offer.
    always_comb begin
        msg_ready=0;msg_accepted=0;msg_rejected=0;
        nic_start_valid=0;nic_start_len=0;
        nic_byte_valid=0;nic_byte_last=0;nic_byte_data=0;nic_abort=0;
        if(!rst&&!nic_done_valid)begin
            if((state==STREAM||state==HELD)&&!live)nic_abort=1;
            if(session_active&&msg_valid&&state!=DRAIN)begin
                if(!session_match)begin msg_ready=1;msg_rejected=1;end
                else if(msg_op==BEGIN_OP)begin
                    if(!new_descriptor)begin msg_ready=1;msg_rejected=1;end
                    else if(state==IDLE)begin
                        nic_start_valid=1;nic_start_len=msg_length;
                        msg_ready=nic_start_ready;msg_accepted=nic_start_ready;
                    end
                end else if(!matching||state==IDLE||!live)begin msg_ready=1;msg_rejected=1;end
                else case(state)
                    STREAM:case(msg_op)
                        BYTE_OP:if(!byte_ok)begin
                            msg_ready=1;msg_rejected=1;nic_abort=1;
                        end else if(final_index)begin
                            msg_ready=1;msg_accepted=1;
                        end else begin
                            nic_byte_valid=1;nic_byte_data=msg_data;
                            msg_ready=nic_byte_ready;msg_accepted=nic_byte_ready;
                        end
                        COMMIT_OP:begin end // early commit backpressured
                        ABORT_OP:begin msg_ready=1;msg_accepted=1;nic_abort=1;end
                        default:begin msg_ready=1;msg_rejected=1;end
                    endcase
                    HELD:case(msg_op)
                        BYTE_OP:begin msg_ready=1;msg_rejected=1;nic_abort=1;end
                        COMMIT_OP:begin nic_byte_valid=1;nic_byte_last=1;nic_byte_data=last_byte;
                            msg_ready=nic_byte_ready;msg_accepted=nic_byte_ready;end
                        ABORT_OP:begin msg_ready=1;msg_accepted=1;nic_abort=1;end
                        default:begin msg_ready=1;msg_rejected=1;end
                    endcase
                    RESULT:begin msg_ready=1;
                        if(msg_op==ACK_OP)msg_accepted=1;else msg_rejected=1;
                    end
                    default:begin msg_ready=1;msg_rejected=1;end
                endcase
            end
        end
    end

    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;high_water<=0;session_q<=0;sequence_q<=0;
            length_q<=0;pos<=0;last_byte<=0;code_q<=0;reason_q<=0;
        end else begin
            if(session_open&&drained)high_water<=0;
            // Do not lose an actual result merely because the external
            // session was revoked. Drain it internally and discard it
            // only if it can no longer be delivered to the same owner.
            if(nic_done_valid&&nic_done_ready)begin
                if(live&&state!=DRAIN)begin code_q<=nic_done_result;state<=RESULT;end
                else state<=IDLE;
            end else if(state!=IDLE&&!live)begin
                if(state==RESULT)state<=IDLE;
                else state<=DRAIN;
            end else case(state)
                IDLE:if(msg_accepted&&msg_op==BEGIN_OP)begin
                    high_water<=msg_sequence;session_q<=msg_session;sequence_q<=msg_sequence;
                    length_q<=msg_length;pos<=0;reason_q<=0;code_q<=0;state<=STREAM;
                end
                STREAM,HELD:begin
                    if(nic_abort&&msg_rejected)begin reason_q<=2;state<=WAIT_DONE;end
                    else if(msg_accepted&&msg_op==ABORT_OP)begin reason_q<=1;state<=WAIT_DONE;end
                    else if(state==STREAM&&msg_accepted&&msg_op==BYTE_OP)begin
                        if(final_index)begin last_byte<=msg_data;state<=HELD;end
                        else pos<=pos+1'b1;
                    end else if(state==HELD&&msg_accepted&&msg_op==COMMIT_OP)state<=WAIT_DONE;
                end
                RESULT:if(msg_accepted&&msg_op==ACK_OP)state<=IDLE;
                default:begin end
            endcase
        end
    end
endmodule
