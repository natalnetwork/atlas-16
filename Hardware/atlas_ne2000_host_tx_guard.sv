// MIT — synchronous local host TX transport fence, controlled peer interface.
// No HPS/ETH0/guest MMIO. Peer must expose authoritative pending identity
// and accepted-edge cancellation, independent of host completion; drained
// must cover reservation, copy, response, pending ticket and snapshot.
// A revoked or failed capture never invents a completion. Supervisor must
// arrange explicit local cancellation or coordinated reset before reopening.
module atlas_ne2000_host_tx_guard(
    input logic clk,rst,session_active,session_match,
    input logic [63:0] active_session,
    input logic msg_valid,
    input logic [1:0] msg_op, // 0 read indexed byte, 1 release snapshot, 2 complete
    input logic [63:0] msg_session,msg_ticket,
    input logic [15:0] msg_index,
    input logic msg_ok,
    output logic msg_ready,msg_accepted,msg_rejected,
    output logic descriptor_valid,
    output logic [63:0] descriptor_session,descriptor_ticket,
    output logic [15:0] descriptor_length,
    output logic byte_valid,
    input logic byte_ready,
    output logic [63:0] byte_session,byte_ticket,
    output logic [15:0] byte_index,
    output logic [7:0] byte_data,
    output logic fault,drained,
    input logic peer_pending,peer_cancel,peer_drained,
    input logic [63:0] peer_ticket,
    input logic peer_result_valid,
    input logic [63:0] peer_result_ticket,
    input logic [15:0] peer_length,
    input logic [1:0] peer_result,
    output logic peer_result_ready,
    output logic peer_read_req,
    output logic [15:0] peer_read_index,
    input logic peer_read_ready,peer_read_valid,peer_read_error,
    input logic [7:0] peer_read_byte,
    output logic peer_complete_valid,peer_complete_ok,
    output logic [63:0] peer_complete_ticket,
    input logic peer_complete_ready,peer_complete_accepted
);
    localparam [2:0] IDLE=0,READ=1,WAIT_BYTE=2,HELD_BYTE=3,
                     RELEASE=4,COMPLETE=5,FAULT=6,DRAIN=7;
    logic [2:0] state;
    logic [63:0] session_q,ticket_q;
    logic [15:0] length_q,pos;
    logic [7:0] held;
    wire peer_owned=peer_pending&&!peer_cancel&&peer_ticket==ticket_q;
    wire snapshot_owned=peer_owned&&peer_result_valid&&peer_result_ticket==ticket_q;
    wire current=!rst&&session_active&&active_session==session_q&&peer_owned;
    wire matching=session_match&&msg_session==session_q&&msg_ticket==ticket_q;
    wire capture_state=state==READ||state==WAIT_BYTE||state==HELD_BYTE||state==RELEASE;
    assign drained=!rst&&state==IDLE&&peer_drained;
    assign descriptor_valid=current&&capture_state&&snapshot_owned;
    assign descriptor_session=descriptor_valid?session_q:64'b0;
    assign descriptor_ticket=descriptor_valid?ticket_q:64'b0;
    assign descriptor_length=descriptor_valid?length_q:16'b0;
    assign byte_valid=current&&state==HELD_BYTE&&snapshot_owned;
    assign byte_session=byte_valid?session_q:64'b0;
    assign byte_ticket=byte_valid?ticket_q:64'b0;
    assign byte_index=byte_valid?pos:16'b0;
    assign byte_data=byte_valid?held:8'b0;
    assign fault=current&&state==FAULT;

    always_comb begin
        msg_ready=0;msg_accepted=0;msg_rejected=0;
        peer_read_req=0;peer_read_index=0;peer_result_ready=0;
        peer_complete_valid=0;peer_complete_ticket=0;peer_complete_ok=0;
        if(!rst)begin
            // Discard only the old owned snapshot, never a new ticket.
            // Release of a snapshot is NOT completion of guest TX.
            if(state!=IDLE&&(!current||state==DRAIN||state==FAULT)&&snapshot_owned)
                peer_result_ready=1;
            if(session_active&&msg_valid&&!peer_cancel)begin
                if(!current||!matching)begin msg_ready=1;msg_rejected=1;end
                else if(state==READ&&msg_op==0&&msg_index==pos&&snapshot_owned)begin
                    peer_read_req=1;peer_read_index=pos;
                    msg_ready=peer_read_ready;msg_accepted=peer_read_ready;
                end else if(state==RELEASE&&msg_op==1&&snapshot_owned)begin
                    peer_result_ready=1;msg_ready=1;msg_accepted=1;
                end else if(state==COMPLETE&&msg_op==2)begin
                    peer_complete_valid=1;peer_complete_ticket=ticket_q;peer_complete_ok=msg_ok;
                    msg_ready=peer_complete_ready;msg_accepted=peer_complete_accepted;
                    msg_rejected=peer_complete_ready&&!peer_complete_accepted;
                end else begin msg_ready=1;msg_rejected=1;end
            end
        end
    end
    always_ff @(posedge clk)begin
        if(rst)begin state<=IDLE;session_q<=0;ticket_q<=0;length_q<=0;pos<=0;held<=0;end
        else if(state==IDLE)begin
            if(session_active&&peer_pending&&!peer_cancel&&peer_result_valid)begin
                session_q<=active_session;ticket_q<=peer_ticket;length_q<=peer_length;pos<=0;
                if(peer_ticket!=0&&peer_result_ticket==peer_ticket&&peer_result==1&&peer_length>=60&&peer_length<=1514)state<=READ;
                else state<=FAULT;
            end
        end else if(peer_drained)state<=IDLE;
        else if(!current)state<=DRAIN;
        else case(state)
            READ:if(!snapshot_owned)state<=FAULT;
                 else if(msg_accepted)state<=WAIT_BYTE;
            WAIT_BYTE:if(!snapshot_owned)state<=FAULT;
                      else if(peer_read_valid)begin
                          if(peer_read_error)state<=FAULT;
                          else begin held<=peer_read_byte;state<=HELD_BYTE;end
                      end
            HELD_BYTE:if(!snapshot_owned)state<=FAULT;
                      else if(byte_valid&&byte_ready)begin
                          if(pos==length_q-16'd1)state<=RELEASE;
                          else begin pos<=pos+1'b1;state<=READ;end
                      end
            RELEASE:if(!snapshot_owned)state<=FAULT;
                    else if(msg_accepted)state<=COMPLETE;
            COMPLETE:if(msg_accepted)state<=IDLE;
                     else if(peer_complete_valid&&msg_rejected)state<=FAULT;
            default:begin end // FAULT and DRAIN wait for actual cancellation/drain
        endcase
    end
endmodule
