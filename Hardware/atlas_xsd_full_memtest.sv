// Destructive standalone volatile SDRAM diagnostic. For each of four
// patterns, write all 2^26 words then verify every word in read bursts.
// Low address and high address signatures jointly distinguish every
// address; complements exercise both states of every data bit.
// Data mismatches continue, transport/init faults stop. Not a complete
// proof of all dynamic memory faults or analog margin.
module atlas_xsd_full_memtest #(
    parameter integer WORD_COUNT=67108864
)(
    input logic clk,rst,initialized,backend_fault,
    output logic req_valid,req_write,
    input logic req_ready,
    output logic [25:0] req_addr,
    output logic [15:0] req_wdata,
    output logic [5:0] req_len,
    input logic rsp_valid,rsp_error,rsp_last,
    input logic [15:0] rsp_data,
    output logic rsp_ready,
    output logic [2:0] state_code,
    output logic [1:0] phase,
    output logic [25:0] position,
    output logic [31:0] words_written,words_verified,errors,
    output logic [25:0] first_addr,last_addr,
    output logic [15:0] first_expected,first_actual,last_expected,last_actual,
    output logic [1:0] first_phase,last_phase
);
    typedef enum logic [2:0] {INIT,W_REQ,W_RSP,R_REQ,R_RSP,DONE,FAULT} state_t;
    state_t state;
    localparam [26:0] TOTAL=27'(WORD_COUNT);
    localparam [25:0] LAST=26'(WORD_COUNT-1);
    logic [5:0] burst_left;
    wire [26:0] remain=TOTAL-{1'b0,position};
    wire [5:0] burst_len = remain >= 27'd32 ? 6'd32 : remain[5:0];
    function automatic [15:0] pattern(input [25:0] address,input [1:0] p);
        logic [15:0] base;
        begin
            base=p[1]?({6'b0,address[25:16]}^16'h5ac3):(address[15:0]^16'ha5a5);
            pattern=p[0]?~base:base;
        end
    endfunction
    wire [15:0] expecting=pattern(position,phase);
    always_comb begin
        req_valid=0;req_addr=position;req_write=0;req_wdata=expecting;req_len=1;rsp_ready=0;
        state_code=0;
        case(state)
            W_REQ,W_RSP: state_code=1;
            R_REQ,R_RSP: state_code=2;
            DONE: state_code=3;
            FAULT: state_code=4;
            default: ;
        endcase
        if(!rst&&!backend_fault)case(state)
            W_REQ:begin req_valid=1;req_write=1;end
            W_RSP:rsp_ready=1;
            R_REQ:begin req_valid=1;req_len=burst_len;end
            R_RSP:rsp_ready=1;
            default: ;
        endcase
    end
    task automatic record_error(input [15:0] e,input [15:0] a);
        begin
            if(errors==0)begin first_addr<=position;first_expected<=e;first_actual<=a;first_phase<=phase;end
            last_addr<=position;last_expected<=e;last_actual<=a;last_phase<=phase;
            if(errors!=32'hffffffff)errors<=errors+1'b1;
        end
    endtask
    always_ff @(posedge clk)begin
        if(rst)begin
            state<=INIT;phase<=0;position<=0;burst_left<=0;
            words_written<=0;words_verified<=0;errors<=0;
            first_addr<=0;last_addr<=0;first_expected<=0;first_actual<=0;
            last_expected<=0;last_actual<=0;first_phase<=0;last_phase<=0;
        end else if(backend_fault&&state!=FAULT&&state!=DONE)begin
            record_error(state_code==2?expecting:16'b0,rsp_data);state<=FAULT;
        end else case(state)
            INIT:if(initialized)state<=W_REQ;
            W_REQ:if(req_valid&&req_ready)state<=W_RSP;
            W_RSP:if(rsp_valid&&rsp_ready)begin
                if(rsp_error||!rsp_last||rsp_data!=0)begin record_error(0,rsp_data);state<=FAULT;end
                else begin
                    words_written<=words_written+1'b1;
                    if(position==LAST)begin position<=0;state<=R_REQ;end
                    else begin position<=position+1'b1;state<=W_REQ;end
                end
            end
            R_REQ:if(req_valid&&req_ready)begin burst_left<=burst_len;state<=R_RSP;end
            R_RSP:if(rsp_valid&&rsp_ready)begin
                if(rsp_error||burst_left==0||rsp_last!=(burst_left==1))begin
                    record_error(expecting,rsp_data);state<=FAULT;
                end else begin
                    words_verified<=words_verified+1'b1;
                    if(rsp_data!=expecting)record_error(expecting,rsp_data);
                    burst_left<=burst_left-1'b1;
                    if(position==LAST)begin
                        if(phase==3)state<=DONE;
                        else begin phase<=phase+1'b1;position<=0;state<=W_REQ;end
                    end else begin
                        position<=position+1'b1;
                        if(burst_left==1)state<=R_REQ;
                    end
                end
            end
            DONE,FAULT: ;
            default:state<=FAULT;
        endcase
    end
endmodule
