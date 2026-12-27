// MIT — private RX ring writer; consumes a complete staged L2 frame,
// claims exclusive NIC SRAM, plans against leased ring configuration,
// issues one byte write at a time and publishes one commit descriptor.
// Does not itself modify CPU-visible registers or ISR; the future
// trusted commit consumer must atomically update them before release.
// All peers share synchronous reset. Already written free-ring bytes
// are retained on error/reset but never committed by this module.
module atlas_ne2000_rx_writer #(parameter ENABLE_FAULT=0)(
    input logic clk,rst,
    // Only the trusted source scheduler may suppress malformed status
    // for intentional abort/idle-timeout; stable with the stage result.
    input logic suppress_fault,
    output logic fault_valid,
    output logic [1:0] fault_kind,
    input logic fault_ready,
    input logic stage_valid,
    output logic stage_ready,
    input logic [1:0] stage_result,
    input logic [15:0] stage_len,
    input logic [7:0] stage_status,
    input logic [31:0] stage_fcs,
    output logic stage_read_req,
    output logic [15:0] stage_read_index,
    input logic stage_read_ready,stage_read_valid,stage_read_error,
    input logic [7:0] stage_read_byte,
    // These values come from the exclusive owner, sampled after claim.
    input logic [7:0] pstart,pstop,bnry,curr,
    input logic filter_unchanged,cancel_pending,
    output logic frame_begin_valid,frame_end_valid,
    input logic frame_begin_ready,frame_end_ready,frame_owned,
    output logic frame_req_valid,frame_req_write,
    output logic [15:0] frame_addr,
    output logic [7:0] frame_wdata,
    input logic frame_req_ready,frame_rsp_valid,frame_rsp_error,
    output logic frame_rsp_ready,
    output logic commit_valid,
    input logic commit_ready,
    output logic [7:0] commit_next_page,commit_status,
    output logic [15:0] commit_count,
    output logic done_valid,
    input logic done_ready,
    // 0 malformed, 1 filtered, 2 invalid geometry, 3 overflow,
    // 4 stale filter, 5 canceled before claim, 6 I/O error, 7 commit.
    output logic [2:0] done_result
);
    localparam IDLE=4'd0,CLAIM=4'd1,PLAN=4'd2,SELECT_BYTE=4'd3,
        READ_REQ=4'd4,READ_WAIT=4'd5,WRITE_REQ=4'd6,WRITE_WAIT=4'd7,
        COMMIT=4'd8,RELEASE_LEASE=4'd9,FINISH=4'd10,DONE=4'd11,FAULT=4'd12;
    logic [3:0] state;
    wire [1:0] plan_result;
    wire [7:0] plan_next;
    wire [15:0] plan_count,plan_start,plan_first,plan_second;
    atlas_ne2000_rx_plan plan(.pstart(pstart),.pstop(pstop),.bnry(bnry),.curr(curr),
        .frame_len(stage_len),.result(plan_result),.next_page(plan_next),.count(plan_count),
        .start_addr(plan_start),.first_len(plan_first),.second_len(plan_second));
    logic [7:0] status_q,next_q,byte_q;
    logic [31:0] fcs_q;
    logic [15:0] length_q,count_q,first_q,second_q,addr_q,wrap_addr,pos;
    wire [15:0] total=count_q+16'd4; // header + frame + four FCS bytes
    wire [15:0] after_pos=pos+16'd1;
    wire [15:0] fcs_index=pos-count_q;
    assign frame_begin_valid=!rst&&state==CLAIM&&!cancel_pending;
    assign frame_end_valid=!rst&&state==RELEASE_LEASE&&frame_owned;
    assign frame_req_valid=!rst&&state==WRITE_REQ&&frame_owned;
    assign frame_req_write=1'b1;
    assign frame_addr=addr_q;
    assign frame_wdata=byte_q;
    assign frame_rsp_ready=!rst&&state==WRITE_WAIT&&frame_owned;
    assign stage_read_req=!rst&&state==READ_REQ&&frame_owned;
    assign stage_read_index=pos-16'd4;
    assign commit_valid=!rst&&state==COMMIT&&frame_owned;
    assign commit_next_page=commit_valid?next_q:8'd0;
    assign commit_status=commit_valid?status_q:8'd0;
    assign commit_count=commit_valid?count_q:16'd0;
    assign fault_valid=ENABLE_FAULT&&!rst&&state==FAULT&&frame_owned;
    assign fault_kind=fault_valid?(done_result==3?2'd2:2'd1):2'd0;
    assign stage_ready=!rst&&state==FINISH;
    assign done_valid=!rst&&state==DONE;

    always_ff @(posedge clk) begin
        if(rst)begin
            state<=IDLE;done_result<=0;status_q<=0;next_q<=0;byte_q<=0;
            fcs_q<=0;length_q<=0;count_q<=0;first_q<=0;second_q<=0;
            addr_q<=0;wrap_addr<=0;pos<=0;
        end else begin
            case(state)
                IDLE:if(stage_valid)begin
                    done_result<=0;
                    if(ENABLE_FAULT)begin
                        if(stage_result==0&&suppress_fault)state<=FINISH;
                        else state<=CLAIM;
                    end else case(stage_result)
                        2:state<=CLAIM;
                        1:begin done_result<=1;state<=FINISH;end
                        default:state<=FINISH;
                    endcase
                end
                CLAIM:if(cancel_pending)begin done_result<=5;state<=FINISH;end
                else if(frame_begin_valid&&frame_begin_ready)state<=PLAN;
                PLAN:begin
                    // No register or byte-store effect until the lease has
                    // frozen geometry and the scheduler checks filter identity.
                    if(!frame_owned)begin done_result<=6;state<=FINISH;end
                    // In fault mode, all non-suppressed outcomes sample
                    // actual ring geometry first. Malformed input precedes
                    // filtering; a rejected filter snapshot is never revived.
                    else if(ENABLE_FAULT&&plan_result==0)begin done_result<=2;state<=RELEASE_LEASE;end
                    else if(ENABLE_FAULT&&stage_result==0)begin done_result<=0;state<=FAULT;end
                    else if(!filter_unchanged)begin done_result<=4;state<=RELEASE_LEASE;end
                    else if(ENABLE_FAULT&&stage_result==1)begin done_result<=1;state<=RELEASE_LEASE;end
                    else if(stage_result!=2||(stage_status!=8'h01&&stage_status!=8'h21))begin
                        done_result<=ENABLE_FAULT?3'd6:3'd0;state<=RELEASE_LEASE;
                    end else case(plan_result)
                        0:begin done_result<=2;state<=RELEASE_LEASE;end
                        1:begin done_result<=ENABLE_FAULT?3'd6:3'd0;state<=RELEASE_LEASE;end
                        2:begin done_result<=3;state<=ENABLE_FAULT?FAULT:RELEASE_LEASE;end
                        3:begin
                            status_q<=stage_status;next_q<=plan_next;count_q<=plan_count;
                            length_q<=stage_len;fcs_q<=stage_fcs;first_q<=plan_first;
                            second_q<=plan_second;addr_q<=plan_start;wrap_addr<={pstart,8'b0};
                            pos<=0;state<=SELECT_BYTE;
                        end
                    endcase
                end
                SELECT_BYTE:begin
                    case(pos)
                        0:begin byte_q<=status_q;state<=WRITE_REQ;end
                        1:begin byte_q<=next_q;state<=WRITE_REQ;end
                        2:begin byte_q<=count_q[7:0];state<=WRITE_REQ;end
                        3:begin byte_q<=count_q[15:8];state<=WRITE_REQ;end
                        default:begin
                            if(pos<length_q+16'd4)state<=READ_REQ;
                            else begin
                                case(fcs_index)
                                    0:byte_q<=fcs_q[7:0];
                                    1:byte_q<=fcs_q[15:8];
                                    2:byte_q<=fcs_q[23:16];
                                    default:byte_q<=fcs_q[31:24];
                                endcase
                                state<=WRITE_REQ;
                            end
                        end
                    endcase
                end
                READ_REQ:if(stage_read_req&&stage_read_ready)state<=READ_WAIT;
                READ_WAIT:if(stage_read_valid)begin
                    if(stage_read_error)begin done_result<=6;state<=RELEASE_LEASE;end
                    else begin byte_q<=stage_read_byte;state<=WRITE_REQ;end
                end
                WRITE_REQ:if(frame_req_valid&&frame_req_ready)state<=WRITE_WAIT;
                WRITE_WAIT:if(frame_rsp_valid&&frame_rsp_ready)begin
                    if(frame_rsp_error)begin done_result<=6;state<=RELEASE_LEASE;end
                    else if(after_pos==total) state<=COMMIT;
                    else begin
                        pos<=after_pos;
                        addr_q<=after_pos==first_q&&second_q!=0?wrap_addr:addr_q+16'd1;
                        state<=SELECT_BYTE;
                    end
                end
                COMMIT:if(commit_valid&&commit_ready)begin
                    done_result<=7;state<=RELEASE_LEASE;
                end
                FAULT:if(fault_valid&&fault_ready)state<=RELEASE_LEASE;
                RELEASE_LEASE:if(frame_end_valid&&frame_end_ready)state<=FINISH;
                FINISH:if(stage_valid&&stage_ready)state<=DONE;
                DONE:if(done_ready)state<=IDLE;
                default:state<=IDLE;
            endcase
        end
    end
endmodule
