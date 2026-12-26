// Logical XSD v2.5 transfer worker. No clock forwarding or FPGA pads.
// Closed-row BL8 reads, single-word writes, <=32-word reply buffer.
// DQ sample contract: first read word sampled by the controller on
// READ + CL(3) + two PHY-register cycles, then one word each cycle.
// No physical transaction remains open while the bus client stalls.
module atlas_xsd_transfer (
    input logic clk,rst,traffic_allowed,
    output logic traffic_busy,
    input logic req_valid,
    output logic req_ready,
    input logic [25:0] req_addr,
    input logic req_write,
    input logic [15:0] req_wdata,
    input logic [5:0] req_len,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic [15:0] rsp_data,
    output logic rsp_error,rsp_last,
    output logic [2:0] cmd,
    output logic chip,
    output logic [12:0] addr,
    output logic [1:0] bank,
    output logic dq_oe,
    output logic [15:0] dq_out,
    input logic [15:0] dq_sample
);
    localparam [2:0] NOP=3'b111, ACT=3'b011, READ=3'b101, WRITE=3'b100, PRE=3'b010;
    typedef enum logic [3:0] {IDLE,ACT_ROW,RCD_WAIT,CAS_CMD,READ_WAIT,
        READ_WORDS,PRE_ROW,RP_WAIT,REPLY} state_t;
    state_t state;
    logic [25:0] cursor;
    logic [5:0] remaining,total,stored,reply_index;
    logic [15:0] write_data;
    logic writing,bad_request;
    logic [2:0] wait_count,beat_index;
    logic [15:0] buffer[0:31];
    wire [3:0] available={1'b0,~cursor[2:0]}+4'd1;
    wire [3:0] take=remaining<{2'b0,available} ? remaining[3:0] : available;
    wire [3:0] stop_index={1'b0,cursor[2:0]}+take;
    wire [26:0] last_addr={1'b0,req_addr}+{21'b0,req_len}-27'd1;
    wire invalid=req_len==0||req_len>32||(req_write&&req_len!=1)||last_addr[26];

    always_comb begin
        traffic_busy=!rst && state!=IDLE && state!=REPLY;
        req_ready=!rst && state==IDLE && traffic_allowed;
        rsp_valid=!rst && state==REPLY;
        rsp_error=rsp_valid && bad_request;
        rsp_last=rsp_valid && (bad_request||writing||reply_index==total-6'd1);
        rsp_data=0;
        if(rsp_valid && !bad_request && !writing) rsp_data=buffer[reply_index[4:0]];
        cmd=NOP; chip=cursor[25]; bank=cursor[24:23]; addr=0; dq_oe=0; dq_out=0;
        if(!rst) begin
            case(state)
                ACT_ROW: begin cmd=ACT; addr=cursor[22:10]; end
                CAS_CMD: begin
                    if(writing) begin
                        cmd=WRITE; addr={3'b000,cursor[9:0]}; dq_oe=1; dq_out=write_data;
                    end else begin
                        cmd=READ; addr={3'b000,cursor[9:3],3'b000};
                    end
                end
                // On the final READ_WORDS edge the last SDRAM word is
                // already held in the PHY input register. The independent
                // DRAM PRE command may issue concurrently (READ+12, two
                // clocks after the final CL3 BL8 word was launched).
                READ_WORDS: if(beat_index==7) cmd=PRE;
                PRE_ROW: cmd=PRE;
                default: ;
            endcase
        end
    end

    always_ff @(posedge clk) begin
        if(rst) begin
            state<=IDLE; cursor<=0; remaining<=0; total<=0;
            stored<=0; reply_index<=0; write_data<=0; writing<=0;
            bad_request<=0; wait_count<=0; beat_index<=0;
        end else begin
            case(state)
                IDLE: if(req_valid && req_ready) begin
                    cursor<=req_addr; remaining<=req_len; total<=req_len;
                    writing<=req_write; write_data<=req_wdata;
                    stored<=0; reply_index<=0; bad_request<=invalid;
                    state<=invalid ? REPLY : ACT_ROW;
                end
                ACT_ROW: state<=RCD_WAIT; // tRCD=2 edges
                RCD_WAIT: state<=CAS_CMD;
                CAS_CMD: begin
                    if(writing) begin
                        remaining<=0; state<=PRE_ROW; // tRAS>=3, tWR>=1
                    end else begin
                        wait_count<=3'd3; beat_index<=0; state<=READ_WAIT;
                    end
                end
                READ_WAIT: begin
                    // READ edge + four idle edges; first sample on +5.
                    if(wait_count==0) state<=READ_WORDS;
                    else wait_count<=wait_count-3'd1;
                end
                READ_WORDS: begin
                    if(beat_index>=cursor[2:0] && {1'b0,beat_index}<stop_index) begin
                        buffer[stored[4:0]]<=dq_sample;
                        stored<=stored+6'd1;
                    end
                    if(beat_index==7) begin
                        remaining<=remaining-{2'b0,take};
                        state<=RP_WAIT;
                    end else beat_index<=beat_index+3'd1;
                end
                PRE_ROW: state<=RP_WAIT;
                RP_WAIT: begin
                    // Keep cursor/row unchanged through PRE/tRP. For a
                    // nonfinal burst next address is next aligned BL8.
                    if(remaining==0) state<=REPLY;
                    else begin
                        cursor<={cursor[25:3],3'b000}+26'd8;
                        state<=ACT_ROW;
                    end
                end
                REPLY: if(rsp_valid && rsp_ready) begin
                    if(rsp_last) state<=IDLE;
                    else reply_index<=reply_index+6'd1;
                end
                default: state<=IDLE;
            endcase
        end
    end
endmodule
