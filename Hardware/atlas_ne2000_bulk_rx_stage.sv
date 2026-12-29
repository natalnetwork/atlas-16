// MIT — optional local RX block snapshot; no NIC or external effect.
// All authority and identity fields are coherent in this source clock.
module atlas_ne2000_bulk_rx_stage(
    input logic clk,rst,ingress_fence,service_authorized,
    input logic [63:0] boot_lifetime,lease_token,authorized_session,
    input logic req_valid,
    input logic [2:0] req_op,
    input logic [63:0] req_frame_id,req_lifetime,req_lease,req_session,
    input logic [10:0] req_length,
    input logic [8:0] req_index,
    input logic [31:0] req_wdata,
    input logic [3:0] req_be,
    output logic req_ready,req_denied,
    input logic rsp_ready,
    input logic [63:0] rsp_lifetime,rsp_lease,rsp_session,
    output logic rsp_valid,rsp_error,
    output logic [31:0] rsp_rdata,
    output logic [1:0] stage_state,
    output logic [63:0] last_frame_id
);
    localparam [1:0] EMPTY=0,UPLOAD=1,SEALED=2;
    logic [63:0] ledger_lifetime,ledger_lease,ledger_session,frame_id;
    logic [10:0] length_q;
    logic [8:0] loaded;
    logic reply_q,error_q,read_reply_q;
    logic [31:0] data_q,memory_read_q;
    logic [31:0] memory[0:378]; // 1514 bytes rounded up to a word
    wire authority=!rst&&!ingress_fence&&service_authorized&&boot_lifetime!=0&&lease_token!=0&&authorized_session!=0;
    wire ledger_same=boot_lifetime==ledger_lifetime&&lease_token==ledger_lease&&authorized_session==ledger_session;
    wire eligible=authority&&ledger_same;
    wire req_exact=req_lifetime==boot_lifetime&&req_lease==lease_token&&req_session==authorized_session;
    wire rsp_exact=rsp_lifetime==boot_lifetime&&rsp_lease==lease_token&&rsp_session==authorized_session;
    assign req_ready=eligible&&req_exact&&!reply_q;
    assign req_denied=req_valid&&(!eligible||!req_exact);
    assign rsp_valid=eligible&&rsp_exact&&reply_q;
    assign rsp_error=rsp_valid&&error_q;
    assign rsp_rdata=rsp_valid?(read_reply_q?memory_read_q:data_q):32'b0;
    wire take=req_valid&&req_ready;
    wire [11:0] rounded={1'b0,length_q}+12'd3;
    wire [8:0] words=rounded[10:2];
    wire [3:0] last_be=length_q[1:0]==1?4'b0001:length_q[1:0]==2?4'b0011:length_q[1:0]==3?4'b0111:4'b1111;
    wire [3:0] expected_be=loaded+9'd1==words?last_be:4'hf;
    wire same_frame=stage_state!=EMPTY&&req_frame_id==frame_id;
    wire zero_args=req_length==0&&req_index==0&&req_wdata==0&&req_be==15;
    wire can_put=stage_state==UPLOAD&&same_frame&&req_length==0&&req_index==loaded&&loaded<words&&req_be==expected_be;
    wire can_read=stage_state==SEALED&&same_frame&&req_length==0&&req_wdata==0&&req_be==15&&req_index<words;
    wire [31:0] masked_data=req_wdata&{{8{req_be[3]}},{8{req_be[2]}},{8{req_be[1]}},{8{req_be[0]}}};
    wire [31:0] local_status={10'b0,loaded,length_q,stage_state};
    // Independent enabled, non-reset RAM read register and write port.
    // Response metadata selects the memory result only for a valid read.
    always_ff @(posedge clk)begin
        if(take&&req_op==1&&can_put)memory[req_index]<=masked_data;
        if(take&&req_op==3&&can_read)memory_read_q<=memory[req_index];
    end
    always_ff @(posedge clk)begin
        if(rst)begin
            ledger_lifetime<=0;ledger_lease<=0;ledger_session<=0;last_frame_id<=0;
            stage_state<=EMPTY;frame_id<=0;length_q<=0;loaded<=0;
            reply_q<=0;error_q<=0;data_q<=0;read_reply_q<=0;
        end else if(!eligible)begin
            stage_state<=EMPTY;frame_id<=0;length_q<=0;loaded<=0;
            reply_q<=0;error_q<=0;data_q<=0;read_reply_q<=0;
            if(authority&&!ledger_same)begin
                ledger_lifetime<=boot_lifetime;ledger_lease<=lease_token;ledger_session<=authorized_session;last_frame_id<=0;
            end
        end else begin
            if(rsp_valid&&rsp_ready)begin reply_q<=0;error_q<=0;data_q<=0;read_reply_q<=0;end
            if(take)begin
                reply_q<=1;error_q<=1;data_q<=0;read_reply_q<=0;
                case(req_op)
                  0:if(stage_state==EMPTY&&req_frame_id!=0&&req_frame_id>last_frame_id&&
                        req_length>=60&&req_length<=1514&&req_index==0&&req_wdata==0&&req_be==15)begin
                        frame_id<=req_frame_id;last_frame_id<=req_frame_id;length_q<=req_length;
                        loaded<=0;stage_state<=UPLOAD;error_q<=0;
                    end
                  1:if(can_put)begin loaded<=loaded+9'd1;error_q<=0;end
                  2:if(stage_state==UPLOAD&&same_frame&&zero_args&&loaded==words)begin
                        stage_state<=SEALED;error_q<=0;
                    end
                  3:if(can_read)begin read_reply_q<=1;error_q<=0;end
                  4:if(same_frame&&zero_args)begin stage_state<=EMPTY;frame_id<=0;length_q<=0;loaded<=0;error_q<=0;end
                  5:if(zero_args&&(same_frame||(stage_state==EMPTY&&req_frame_id==0)))begin data_q<=local_status;error_q<=0;end
                  default:begin end
                endcase
            end
        end
    end
endmodule
