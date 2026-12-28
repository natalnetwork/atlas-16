// MIT — one synchronous local NE2000 transport slot; not a CDC or MMIO bus.
module atlas_ne2000_host_envelope(
    input logic clk,rst,active,open,
    input logic [63:0] epoch,next_epoch,
    input logic req_valid,
    output logic req_ready,
    input logic [2:0] req_lane,
    input logic [63:0] req_session,req_token,
    input logic [3:0] req_op,
    input logic [15:0] req_index,
    input logic [31:0] req_data,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic rsp_accepted,fault,drained,
    output logic [2:0] rsp_lane,
    output logic [63:0] rsp_session,rsp_token,
    output logic [3:0] rsp_op,
    output logic [15:0] rsp_index,
    output logic [31:0] rsp_data,
    output logic [1:0] rsp_result,
    output logic [4:0] p_valid,
    input logic [4:0] p_ready,p_rvalid,
    output logic [4:0] p_rready,
    input logic [4:0] p_ok,
    output logic [319:0] p_session,p_token,
    input logic [319:0] p_rs,p_rt,
    output logic [14:0] p_op,
    input logic [14:0] p_ro,
    output logic [79:0] p_index,
    output logic [159:0] p_data,
    input logic [159:0] p_rd,
    input logic [1:0] result_valid,
    input logic [127:0] result_session,result_token,
    input logic [3:0] result_code
);
    localparam [2:0] IDLE=0,OFFER=1,WAIT=2,RESPONSE=3,FAULT=4;
    logic [2:0] state,lane_q;
    logic [63:0] installed,session_q,token_q;
    logic [3:0] op_q;
    logic [15:0] index_q;
    logic [31:0] data_q,response_q;
    logic [1:0] result_q;
    logic ok_q,fault_q;
    wire live=!rst&&active&&installed!=0&&epoch==installed;
    assign req_ready=live&&state==IDLE&&!fault_q;
    assign drained=!rst&&state==IDLE&&!fault_q;
    assign fault=live&&fault_q;
    assign rsp_valid=live&&state==RESPONSE;
    assign rsp_accepted=rsp_valid&&ok_q;
    assign rsp_lane=rsp_valid?lane_q:3'b0;
    assign rsp_session=rsp_valid?session_q:64'b0;
    assign rsp_token=rsp_valid?token_q:64'b0;
    assign rsp_op=rsp_valid?op_q:4'b0;
    assign rsp_index=rsp_valid?index_q:16'b0;
    assign rsp_data=rsp_valid?response_q:32'b0;
    assign rsp_result=rsp_valid?result_q:2'b0;
    // Only the selected lane is enabled. Inactive payload outputs zero.
    genvar i;
    generate for(i=0;i<5;i=i+1)begin:lanes
        assign p_valid[i]=live&&state==OFFER&&lane_q==3'(i);
        assign p_rready[i]=live&&state==WAIT&&lane_q==3'(i);
        assign p_session[i*64+:64]=p_valid[i]?session_q:64'b0;
        assign p_token[i*64+:64]=p_valid[i]?token_q:64'b0;
        assign p_op[i*3+:3]=p_valid[i]?op_q[2:0]:3'b0;
        assign p_index[i*16+:16]=p_valid[i]?index_q:16'b0;
        assign p_data[i*32+:32]=p_valid[i]?data_q:32'b0;
    end endgenerate
    wire legal_key=req_session==installed&&req_token!=0;
    logic [1:0] lookup;
    always_comb begin
        lookup=0;
        for(integer j=0;j<2;j=j+1)begin
            if(req_lane==3'(j)&&result_valid[j]&&result_session[j*64+:64]==req_session&&
                result_token[j*64+:64]==req_token)lookup=result_code[j*2+:2];
        end
    end
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=IDLE;installed<=0;lane_q<=0;session_q<=0;token_q<=0;
            op_q<=0;index_q<=0;data_q<=0;response_q<=0;result_q<=0;ok_q<=0;fault_q<=0;
        end else if(open&&drained&&!active&&next_epoch!=0)begin
            installed<=next_epoch;
        end else if(!live)begin
            state<=IDLE;ok_q<=0;fault_q<=0;response_q<=0;result_q<=0;
        end else begin
            if(req_valid&&req_ready)begin
                lane_q<=req_lane;session_q<=req_session;token_q<=req_token;
                op_q<=req_op;index_q<=req_index;data_q<=req_data;
                ok_q<=0;response_q<=0;result_q<=0;state<=RESPONSE;
                if(legal_key&&req_lane<5&&req_op<8)state<=OFFER;
                else if(legal_key&&req_op==8&&lookup!=0)begin
                    ok_q<=1;result_q<=lookup;
                end
            end
            if(|(p_valid&p_ready))state<=WAIT;
            for(integer j=0;j<5;j=j+1)begin
                if(p_rready[j]&&p_rvalid[j])begin
                    state<=RESPONSE;
                    if(p_rs[j*64+:64]==session_q&&p_rt[j*64+:64]==token_q&&
                       p_ro[j*3+:3]==op_q[2:0])begin
                        ok_q<=p_ok[j];
                        response_q<=p_ok[j]&&j>=2&&op_q==1?p_rd[j*32+:32]:32'b0;
                    end else begin
                        ok_q<=0;response_q<=0;fault_q<=1;
                    end
                end
            end
            if(rsp_valid&&rsp_ready)state<=fault_q?FAULT:IDLE;
        end
    end
endmodule
