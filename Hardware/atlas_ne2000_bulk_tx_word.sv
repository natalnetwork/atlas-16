// MIT — optional same-clock TX word extraction above the actual
// immutable TX guard. Only one 32-bit accumulator, no packet RAM.
// Ordinary host request/reader identities are separate; trusted
// active authority and actual host_pending/ticket are required.
module atlas_ne2000_bulk_tx_word(
    input logic clk,rst,active,ingress_fence,service_authorized,
    input logic [63:0] boot_lifetime,lease_token,authorized_session,
    input logic word_req_valid,
    input logic [1:0] word_req_op, // 0 next word, 1 release, 2 complete
    input logic [63:0] word_req_lifetime,word_req_lease,word_req_session,word_req_ticket,
    input logic [8:0] word_req_index,
    input logic word_req_ok,
    output logic word_req_ready,word_req_accepted,word_req_rejected,word_req_denied,
    input logic [63:0] word_rsp_lifetime,word_rsp_lease,word_rsp_session,
    input logic word_ready,
    output logic word_descriptor_valid,word_valid,word_fault,word_release_ready,word_complete_ready,
    output logic [63:0] word_descriptor_ticket,word_ticket,
    output logic [10:0] word_descriptor_length,
    output logic [8:0] word_index,
    output logic [31:0] word_data,
    output logic [3:0] word_be,
    output logic word_last,word_drained,
    // Existing actual guarded TX envelope.
    output logic tx_req_valid,
    output logic [1:0] tx_req_op,
    output logic [63:0] tx_req_lifetime,tx_req_lease,tx_req_session,tx_req_ticket,
    output logic [15:0] tx_req_index,
    output logic tx_req_ok,
    input logic tx_req_ready,tx_req_accepted,tx_req_rejected,tx_req_denied,
    output logic [63:0] tx_rsp_lifetime,tx_rsp_lease,tx_rsp_session,
    input logic tx_descriptor_valid,tx_byte_valid,tx_fault,
    input logic [63:0] tx_descriptor_session,tx_descriptor_ticket,tx_byte_session,tx_byte_ticket,
    input logic [15:0] tx_descriptor_length,tx_byte_index,
    input logic [7:0] tx_byte_data,
    output logic tx_byte_ready,
    // Trusted current owner (not an ordinary host operation).
    input logic host_pending,
    input logic [63:0] host_ticket
);
    localparam [2:0] IDLE=0,READY=1,READ_REQUEST=2,READ_REPLY=3,
                     WORD_HELD=4,RELEASE_READY=5,COMPLETE_READY=6,FAULT=7;
    logic [2:0] state;
    logic [63:0] life_q,lease_q,session_q,ticket_q;
    logic [10:0] length_q,pos;
    logic [31:0] packed_q;
    wire authority=!rst&&active&&!ingress_fence&&service_authorized&&
                   boot_lifetime!=0&&lease_token!=0&&authorized_session!=0;
    wire bound_same=boot_lifetime==life_q&&lease_token==lease_q&&authorized_session==session_q;
    wire current=authority&&bound_same&&host_pending&&host_ticket==ticket_q&&state!=IDLE;
    wire snapshot=current&&tx_descriptor_valid&&tx_descriptor_session==session_q&&
                   tx_descriptor_ticket==ticket_q&&tx_descriptor_length=={5'b0,length_q};
    wire req_exact=word_req_lifetime==life_q&&word_req_lease==lease_q&&word_req_session==session_q;
    wire rsp_exact=word_rsp_lifetime==life_q&&word_rsp_lease==lease_q&&word_rsp_session==session_q;
    wire reader=current&&rsp_exact;
    wire final_byte=pos==length_q-11'd1;
    wire [3:0] final_mask=pos[1:0]==0?4'b0001:pos[1:0]==1?4'b0011:pos[1:0]==2?4'b0111:4'b1111;
    wire matching_byte=tx_byte_valid&&tx_byte_session==session_q&&tx_byte_ticket==ticket_q&&tx_byte_index=={5'b0,pos};
    wire request_allowed=current&&req_exact&&word_req_valid&&!tx_fault;
    wire matching_request=word_req_ticket==ticket_q;
    wire request_state=(state==READY&&snapshot)||state==RELEASE_READY||state==COMPLETE_READY;
    wire read_offer=request_allowed&&matching_request&&state==READY&&snapshot&&
                    word_req_op==0&&word_req_index==pos[10:2]&&!word_req_ok;
    // RELEASE_READY is registered proof that every actual byte and
    // external word was consumed. COMPLETE_READY is registered proof
    // of actual RELEASE. Do not feed peer snapshot visibility into
    // these actual offer cones: completion itself hides that snapshot.
    // The existing guard rechecks its actual owner/ticket on the edge.
    wire release_offer=request_allowed&&matching_request&&state==RELEASE_READY&&
                       word_req_op==1&&word_req_index==0&&!word_req_ok;
    wire complete_offer=request_allowed&&matching_request&&state==COMPLETE_READY&&
                        word_req_op==2&&word_req_index==0;
    // Forward RELEASE/COMPLETE exactly on an actual guard verdict.
    // These are not locally acknowledged or retried operations.
    assign word_req_ready=request_allowed&&request_state&&
                          (!(release_offer||complete_offer)||tx_req_ready);
    assign word_req_accepted=word_req_ready&&(read_offer||
                             ((release_offer||complete_offer)&&tx_req_accepted));
    assign word_req_rejected=word_req_ready&&!word_req_accepted;
    assign word_req_denied=word_req_valid&&(!current||!req_exact);
    assign word_descriptor_valid=reader&&snapshot&&state!=COMPLETE_READY&&state!=FAULT&&!tx_fault;
    assign word_descriptor_ticket=word_descriptor_valid?ticket_q:64'b0;
    assign word_descriptor_length=word_descriptor_valid?length_q:11'b0;
    assign word_valid=reader&&snapshot&&state==WORD_HELD&&!tx_fault;
    assign word_ticket=word_valid?ticket_q:64'b0;
    assign word_index=word_valid?pos[10:2]:9'b0;
    assign word_data=word_valid?packed_q:32'b0;
    assign word_be=word_valid?final_mask:4'b0;
    assign word_last=word_valid&&final_byte;
    assign word_fault=reader&&(state==FAULT||tx_fault);
    assign word_release_ready=reader&&snapshot&&state==RELEASE_READY&&!tx_fault;
    assign word_complete_ready=reader&&state==COMPLETE_READY&&!tx_descriptor_valid&&!tx_fault;
    assign word_drained=!rst&&state==IDLE; // private only; not actual NIC drain
    assign tx_rsp_lifetime=boot_lifetime;
    assign tx_rsp_lease=lease_token;
    assign tx_rsp_session=authorized_session;
    // READ_REQUEST was entered only from the verified descriptor or
    // matching actual byte. The downstream guard independently checks
    // the immutable snapshot; the offer must not feed back its visibility.
    wire inner_read=current&&state==READ_REQUEST&&!tx_fault;
    assign tx_req_valid=inner_read||release_offer||complete_offer;
    assign tx_req_op=release_offer?2'd1:complete_offer?2'd2:2'd0;
    assign tx_req_lifetime=life_q;
    assign tx_req_lease=lease_q;
    assign tx_req_session=session_q;
    assign tx_req_ticket=ticket_q;
    assign tx_req_index=inner_read?{5'b0,pos}:16'b0;
    assign tx_req_ok=complete_offer&&word_req_ok;
    assign tx_byte_ready=current&&snapshot&&state==READ_REPLY&&matching_byte&&!tx_fault;

    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;life_q<=0;lease_q<=0;session_q<=0;ticket_q<=0;length_q<=0;pos<=0;packed_q<=0;
        end else if(state!=IDLE&&!current)begin
            // Synchronous private discard is NOT permission to retire
            // the actual held TX owner. Supervisor/guard handles that.
            state<=IDLE;life_q<=0;lease_q<=0;session_q<=0;ticket_q<=0;length_q<=0;pos<=0;packed_q<=0;
        end else if(state==IDLE)begin
            if(authority&&host_pending&&tx_descriptor_valid&&tx_descriptor_session==authorized_session&&
               tx_descriptor_ticket==host_ticket&&host_ticket!=0)begin
                life_q<=boot_lifetime;lease_q<=lease_token;session_q<=authorized_session;ticket_q<=host_ticket;
                length_q<=tx_descriptor_length[10:0];pos<=0;packed_q<=0;
                if(tx_descriptor_length>=60&&tx_descriptor_length<=1514&&!tx_fault)state<=READY;
                else state<=FAULT;
            end
        end else if(state==RELEASE_READY&&release_offer&&tx_req_accepted)begin
            state<=COMPLETE_READY;
        end else if(state==COMPLETE_READY&&complete_offer&&tx_req_accepted)begin
            state<=IDLE;
        end else if(tx_fault||(state!=COMPLETE_READY&&state!=FAULT&&!snapshot))begin
            state<=FAULT;packed_q<=0;
        end else case(state)
            READY:if(read_offer&&word_req_accepted)begin packed_q<=0;state<=READ_REQUEST;end
            READ_REQUEST:if(tx_req_accepted)state<=READ_REPLY;
                else if(tx_req_rejected||tx_req_denied)state<=FAULT;
            READ_REPLY:if(tx_byte_valid)begin
                if(matching_byte)begin
                    packed_q[{pos[1:0],3'b0}+:8]<=tx_byte_data;
                    if(final_byte||pos[1:0]==3)state<=WORD_HELD;
                    else begin pos<=pos+1'b1;state<=READ_REQUEST;end
                end else begin state<=FAULT;packed_q<=0;end
            end
            WORD_HELD:if(word_valid&&word_ready)begin
                packed_q<=0;
                if(final_byte)state<=RELEASE_READY;
                else begin pos<=pos+1'b1;state<=READY;end
            end
            RELEASE_READY:if(release_offer&&(tx_req_rejected||tx_req_denied))state<=FAULT;
            COMPLETE_READY:if(complete_offer&&(tx_req_rejected||tx_req_denied))state<=FAULT;
            default:begin end // actual owner remains for separate trusted drain
        endcase
    end
endmodule
