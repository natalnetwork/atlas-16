// Logical shared 16-bit word bus for CPU and future DMA masters.
// Same clk and shared board reset across all endpoints, no CDC here.
// Master i payload occupies [i*WIDTH +: WIDTH]. Each accepted operation
// (including writes) must return exactly one response. Hold valid and stable
// payload until ready on each channel. One transaction in flight globally;
// no lock, burst, or atomic read-modify-write guarantee.
// Round-robin fairness is in completed transactions, not a cycle bound:
// an indefinitely stalled backend/owner can block the entire bus.
module atlas_mem_arbiter #(
    parameter integer MASTERS = 5 // >=1 (CPU, video, audio, sprite, blitter)
) (
    input logic clk, rst,
    input logic [MASTERS-1:0] req_valid,
    output logic [MASTERS-1:0] req_ready,
    input logic [MASTERS*26-1:0] req_addr,
    input logic [MASTERS-1:0] req_write,
    input logic [MASTERS*16-1:0] req_wdata,
    output logic [MASTERS-1:0] rsp_valid,
    input logic [MASTERS-1:0] rsp_ready,
    output logic [MASTERS*16-1:0] rsp_rdata,
    output logic [MASTERS-1:0] rsp_error,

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
    localparam integer ID_BITS = MASTERS > 1 ? $clog2(MASTERS) : 1;
    typedef enum logic [1:0] {IDLE,SEND,WAIT_RSP,RETURN_RSP} state_t;
    state_t state;
    logic [ID_BITS-1:0] next_master, owner, chosen;
    logic chosen_valid;
    logic [15:0] response_data;
    logic response_error;
    integer offset, candidate;
    // Rotate from previous winner + 1, scanning at most MASTERS slots.
    // Conditional subtract (not a modulo divider) handles non-power-of-two N.
    always_comb begin
        chosen = 0;
        chosen_valid = 0;
        for (offset=0; offset<MASTERS; offset=offset+1) begin
            candidate = int'(next_master) + offset;
            if (candidate >= MASTERS) candidate = candidate - MASTERS;
            if (!chosen_valid && req_valid[candidate]) begin
                chosen = candidate[ID_BITS-1:0];
                chosen_valid = 1;
            end
        end
    end

    always_comb begin
        req_ready = 0;
        rsp_valid = 0;
        rsp_rdata = 0;
        rsp_error = 0;
        if (!rst && state==IDLE && chosen_valid) req_ready[chosen] = 1;
        if (!rst && state==RETURN_RSP) begin
            rsp_valid[owner] = 1;
            rsp_rdata[owner*16+:16] = response_data;
            rsp_error[owner] = response_error;
        end
    end
    assign mem_req_valid = !rst && state==SEND;
    assign mem_rsp_ready = !rst && state==WAIT_RSP;

    always_ff @(posedge clk) begin
        if (rst) begin
            state <= IDLE;
            next_master <= 0;
            owner <= 0;
            mem_req_addr <= 0;
            mem_req_write <= 0;
            mem_req_wdata <= 0;
            response_data <= 0;
            response_error <= 0;
        end else begin
            case (state)
                IDLE: if (chosen_valid && req_ready[chosen] && req_valid[chosen]) begin
                    owner <= chosen;
                    next_master <= chosen == MASTERS-1 ? 0 : chosen + 1'b1;
                    mem_req_addr <= req_addr[chosen*26+:26];
                    mem_req_write <= req_write[chosen];
                    mem_req_wdata <= req_wdata[chosen*16+:16];
                    state <= SEND;
                end
                SEND: if (mem_req_valid && mem_req_ready)
                    state <= WAIT_RSP;
                WAIT_RSP: if (mem_rsp_valid && mem_rsp_ready) begin
                    response_error <= mem_rsp_error;
                    response_data <= (mem_req_write || mem_rsp_error) ? 16'h0 : mem_rsp_rdata;
                    state <= RETURN_RSP;
                end
                RETURN_RSP: if (rsp_valid[owner] && rsp_ready[owner])
                    state <= IDLE;
                default: state <= IDLE;
            endcase
        end
    end
endmodule
