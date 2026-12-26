// Logical Atlas Hack+ bank adapter, Spec/memory_map.json v1.
// One request outstanding; 16-bit CPU words, 26-bit external word address.
// No timing, width or pin assumptions about the external SDRAM chip.
//
// Frontend and backend use valid/ready: transfer on a rising clock edge
// when both are high. A request stays valid with stable payload until accepted;
// every accepted backend operation (including a write) returns exactly one
// response. A responder must hold valid/data/error until ready.
// Board reset also resets the backend/arbiter; any outstanding response is
// cancelled by that shared reset. CPU-only loader reset is NOT this reset.
// Mode is stable outside board reset. CPU stall/instruction integration follows.
module atlas_bank_window (
    input  logic        clk,
    input  logic        rst,
    input  logic        hack_plus,

    input  logic        cpu_req_valid,
    output logic        cpu_req_ready,
    input  logic [15:0] cpu_req_addr,
    input  logic        cpu_req_write,
    input  logic [15:0] cpu_req_wdata,
    output logic        cpu_rsp_valid,
    input  logic        cpu_rsp_ready,
    output logic [15:0] cpu_rsp_rdata,
    output logic        cpu_rsp_error,

    output logic        mem_req_valid,
    input  logic        mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic        mem_req_write,
    output logic [15:0] mem_req_wdata,
    input  logic        mem_rsp_valid,
    output logic        mem_rsp_ready,
    input  logic [15:0] mem_rsp_rdata,
    input  logic        mem_rsp_error
);
    localparam logic [15:0] BANK_CTRL = 16'h6430;
    typedef enum logic [1:0] {IDLE, SEND, WAIT_RSP, RETURN_RSP} state_t;
    state_t state;
    logic [13:0] bank_index;
    logic write_protect;
    logic window_selected;
    assign window_selected = cpu_req_addr[15:12] == 4'h7;
    assign cpu_req_ready = !rst && state == IDLE;
    assign cpu_rsp_valid = !rst && state == RETURN_RSP;
    assign mem_req_valid = !rst && hack_plus && state == SEND;
    assign mem_rsp_ready = !rst && hack_plus && state == WAIT_RSP;

    always_ff @(posedge clk) begin
        if (rst) begin
            state <= IDLE;
            bank_index <= 14'h0;
            write_protect <= 1'b0;
            mem_req_addr <= 26'h0;
            mem_req_write <= 1'b0;
            mem_req_wdata <= 16'h0;
            cpu_rsp_rdata <= 16'h0;
            cpu_rsp_error <= 1'b0;
        end else begin
            case (state)
                IDLE: if (cpu_req_valid && cpu_req_ready) begin
                    cpu_rsp_rdata <= 16'h0;
                    cpu_rsp_error <= 1'b0;
                    if (cpu_req_addr == BANK_CTRL) begin
                        // Classic mode: inert. Bit 15 always reads zero.
                        if (hack_plus) begin
                            if (cpu_req_write) begin
                                bank_index <= cpu_req_wdata[13:0];
                                write_protect <= cpu_req_wdata[14];
                            end else begin
                                cpu_rsp_rdata <= {1'b0, write_protect, bank_index};
                            end
                        end
                        state <= RETURN_RSP;
                    end else if (window_selected) begin
                        if (!hack_plus || (cpu_req_write && write_protect)) begin
                            // Suppressed classic or protected writes are successful no-ops.
                            state <= RETURN_RSP;
                        end else begin
                            mem_req_addr <= {bank_index, cpu_req_addr[11:0]};
                            mem_req_write <= cpu_req_write;
                            mem_req_wdata <= cpu_req_wdata;
                            state <= SEND;
                        end
                    end else begin
                        // Caller routed a non-bank address here: explicit error, no alias.
                        cpu_rsp_error <= 1'b1;
                        state <= RETURN_RSP;
                    end
                end
                SEND: if (mem_req_valid && mem_req_ready)
                    state <= WAIT_RSP;
                WAIT_RSP: if (mem_rsp_valid && mem_rsp_ready) begin
                    cpu_rsp_rdata <= mem_req_write || mem_rsp_error ? 16'h0 : mem_rsp_rdata;
                    cpu_rsp_error <= mem_rsp_error;
                    state <= RETURN_RSP;
                end
                RETURN_RSP: if (cpu_rsp_valid && cpu_rsp_ready)
                    state <= IDLE;
                default: state <= IDLE;
            endcase
        end
    end
endmodule
