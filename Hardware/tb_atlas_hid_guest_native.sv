`timescale 1ns/1ps
// Real native core executes a short independent Hack+ guest fixture.
// AFSM authority separately tested; this test drives the actual overlay
// store directly with a one-page fixture, not the full protected ATB2 image.
module tb_atlas_hid_guest_native #(parameter FONT_FILE="atlas_native12x21.hex",parameter integer CLASSIC_CANDIDATE=0);
 reg clk=0,pixel=0;always #11.111 clk=~clk;always #6.734 if(!board_key[0]||!hold)pixel=~pixel;
 reg [1:0] board_key=2'b10;reg [3:0] sw=1;
 reg hold=1;reg [4:0] load_cmd=0;reg [16:0] load_addr=0;reg [15:0] load_data=0;wire ready,blocked,active,verify_pending,loader_fault;wire [16:0] written,verified;wire [3:0] pages;
 reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;reg permit=0;
 reg [4:0] address=0;reg [31:0] wdata=0;reg accept=0,write_en=0,read_en=0;wire [31:0] rdata;
 wire [15:0] key;wire [31:0] mouse_packed;wire [13:0] mouse_sequence;wire mouse_valid;
 atlas_hid_mmio hid(.clk(clk),.rst(!board_key[0]),.permit(permit),.accept(accept),.read_en(read_en),.write_en(write_en),.address(address),.byteenable(4'hf),.wdata(wdata),.rdata(rdata),.key(key),.mouse_packed(mouse_packed),.mouse_sequence(mouse_sequence),.mouse_valid(mouse_valid));
 atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.FILE_DOCUMENT_CANDIDATE(1),.FILE_SERVICE_CANDIDATE(1),.FILE_DOCUMENT_SECTOR_STORE(1),.TYPED_HID(1),.CLASSIC_OVERLAY_CANDIDATE(CLASSIC_CANDIDATE),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),.SYSTEM_CLOCK_HZ(45000000),.NATIVE_FONT_FILE(FONT_FILE)) dut(
  .CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pixel),.CLOCK_720P_LOCKED(1'b1),
  .KEY(board_key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
  .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),
  .CLASSIC_HOST_HOLD(1'b1),.CLASSIC_LOAD_CMD(5'd16),.CLASSIC_LOAD_PAGES(4'd1),.CLASSIC_LOAD_ADDR(17'd0),.CLASSIC_LOAD_DATA(16'hbeef),.CLASSIC_ROM_TRUSTED(1'b1),.CLASSIC_HID_KEY(16'h0058),.CLASSIC_HID_VALID(1'b1),
  .OVERLAY_HOST_HOLD(hold),.OVERLAY_LOAD_CMD(load_cmd),.OVERLAY_LOAD_PAGES(4'd1),.OVERLAY_LOAD_ADDR(load_addr),.OVERLAY_LOAD_DATA(load_data),.OVERLAY_IMAGE_READY(ready),.OVERLAY_CPU_BLOCKED(blocked),.OVERLAY_LOAD_ACTIVE(active),.OVERLAY_VERIFY_PENDING(verify_pending),.OVERLAY_LOADER_FAULT(loader_fault),.OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),.OVERLAY_PUBLISHED_PAGES(pages),.FILE_ROM_TRUSTED(1'b0),.FILE_H_CLK(clk),.FILE_H_ACCESS(1'b0),.FILE_OWNER_ENABLED(1'b0),.FILE_DOC_CODE_PROTECTED(1'b0),.HID_KEY(key),.HID_MOUSE_PACKED(mouse_packed),.HID_MOUSE_SEQUENCE(mouse_sequence),.HID_MOUSE_VALID(mouse_valid));
 integer checks=0;
 task tick;@(posedge clk);#1;endtask
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s PC=%h RAM=%h,%h,%h,%h,%h",msg,dut.cpu_pc,dut.ram_inst.ram[32],dut.ram_inst.ram[33],dut.ram_inst.ram[34],dut.ram_inst.ram[35],dut.ram_inst.ram[36]);checks++;endtask
 task host(input [4:0] a,input [31:0] v);@(negedge clk);ha=a;hd=v;hw=1;tick;@(negedge clk);hw=0;endtask
 task load(input [4:0] c,input [16:0] a,input [15:0] val);@(negedge clk);load_cmd=c;load_addr=a;load_data=val;tick;endtask
 reg [15:0] rom[0:32767];
 task typed(input [4:0] a,input [31:0] val);@(negedge clk);address=a;wdata=val;accept=1;write_en=1;tick;@(negedge clk);accept=0;write_en=0;endtask
 task check_ram(input [15:0] k,x,y,btn,input logic valid);repeat(180)tick;ck(dut.ram_inst.ram[32]===k,"native guest KBD read");ck(dut.ram_inst.ram[33]===x,"native guest mouse X read");ck(dut.ram_inst.ram[34]===y,"native guest mouse Y read");ck(dut.ram_inst.ram[35]===btn,"native guest mouse buttons read");ck(dut.ram_inst.ram[36][15:14]==={1'b1,valid},"native guest atomic mouse metadata");endtask
 initial begin
  repeat(10)tick;@(negedge clk);board_key[0]=1;repeat(10)tick;
  ck(dut.hack_plus&&blocked,"fixture boot hold");
  for(integer n=0;n<32768;n++)rom[n]=0;
  // Loop: actual CPU reads each mapped input and stores its result in RAM.
  for(integer n=0;n<5;n++)begin
   rom[4*n]=n==0?16'h6000:16'(16'h6440+n-1);rom[4*n+1]=16'hfc10;
   rom[4*n+2]=16'(32+n);rom[4*n+3]=16'he308;
  end
  rom[20]=0;rom[21]=16'hea87;
  load(1,0,0);
  for(integer n=0;n<32768;n++)load(2,17'(n),rom[n]);
  ck(written==32768&&blocked&&!ready,"direct fixture writes remain held");
  for(integer n=0;n<32768;n++)begin load(4,17'(n),rom[n]);load(0,0,0);end
  ck(verified==32768&&!loader_fault,"direct fixture verified");
  load(8,0,0);load(0,0,0);ck(ready&&blocked&&pages==1,"verified single-page fixture held");
  @(negedge clk);hold=0;repeat(10)tick;check_ram(0,0,0,0,0);
  host(5,90);check_ram(0,0,0,0,0);
  @(negedge clk);permit=1;repeat(6)tick;
  typed(25,65);typed(27,32'h101);typed(26,32'ha6880401);typed(27,32'h202);
  check_ram(65,1,1,16'h8001,1);
  host(5,90);host(6,123);host(7,234);host(8,3);check_ram(65,1,1,16'h8001,1);
  typed(25,0);typed(27,32'h301);check_ram(0,1,1,16'h8001,1);
  @(negedge clk);permit=0;#1;ck(key==0&&!mouse_valid,"authority withdrawal neutral at gate");check_ram(0,0,0,0,0);
  @(negedge clk);permit=1;repeat(6)tick;typed(25,66);typed(27,32'h401);check_ram(0,0,0,0,0);
  $display("PASS native Hack+ actual guest HID %0d checks, 45 MHz and native 720p source fixture",checks);$finish;
 end
 initial begin #10000000;$fatal(1,"watchdog");end
endmodule
