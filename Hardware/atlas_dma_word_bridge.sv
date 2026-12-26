// Same-clock bridge from one DMA device to a 26-bit shared WORD bus.
// No CDC or implicit byte/word conversion. dev_req && dev_ready accepts a
// 27-bit legacy word address and captures the payload. A pulse producer may
// drop req after acceptance; a level producer holds req through dev_done and
// must release it before sending another. LEVEL_REQUEST enforces re-arming.
// No overlapping requests per device. dev_done is a one-cycle completion,
// NOT a successful ack; dev_error must be checked on that edge. Read data is
// retained after done so a following consumer state can store it.
// Board reset must reset every endpoint. Device-only reset cancels the local
// consumer but drains any request that has already been offered downstream.
module atlas_dma_word_bridge #(
    parameter integer LEVEL_REQUEST = 0
) (
    input logic clk,rst,dev_rst,
    input logic dev_req,
    output logic dev_ready,
    input logic [26:0] dev_addr,
    input logic dev_write,
    input logic [15:0] dev_wdata,
    output logic dev_done,dev_error,
    output logic [15:0] dev_rdata,

    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic mem_req_write,
    output logic [15:0] mem_req_wdata,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_rdata,
    input logic mem_rsp_error
);
    typedef enum logic [2:0] {IDLE,SEND,WAIT_RSP,DONE,WAIT_LOW} state_t;
    state_t state;
    logic cancelled,response_error;
    assign dev_ready = !rst && !dev_rst && state==IDLE;
    assign dev_done = !rst && !dev_rst && state==DONE;
    assign dev_error = dev_done && response_error;
    assign mem_req_valid = !rst && state==SEND;
    assign mem_rsp_ready = !rst && state==WAIT_RSP;

    always_ff @(posedge clk) begin
        if(rst) begin
            state <= IDLE;
            cancelled <= 0;
            response_error <= 0;
            dev_rdata <= 0;
            mem_req_addr <= 0;
            mem_req_write <= 0;
            mem_req_wdata <= 0;
        end else begin
            case(state)
                IDLE: if(dev_req && dev_ready) begin
                    cancelled <= 0;
                    response_error <= 0;
                    if(dev_addr[26]) begin
                        // Do not truncate out-of-range addresses or send an
                        // aliased write. Local failure is a normal completion.
                        response_error <= 1;
                        dev_rdata <= 0;
                        state <= DONE;
                    end else begin
                        mem_req_addr <= dev_addr[25:0];
                        mem_req_write <= dev_write;
                        mem_req_wdata <= dev_wdata;
                        state <= SEND;
                    end
                end
                SEND: begin
                    if(dev_rst) cancelled <= 1;
                    if(mem_req_valid && mem_req_ready) state <= WAIT_RSP;
                end
                WAIT_RSP: begin
                    if(dev_rst) cancelled <= 1;
                    if(mem_rsp_valid && mem_rsp_ready) begin
                        if(cancelled || dev_rst) begin
                            // No completion/data can be attributed to a
                            // restarted device. It must release a held req.
                            state <= (LEVEL_REQUEST != 0 && dev_req) ? WAIT_LOW : IDLE;
                        end else begin
                            response_error <= mem_rsp_error;
                            dev_rdata <= (mem_req_write || mem_rsp_error) ? 16'h0 : mem_rsp_rdata;
                            state <= DONE;
                        end
                    end
                end
                DONE: state <= (LEVEL_REQUEST != 0 && dev_req) ? WAIT_LOW : IDLE;
                WAIT_LOW: if(!dev_req) state <= IDLE;
                default: state <= IDLE;
            endcase
        end
    end
endmodule
