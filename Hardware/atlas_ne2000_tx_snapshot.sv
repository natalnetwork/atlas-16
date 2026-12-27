// MIT — local TX snapshot helper. Trusted scheduler supplies one descriptor,
// acquires existing exclusive SRAM lease, and retains private bytes until
// consumer releases result. This module has no guest TX command, token,
// physical transport, completion register or host memory interface.
module atlas_ne2000_tx_snapshot(
    input logic clk,rst,start_valid,cancel_pending,
    output logic start_ready,
    input logic [7:0] start_tpsr,
    input logic [15:0] start_tbcr,
    // Actual ring geometry, stable once exclusive ownership granted.
    input logic [7:0] pstart,pstop,bnry,curr,
    output logic frame_begin_valid,frame_end_valid,
    input logic frame_begin_ready,frame_end_ready,frame_owned,
    output logic frame_req_valid,frame_req_write,
    output logic [15:0] frame_addr,
    output logic [7:0] frame_wdata,
    input logic frame_req_ready,frame_rsp_valid,frame_rsp_error,
    input logic [7:0] frame_rdata,
    output logic frame_rsp_ready,
    output logic result_valid,
    input logic result_ready,
    // 0 invalid geometry/descriptor, 1 snapshot, 2 canceled before claim,
    // 3 internal read/ownership error. No payload exposed except success.
    output logic [1:0] result,
    output logic [15:0] frame_len,
    input logic read_req,
    input logic [15:0] read_index,
    output logic read_ready,read_valid,read_error,
    output logic [7:0] read_byte
);
    localparam IDLE=3'd0,CLAIM=3'd1,PLAN=3'd2,READ_REQ=3'd3,
        READ_WAIT=3'd4,RELEASE_LEASE=3'd5,RESULT=3'd6;
    logic [2:0] state;
    logic [7:0] tpsr_q;
    logic [15:0] tbcr_q,base_q;
    logic [10:0] length_q,index;
    logic [1:0] result_q;
    wire plan_valid;
    wire [15:0] plan_addr,plan_len;
    atlas_ne2000_tx_plan planner(.pstart(pstart),.pstop(pstop),.bnry(bnry),.curr(curr),
        .tpsr(tpsr_q),.tbcr(tbcr_q),.valid(plan_valid),.start_addr(plan_addr),.frame_len(plan_len));

    // One byte write per successful response; no array reset. Private
    // synchronous indexed reader is inaccessible during construction.
    logic [7:0] payload [0:1513];
    logic [7:0] ram_byte;
    assign start_ready=!rst&&state==IDLE;
    assign frame_begin_valid=!rst&&state==CLAIM&&!cancel_pending;
    assign frame_end_valid=!rst&&state==RELEASE_LEASE&&frame_owned;
    assign frame_req_valid=!rst&&state==READ_REQ&&frame_owned;
    assign frame_req_write=1'b0;
    assign frame_wdata=8'b0;
    assign frame_addr=base_q+{5'b0,index};
    assign frame_rsp_ready=!rst&&state==READ_WAIT&&frame_owned;
    wire write_fire=frame_rsp_valid&&frame_rsp_ready&&!frame_rsp_error;
    assign result_valid=!rst&&state==RESULT;
    assign result=result_valid?result_q:2'd0;
    assign frame_len=result_valid&&result_q==1?{5'b0,length_q}:16'd0;
    assign read_ready=result_valid&&result_q==1&&!result_ready;
    wire read_fire=read_ready&&read_req;
    wire read_in_range=read_index<frame_len;
    assign read_byte=read_valid&&!read_error?ram_byte:8'b0;

    always_ff @(posedge clk)begin
        if(write_fire)payload[index]<=frame_rdata;
        if(read_fire&&read_in_range)ram_byte<=payload[read_index[10:0]];
    end
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;tpsr_q<=0;tbcr_q<=0;base_q<=0;length_q<=0;index<=0;
            result_q<=0;read_valid<=0;read_error<=0;
        end else begin
            read_valid<=read_fire;read_error<=read_fire&&!read_in_range;
            case(state)
                IDLE:if(start_valid&&start_ready)begin
                    tpsr_q<=start_tpsr;tbcr_q<=start_tbcr;
                    index<=0;length_q<=0;result_q<=0;state<=CLAIM;
                end
                CLAIM:if(cancel_pending)begin result_q<=2;state<=RESULT;end
                else if(frame_begin_valid&&frame_begin_ready)state<=PLAN;
                PLAN:if(!frame_owned)begin result_q<=3;state<=RESULT;end
                else if(!plan_valid)begin result_q<=0;state<=RELEASE_LEASE;end
                else begin
                    base_q<=plan_addr;length_q<=plan_len[10:0];index<=0;
                    state<=READ_REQ;
                end
                READ_REQ:if(frame_req_valid&&frame_req_ready)state<=READ_WAIT;
                READ_WAIT:if(frame_rsp_valid&&frame_rsp_ready)begin
                    if(frame_rsp_error)begin result_q<=3;state<=RELEASE_LEASE;end
                    else if(index==length_q-11'd1)begin result_q<=1;state<=RELEASE_LEASE;end
                    else begin index<=index+11'd1;state<=READ_REQ;end
                end
                RELEASE_LEASE:if(frame_end_valid&&frame_end_ready)state<=RESULT;
                RESULT:if(result_ready)state<=IDLE;
                default:state<=IDLE;
            endcase
        end
    end
endmodule
