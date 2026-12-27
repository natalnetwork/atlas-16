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
    typedef enum logic [2:0] {IDLE,CHECK,SEND,STREAM,LOCAL_ERR,FAILED} state_t;
    state_t state;
    logic [ID_BITS-1:0] next_master,owner,chosen;
    logic chosen_valid,buffer_valid,buffer_error,buffer_last;
    logic [15:0] buffer_data;
    logic [5:0] remaining;
    // Structural fixed-index priority banks avoid a variable multiply
    // (chosen*26 or chosen*6) and dynamic modulo on the grant-to-payload
    // path. Each constant start has a simple priority chain; one-hot
    // selection muxes constant slices. The captured descriptor is checked
    // in the following cycle, so range arithmetic cannot extend the
    // launch/grant path. No speculative backend request in CHECK.
    wire [MASTERS-1:0] grants_by_start [0:MASTERS-1];
    genvar start_index,rank;
    generate for(start_index=0;start_index<MASTERS;start_index=start_index+1)begin:priority_bank
        wire [MASTERS:0] seen;
        assign seen[0]=1'b0;
        for(rank=0;rank<MASTERS;rank=rank+1)begin:priority_rank
            localparam integer IDX=(start_index+rank)%MASTERS;
            assign grants_by_start[start_index][IDX]=req_valid[IDX]&&!seen[rank];
            assign seen[rank+1]=seen[rank]||req_valid[IDX];
        end
    end endgenerate
    logic [MASTERS-1:0] grant;
    logic [5:0] chosen_len;
    logic [25:0] chosen_addr;
    logic chosen_write;
    logic [15:0] chosen_wdata;
    integer i;
    wire [26:0] captured_last={1'b0,mem_req_addr}+{21'b0,mem_req_len}-27'd1;
    wire bad_command=mem_req_len==0 || mem_req_len>MAX_BURST ||
                     (mem_req_write && mem_req_len!=1) || captured_last[26];
    wire consume=state==STREAM && buffer_valid && rsp_ready[owner];
    wire malformed=mem_rsp_error?!mem_rsp_last:(mem_rsp_last!=(remaining==1));
    wire terminal=mem_rsp_error || malformed || remaining==1;

    always_comb begin
        grant=0;
        for(i=0;i<MASTERS;i=i+1)
            grant=grant|(grants_by_start[i]&{MASTERS{next_master==ID_BITS'(i)}});
        chosen=0;chosen_len=0;chosen_addr=0;chosen_write=0;chosen_wdata=0;
        for(i=0;i<MASTERS;i=i+1)begin
            chosen=chosen|(ID_BITS'(i)&{ID_BITS{grant[i]}});
            chosen_len=chosen_len|(req_len[i*6+:6]&{6{grant[i]}});
            chosen_addr=chosen_addr|(req_addr[i*26+:26]&{26{grant[i]}});
            chosen_write=chosen_write|(req_write[i]&&grant[i]);
            chosen_wdata=chosen_wdata|(req_wdata[i*16+:16]&{16{grant[i]}});
        end
        chosen_valid=|grant;
    end
    always_comb begin
        req_ready=0; rsp_valid=0; rsp_rdata=0; rsp_error=0; rsp_last=0;
        if(!rst && state==IDLE && chosen_valid && !protocol_fault)
            req_ready=grant;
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
                    mem_req_addr<=chosen_addr; mem_req_write<=chosen_write;
                    mem_req_wdata<=chosen_wdata; mem_req_len<=chosen_len;
                    remaining<=chosen_len; state<=CHECK;
                end
                CHECK: if(bad_command) state<=LOCAL_ERR;
                       else state<=SEND;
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
