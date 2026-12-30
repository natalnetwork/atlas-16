// Real actual top must fail closed on candidate CRC/overlay aperture collision.
`timescale 1ns/1ps
module tb_atlas_crc32_overlay_collision #(parameter logic [15:0] ADDR=16'h6600,parameter integer ENABLE_CRC=1);
    logic clk=0;always #10 clk=~clk;
    logic [1:0] key=2'b10;logic [3:0] sw=1;
    logic hold=1;logic [4:0] cmd=0;
    wire ready,active,fault,blocked;
    localparam bit CONFLICT=ENABLE_CRC&&ADDR>=16'h6600&&ADDR<=16'h6607;
    atlas16_top #(.HPS_BOOT_HALT(0),.CRC_MMIO_CANDIDATE(ENABLE_CRC),.INSTRUCTION_OVERLAY(1),
        .OVERLAY_SELECTOR_FIXTURE(ADDR)) dut(
        .CLOCK_50(clk),.KEY(key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b1),.CLOCK_720P(1'b0),.CLOCK_720P_LOCKED(1'b1),
        .HPS_LW_ADDR(5'b0),.HPS_LW_WDATA(32'b0),.HPS_LW_WRITE(1'b0),.HPS_LW_READ(1'b0),
        .HPS_DDR_PORT_RST(1'b0),.HPS_DDR_REQ_READY(1'b0),.HPS_DDR_RSP_VALID(1'b0),
        .HPS_DDR_RSP_ERROR(1'b0),.HPS_DDR_RSP_LAST(1'b0),.HPS_DDR_RSP_DATA(16'b0),
        .HDMI_AUDIO_FAULT_EVENT(1'b0),.TEXT854_MMIO_RDATA(16'b0),.DISPLAY720_MMIO_RDATA(16'b0),
        .OVERLAY_HOST_HOLD(hold),.OVERLAY_LOAD_CMD(cmd),.OVERLAY_LOAD_PAGES(3'd1),
        .OVERLAY_LOAD_ADDR(16'b0),.OVERLAY_LOAD_DATA(16'b0),.OVERLAY_IMAGE_READY(ready),
        .OVERLAY_LOAD_ACTIVE(active),.OVERLAY_LOADER_FAULT(fault),.OVERLAY_CPU_BLOCKED(blocked));
    integer checks=0;
    task ck(input logic cond,input string msg);
        begin checks=checks+1;if(cond!==1'b1)$fatal(1,"%s addr=%h enabled=%d",msg,ADDR,ENABLE_CRC);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    always @(posedge clk)if(dut.hack_plus&&!dut.rst)
        ck(blocked&&!dut.cpu_retire&&!dut.cpu_mem_write&&!dut.sel_crc_candidate&&!dut.crc_candidate_write,"held/unpublished profile inert");
    initial begin
        repeat(5)tick;@(negedge clk);key[0]=1;repeat(8)tick;
        ck(dut.hack_plus&&blocked&&!ready,"board mode and unpublished store");
        @(negedge clk);cmd=1;tick;@(negedge clk);cmd=0;repeat(3)tick;
        ck(CONFLICT?fault&&!active&&!ready&&blocked:active&&!fault&&!ready&&blocked,"candidate address exclusion only for enabled overlapping CRC");
        @(negedge clk);hold=0;repeat(4)tick;
        ck(!active&&fault&&!ready&&blocked,"release without publication fails closed");
        $display("PASS CRC selector aperture %h enabled=%0d conflict=%0d checks=%0d",ADDR,ENABLE_CRC,CONFLICT,checks);
        $finish;
    end
    initial begin #20000;$fatal(1,"collision test timeout");end
endmodule
