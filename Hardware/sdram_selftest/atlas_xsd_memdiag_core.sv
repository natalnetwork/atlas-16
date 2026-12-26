// Destructive-scratch diagnostic of volatile XSD SDRAM only.
// Walk every word-address bit, exercise boundary read bursts and each
// data bit with both polarities. Not an exhaustive 128-MiB memory scan.
// Repeats until reset or first mismatch; records exact failing word.
module atlas_xsd_memdiag_core (
    input logic clk,rst,backend_fault,
    output logic req_valid,
    input logic req_ready,
    output logic [25:0] req_addr,
    output logic req_write,
    output logic [15:0] req_wdata,
    output logic [5:0] req_len,
    input logic rsp_valid,
    output logic rsp_ready,
    input logic [15:0] rsp_data,
    input logic rsp_error,rsp_last,
    output logic [15:0] pass_count,
    output logic passed,failed,
    output logic [1:0] fail_stage,
    output logic [25:0] failed_addr,
    output logic [15:0] expected_data,actual_data
);
    typedef enum logic [3:0] {AW_REQ,AW_RSP,AR_REQ,AR_RSP,WW_REQ,WW_RSP,
        WR_REQ,WR_RSP,DW_REQ,DW_RSP,DR_REQ,DR_RSP,STOP} state_t;
    state_t state;
    logic [6:0] index;
    logic [4:0] beat;
    logic invert;
    function automatic [25:0] alias_addr(input [6:0] i);
        if(i==0) alias_addr=0;
        else if(i==27) alias_addr=26'h3ffffff;
        else alias_addr=26'd1 << (i-7'd1);
    endfunction
    function automatic [25:0] window_base(input [1:0] group);
        case(group)
            0: window_base=26'h00003f8; // cross row
            1: window_base=26'h07ffff8; // cross bank
            2: window_base=26'h1fffff8; // cross chip
            default: window_base=26'h3ffffe0; // highest words
        endcase
    endfunction
    function automatic [15:0] alias_value(input [6:0] i,input logic inv);
        alias_value=(16'ha5a0^{9'd0,i})^{16{inv}};
    endfunction
    function automatic [15:0] window_value(input [6:0] i,input logic inv);
        window_value=(16'h3c00^{9'd0,i})^{16{inv}};
    endfunction
    function automatic [15:0] data_value(input [3:0] i,input logic inv);
        data_value=(16'd1<<i)^{16{inv}};
    endfunction
    wire [25:0] wbase=window_base(index[6:5]);
    wire [25:0] waddr=wbase+{21'd0,index[4:0]};
    wire [25:0] raddr=wbase+{21'd0,beat};
    wire [15:0] expected_alias=alias_value(index,invert);
    wire [15:0] expected_window=window_value({index[6:5],beat},invert);
    wire [15:0] expected_dq=data_value(index[3:0],invert);
    always_comb begin
        req_valid=0;req_addr=0;req_write=0;req_wdata=0;req_len=1;rsp_ready=0;
        if(!rst&&!failed&&!backend_fault) begin
            case(state)
                AW_REQ,AW_RSP,AR_REQ,AR_RSP: begin
                    req_addr=alias_addr(index);req_wdata=expected_alias;
                    req_valid=state==AW_REQ||state==AR_REQ;
                    req_write=state==AW_REQ;
                    rsp_ready=state==AW_RSP||state==AR_RSP;
                end
                WW_REQ,WW_RSP: begin
                    req_addr=waddr;req_wdata=window_value(index,invert);
                    req_valid=state==WW_REQ;req_write=1;rsp_ready=state==WW_RSP;
                end
                WR_REQ,WR_RSP: begin
                    req_addr=wbase;req_len=32;req_valid=state==WR_REQ;rsp_ready=state==WR_RSP;
                end
                DW_REQ,DW_RSP,DR_REQ,DR_RSP: begin
                    req_addr=26'h0010000;req_wdata=expected_dq;
                    req_valid=state==DW_REQ||state==DR_REQ;
                    req_write=state==DW_REQ;rsp_ready=state==DW_RSP||state==DR_RSP;
                end
                default: ;
            endcase
        end
    end
    task automatic fail(input [1:0] stage_code,input [25:0] location,input [15:0] e,input [15:0] got);
        begin
            failed<=1;fail_stage<=stage_code;failed_addr<=location;
            expected_data<=e;actual_data<=got;state<=STOP;
        end
    endtask
    always_ff @(posedge clk) begin
        if(rst) begin
            state<=AW_REQ;index<=0;beat<=0;invert<=0;pass_count<=0;
            passed<=0;failed<=0;fail_stage<=0;failed_addr<=0;expected_data<=0;actual_data<=0;
        end else if(!failed) begin
            if(backend_fault) fail(0,req_addr,0,0);
            else case(state)
                AW_REQ: if(req_valid&&req_ready) state<=AW_RSP;
                AW_RSP: if(rsp_valid&&rsp_ready) begin
                    if(rsp_error!==1'b0||rsp_last!==1'b1||rsp_data!==16'h0000) fail(1,alias_addr(index),0,rsp_data);
                    else if(index==27) begin index<=0;state<=AR_REQ; end
                    else begin index<=index+7'd1;state<=AW_REQ;end
                end
                AR_REQ: if(req_valid&&req_ready) state<=AR_RSP;
                AR_RSP: if(rsp_valid&&rsp_ready) begin
                    if(rsp_error!==1'b0||rsp_last!==1'b1||rsp_data!==expected_alias) fail(1,alias_addr(index),expected_alias,rsp_data);
                    else if(index==27) begin index<=0;state<=WW_REQ;end
                    else begin index<=index+7'd1;state<=AR_REQ;end
                end
                WW_REQ: if(req_valid&&req_ready) state<=WW_RSP;
                WW_RSP: if(rsp_valid&&rsp_ready) begin
                    if(rsp_error!==1'b0||rsp_last!==1'b1||rsp_data!==16'h0000) fail(2,waddr,0,rsp_data);
                    else if(index==127) begin index<=0;beat<=0;state<=WR_REQ;end
                    else begin index<=index+7'd1;state<=WW_REQ;end
                end
                WR_REQ: if(req_valid&&req_ready) state<=WR_RSP;
                WR_RSP: if(rsp_valid&&rsp_ready) begin
                    if(rsp_error!==1'b0||rsp_last!==(beat==31)||rsp_data!==expected_window)
                        fail(2,raddr,expected_window,rsp_data);
                    else if(beat==31) begin
                        beat<=0;
                        if(index[6:5]==3) begin index<=0;state<=DW_REQ;end
                        else begin index<=index+7'd32;state<=WR_REQ;end
                    end else beat<=beat+5'd1;
                end
                DW_REQ: if(req_valid&&req_ready) state<=DW_RSP;
                DW_RSP: if(rsp_valid&&rsp_ready) begin
                    if(rsp_error!==1'b0||rsp_last!==1'b1||rsp_data!==16'h0000) fail(3,req_addr,0,rsp_data);
                    else state<=DR_REQ;
                end
                DR_REQ: if(req_valid&&req_ready) state<=DR_RSP;
                DR_RSP: if(rsp_valid&&rsp_ready) begin
                    if(rsp_error!==1'b0||rsp_last!==1'b1||rsp_data!==expected_dq) fail(3,req_addr,expected_dq,rsp_data);
                    else if(index==15) begin
                        index<=0;state<=AW_REQ;invert<=!invert;
                        if(invert) begin pass_count<=pass_count+16'd1;passed<=1;end
                    end else begin index<=index+7'd1;state<=DW_REQ;end
                end
                default: state<=STOP;
            endcase
        end
    end
endmodule
