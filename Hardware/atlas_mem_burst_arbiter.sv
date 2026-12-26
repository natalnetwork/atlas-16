// Logical bounded read-burst bus. One outstanding command globally.
// Length = actual WORD count (1..MAX_BURST, MAX_BURST <= 63); writes require
// length 1. Commands and responses use ready/valid. Successful read burst
// returns exactly N beats, last only on Nth; an error may terminate early
// (error=1 AND last=1); writes require a single terminal completion.
// Full-range preflight rejects invalid commands locally with one terminal
// error, no backend access. Malformed backend framing (early/missing last,
// error without last) yields terminal error and fail-stop until shared reset.
// One-beat elastic return buffer, simultaneous refill/consume, owner retained
// until terminal beat consumed. Round-robin at command boundaries limits
// competing quanta, not absolute clock latency. No physical SDRAM guarantee.
module atlas_mem_burst_arbiter #(
    parameter integer MASTERS=3,
    parameter integer MAX_BURST=32
)(
    input logic clk,rst,
    input logic [MASTERS-1:0] req_valid,
    output logic [MASTERS-1:0] req_ready,
    input logic [MASTERS*26-1:0] req_addr,
    input logic [MASTERS-1:0] req_write,
    input logic [MASTERS*16-1:0] req_wdata,
    input logic [MASTERS*6-1:0] req_len,
    output logic [MASTERS-1:0] rsp_valid,
    input logic [MASTERS-1:0] rsp_ready,
    output logic [MASTERS*16-1:0] rsp_rdata,
    output logic [MASTERS-1:0] rsp_error,rsp_last,
    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic mem_req_write,
    output logic [15:0] mem_req_wdata,
    output logic [5:0] mem_req_len,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_rdata,
    input logic mem_rsp_error,mem_rsp_last,
    output logic protocol_fault
);
    localparam integer ID_BITS=MASTERS>1?$clog2(MASTERS):1;
    typedef enum logic [2:0] {IDLE,SEND,STREAM,LOCAL_ERR,FAILED} state_t;
    state_t state;
    logic [ID_BITS-1:0] next_master,owner,chosen;
    logic chosen_valid,buffer_valid,buffer_error,buffer_last;
    logic [15:0] buffer_data;
    logic [5:0] remaining;
    integer offset,candidate;
    wire [5:0] chosen_len=req_len[chosen*6+:6];
    wire [25:0] chosen_addr=req_addr[chosen*26+:26];
    wire [26:0] chosen_last={1'b0,chosen_addr}+{21'b0,chosen_len}-27'd1;
    wire bad_command=chosen_len==0 || chosen_len>MAX_BURST ||
                     (req_write[chosen] && chosen_len!=1) || chosen_last[26];
    wire consume=state==STREAM && buffer_valid && rsp_ready[owner];
    wire malformed=mem_rsp_error?!mem_rsp_last:(mem_rsp_last!=(remaining==1));
    wire terminal=mem_rsp_error || malformed || remaining==1;

    always_comb begin
        chosen=0; chosen_valid=0;
        for(offset=0;offset<MASTERS;offset=offset+1) begin
            candidate=int'(next_master)+offset;
            if(candidate>=MASTERS) candidate=candidate-MASTERS;
            if(!chosen_valid && req_valid[candidate]) begin
                chosen=candidate[ID_BITS-1:0]; chosen_valid=1;
            end
        end
    end
    always_comb begin
        req_ready=0; rsp_valid=0; rsp_rdata=0; rsp_error=0; rsp_last=0;
        if(!rst && state==IDLE && chosen_valid && !protocol_fault)
            req_ready[chosen]=1;
        if(!rst && state==STREAM && buffer_valid) begin
            rsp_valid[owner]=1; rsp_rdata[owner*16+:16]=buffer_data;
            rsp_error[owner]=buffer_error; rsp_last[owner]=buffer_last;
        end
        if(!rst && state==LOCAL_ERR) begin
            rsp_valid[owner]=1; rsp_error[owner]=1; rsp_last[owner]=1;
        end
    end
    assign mem_req_valid=!rst && state==SEND;
    // Terminal buffered beat blocks all further backend beats. Otherwise
    // accept into empty buffer or refill on owner consume in the same cycle.
    assign mem_rsp_ready=!rst && state==STREAM &&
                         (!buffer_valid || (!buffer_last && rsp_ready[owner]));

    always_ff @(posedge clk) begin
        if(rst) begin
            state<=IDLE; next_master<=0; owner<=0;
            mem_req_addr<=0; mem_req_write<=0; mem_req_wdata<=0; mem_req_len<=0;
            remaining<=0; buffer_valid<=0; buffer_data<=0; buffer_error<=0; buffer_last<=0;
            protocol_fault<=0;
        end else begin
            case(state)
                IDLE: if(chosen_valid && req_ready[chosen]) begin
                    owner<=chosen;
                    next_master<=chosen==MASTERS-1?0:chosen+1'b1;
                    if(bad_command) state<=LOCAL_ERR;
                    else begin
                        mem_req_addr<=chosen_addr; mem_req_write<=req_write[chosen];
                        mem_req_wdata<=req_wdata[chosen*16+:16]; mem_req_len<=chosen_len;
                        remaining<=chosen_len; state<=SEND;
                    end
                end
                SEND: if(mem_req_ready) state<=STREAM;
                STREAM: begin
                    if(consume) begin
                        buffer_valid<=0;
                        if(buffer_last) state<=protocol_fault?FAILED:IDLE;
                    end
                    if(mem_rsp_valid && mem_rsp_ready) begin
                        buffer_valid<=1; buffer_last<=terminal;
                        buffer_error<=mem_rsp_error || malformed;
                        buffer_data<=(mem_req_write || mem_rsp_error || malformed)?16'h0:mem_rsp_rdata;
                        if(malformed) protocol_fault<=1;
                        if(!terminal) remaining<=remaining-1'b1;
                    end
                end
                LOCAL_ERR: if(rsp_ready[owner]) state<=IDLE;
                FAILED: ; // no new grants, await shared reset including backend
                default: begin state<=FAILED; protocol_fault<=1; end
            endcase
        end
    end
endmodule
