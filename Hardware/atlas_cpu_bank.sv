// One-instruction bridge from stallable Hack CPU to atlas_bank_window.
// Both run in the CPU clock domain; board reset is shared with backend.
// CPU-only reset discards an instruction, not an already offered request.
// A request once valid stays valid through acceptance even during CPU reset;
// its eventual response is drained, never consumed by the restarted core.
module atlas_cpu_bank (
    input logic clk, rst, cpu_rst, hack_plus,
    input logic instruction_valid, mem_read_intent, mem_write_intent,
    input logic [15:0] mem_addr, mem_out,
    output logic hold, bank_owned,
    output logic [15:0] bank_mem_in,
    output logic fault,
    output logic req_valid,
    input logic req_ready,
    output logic [15:0] req_addr,
    output logic req_write,
    output logic [15:0] req_wdata,
    input logic rsp_valid,
    output logic rsp_ready,
    input logic [15:0] rsp_rdata,
    input logic rsp_error
);
    typedef enum logic [2:0] {IDLE, READ_SEND, READ_WAIT, WRITE_PREP,
                              WRITE_SEND, WRITE_WAIT, DONE, FAILED} state_t;
    state_t state;
    logic selected, needs_write, cancelled;
    assign selected = !cpu_rst && hack_plus && instruction_valid &&
                      (mem_read_intent || mem_write_intent) &&
                      (mem_addr == 16'h6430 || mem_addr[15:12] == 4'h7);
    assign bank_owned = !rst && (state != IDLE || selected);
    // DONE exposes the captured read value for the single retirement edge.
    assign hold = !rst && ((state == IDLE && selected) ||
                           (state != IDLE && state != DONE));
    assign fault = !rst && state == FAILED;
    assign req_valid = !rst && (state == READ_SEND || state == WRITE_SEND);
    assign req_write = state == WRITE_SEND;
    assign rsp_ready = !rst && (state == READ_WAIT || state == WRITE_WAIT);

    always_ff @(posedge clk) begin
        if (rst) begin
            state <= IDLE;
            needs_write <= 0;
            cancelled <= 0;
            req_addr <= 0;
            req_wdata <= 0;
            bank_mem_in <= 0;
        end else begin
            case (state)
                IDLE: if (selected) begin
                    req_addr <= mem_addr;
                    needs_write <= mem_write_intent;
                    cancelled <= 0;
                    bank_mem_in <= 0;
                    state <= mem_read_intent ? READ_SEND : WRITE_PREP;
                end
                READ_SEND: begin
                    if (cpu_rst) cancelled <= 1;
                    if (req_valid && req_ready) state <= READ_WAIT;
                end
                READ_WAIT: begin
                    if (cpu_rst) cancelled <= 1;
                    if (rsp_valid && rsp_ready) begin
                        if (cancelled || cpu_rst) state <= IDLE;
                        else if (rsp_error) state <= FAILED;
                        else begin
                            bank_mem_in <= rsp_rdata;
                            state <= needs_write ? WRITE_PREP : DONE;
                        end
                    end
                end
                WRITE_PREP: begin
                    // No write has been offered yet; reset can cancel it.
                    if (cpu_rst) state <= IDLE;
                    else begin
                        // The ALU now sees the captured M operand, if any.
                        req_wdata <= mem_out;
                        state <= WRITE_SEND;
                    end
                end
                WRITE_SEND: begin
                    if (cpu_rst) cancelled <= 1;
                    if (req_valid && req_ready) state <= WRITE_WAIT;
                end
                WRITE_WAIT: begin
                    if (cpu_rst) cancelled <= 1;
                    if (rsp_valid && rsp_ready) begin
                        if (cancelled || cpu_rst) state <= IDLE;
                        else if (rsp_error) state <= FAILED;
                        else state <= DONE;
                    end
                end
                DONE: state <= IDLE;
                FAILED: if (cpu_rst) state <= IDLE;
                default: state <= FAILED;
            endcase
        end
    end
endmodule
