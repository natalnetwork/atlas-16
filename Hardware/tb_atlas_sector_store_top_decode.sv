// Real system-top combinational selection proof. Forced architectural
// state and local peripheral values are directed TEST inputs only.
// Full CPU/sector sequential behavior is checked in separate paired test.
`timescale 1ns/1ps
module tb_atlas_sector_store_top_decode;
 logic clk=0;
 atlas16_top #(.USE_HPS_DDR(1),.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),
    .OVERLAY_SELECTOR_FIXTURE(16'h64a0),.FILE_SERVICE_CANDIDATE(1),.FILE_DOCUMENT_CANDIDATE(1),
    .FILE_DOCUMENT_SECTOR_STORE(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),
    .NATIVE_LITERAL_FONT(1)) core(.CLOCK_50(clk),.KEY(2'b11),.SW(4'd1),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1));
 int checks=0,selected=0;
 logic [15:0] a,w,p;
 task ck(input logic ok,input string text);
  checks++;if(ok!==1'b1)$fatal(1,"%s a=%h addr=%h selected=%b data=%h/%h",text,a,core.cpu_mem_addr,core.sel_storage,core.sector_write_data,core.cpu_mem_out);
 endtask
 initial begin
  // Only test-local state forcing; no hardware authority is exercised.
  force core.rst=0;force core.cpu_rst_combined=0;
  force core.hack_plus=1;force core.cpu_hold=0;
  force core.cpu_inst.execute_phase=1;
  force core.cpu_inst.reg_d=16'hb38e;
  force core.cpu_instruction=16'hfdc8; // M=M+1
  force core.bank_owned=0;force core.overlay_selector_access=0;force core.file_local_write_allow=1;
  force core.file_bulk_rd=16'habcd;force core.file_crc_rd=16'h9876;force core.file_echo_rd=16'hdead;
  ck(core.FILE_CONFIG_VALID,"exact opt-in profile valid");
  for(int n=0;n<32768;n++)begin
   a=16'(n);w=16'(n*791+16'h6bca);force core.cpu_inst.reg_a=a;force core.storage_rd=w;#1;
   ck(core.sel_storage==((n>=16'h6480)&&(n<=16'h6486)),"exact independently expected address selection");
   if(n>=16'h6480&&n<=16'h6486)begin
    selected++;
    ck(core.cpu_mem_in===w,"selected global M equals local sector readback");
    ck(core.storage_mmio.cpu_write===1'b1,"selected actual original write strobe");
    ck(core.sector_write_data===w+16'd1&&core.sector_write_data===core.cpu_mem_out,"local RMW and architectural write agree");
   end else ck(!core.storage_mmio.cpu_write,"no sector write at other address");
  end
  // Probe high A alias, independent A source arithmetic and all write
  // suppressors carried by the ORIGINAL RAM decoder.
  for(int n=0;n<7;n++)begin
   a=16'he480+16'(n);force core.cpu_inst.reg_a=a;force core.storage_rd=16'h3940;#1;
   ck(core.cpu_mem_in===16'h3940&&core.sector_write_data===16'h3941&&core.storage_mmio.cpu_write,"high A address alias RMW");
   force core.cpu_instruction=16'hec08;#1;ck(core.sector_write_data===a&&core.cpu_mem_out===a,"pure A uses full high bit");
   force core.cpu_instruction=16'hfdc8;
   force core.bank_owned=1;#1;ck(!core.storage_mmio.cpu_write,"bank blocks write");force core.bank_owned=0;
   force core.overlay_selector_access=1;#1;ck(!core.storage_mmio.cpu_write,"overlay blocks write");force core.overlay_selector_access=0;
   force core.file_local_write_allow=0;#1;ck(!core.storage_mmio.cpu_write,"code guard gate unchanged");force core.file_local_write_allow=1;
   force core.cpu_hold=1;#1;ck(!core.storage_mmio.cpu_write,"hold blocks retirement");force core.cpu_hold=0;
   force core.cpu_rst_combined=1;#1;ck(!core.storage_mmio.cpu_write,"CPU reset blocks retirement");force core.cpu_rst_combined=0;
   force core.rst=1;#1;ck(!core.storage_mmio.cpu_write,"system reset blocks write");force core.rst=0;
   force core.hack_plus=0;#1;ck(!core.storage_mmio.cpu_write,"Classic cannot use sector");force core.hack_plus=1;
  end
  // Actual unrelated protected read operand still responds, but the
  // new sector cone does NOT depend on it. No sector write accepted.
  a=16'h66d0;force core.cpu_inst.reg_a=a;force core.cpu_instruction=16'hfc08;#1;
  p=core.sector_write_data;force core.file_echo_rd=16'hcafe;#1;
  ck(core.cpu_mem_in===16'hcafe&&core.cpu_mem_out===16'hcafe,"ordinary protected file mux unchanged");
  ck(core.sector_write_data===p&&!core.storage_mmio.cpu_write,"dedicated value independent of protected read data");
  ck(selected==7,"all seven sector registers covered");
  $display("PASS actual top sector decode %0d checks, %0d sector addresses",checks,selected);$finish;
 end
endmodule
