// Test-only transport boundary on the actual optional Atlas16 top.
// None of these test signals are physical HPS addresses or board pins.
module atlas_overlay_cosim_top(
    input logic clk,reset,lease_valid,req_valid,rsp_ready,
    output logic req_ready,rsp_valid,
    input logic [3:0] req_opcode,
    input logic [31:0] req_epoch,req_sequence,
    input logic [2:0] req_pages,
    input logic [15:0] req_address,req_word,
    input logic [255:0] req_digest,
    output logic [31:0] capability,current_epoch,next_sequence,rsp_epoch,rsp_sequence,
    output logic [3:0] phase,rsp_code,
    output logic [15:0] rsp_word,
    output logic [255:0] verified_digest,
    output logic host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
    output logic [15:0] written_words,verified_words,
    output logic [2:0] published_pages,
    output logic [31:0] retires,bank_switches,irq_entries,irq_returns,
    output logic [15:0] signature0,signature1,signature2,signature_done,
    output logic overlay_trap
);
    wire [4:0] load_cmd;
    wire [2:0] load_pages;
    wire [15:0] load_addr,load_data,verified_read_data;
    wire selector_fault,irq_fault;
    wire [1:0] selected;
    wire [1:0] key={1'b1,!reset};
    atlas16_top #(.INSTRUCTION_OVERLAY(1)) dut(
        .CLOCK_50(clk),.KEY(key),.SW(4'd1),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .HPS_LW_ADDR(5'b0),.HPS_LW_WDATA(32'b0),.HPS_LW_WRITE(1'b0),.HPS_LW_READ(1'b0),
        .OVERLAY_HOST_HOLD(host_hold),.OVERLAY_LOAD_CMD(load_cmd),.OVERLAY_LOAD_PAGES(load_pages),
        .OVERLAY_LOAD_ADDR(load_addr),.OVERLAY_LOAD_DATA(load_data),.OVERLAY_IMAGE_READY(image_ready),
        .OVERLAY_CPU_BLOCKED(cpu_blocked),.OVERLAY_LOAD_ACTIVE(load_active),.OVERLAY_VERIFY_PENDING(verify_pending),
        .OVERLAY_LOADER_FAULT(loader_fault),.OVERLAY_WRITTEN_WORDS(written_words),.OVERLAY_VERIFIED_WORDS(verified_words),
        .OVERLAY_VERIFIED_DATA(verified_read_data),.OVERLAY_PUBLISHED_PAGES(published_pages),.OVERLAY_SELECTED_PAGE(selected),
        .OVERLAY_SELECTOR_FAULT(selector_fault),.OVERLAY_IRQ_FAULT(irq_fault),.OVERLAY_TRAP(overlay_trap));
    wire rst=dut.rst;
    atlas_overlay_transport transport(.verified_pin_match(),.*);
    assign signature0=dut.ram_inst.ram[16];
    assign signature1=dut.ram_inst.ram[17];
    assign signature2=dut.ram_inst.ram[18];
    assign signature_done=dut.ram_inst.ram[24];
    always_ff @(posedge clk)begin
        if(rst)begin retires<=0;bank_switches<=0;irq_entries<=0;irq_returns<=0;end
        else begin
            if(dut.cpu_retire)begin
                if(cpu_blocked||!image_ready||phase!=5||overlay_trap)$fatal(1,"unsafe native retirement");
                retires<=retires+1;
                if(dut.cpu_mem_write&&dut.cpu_mem_addr==16'h64a0)bank_switches<=bank_switches+1;
            end
            if(dut.cpu_irq_accept)irq_entries<=irq_entries+1;
            if(dut.cpu_irq_return_commit)irq_returns<=irq_returns+1;
        end
    end
endmodule
