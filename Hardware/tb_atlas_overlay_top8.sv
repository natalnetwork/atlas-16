// Real system top, 4/8-bank logical profiles. No physical I/O binding.
`timescale 1ns/1ps
module tb_atlas_overlay_top8 #(parameter integer PAGES=8);
 localparam integer WORDS=24576+8192*PAGES;
 localparam integer AW=$clog2(WORDS+1), PW=$clog2(PAGES+1), BW=$clog2(PAGES);
 logic clk=0; always #10 clk=~clk;
 logic [1:0] key=2'b10; logic [3:0] sw=1;
 logic hold=1;
 logic [4:0] cmd=0;
 logic [PW-1:0] count=PAGES;
 logic [AW-1:0] addr=0;
 logic [15:0] data=0;
 wire ready,blocked,active,pending,load_fault,select_fault,irq_fault,trap;
 wire [AW-1:0] written,verified;
 wire [PW-1:0] published;
 wire [BW-1:0] selected;
 wire [15:0] readback;
 tri [15:0] dq;
 atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(PAGES)) dut(
  .CLOCK_50(clk),.KEY(key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
  .SDRAM_DQ(dq),.HPS_LW_ADDR(5'd0),.HPS_LW_WDATA(32'd0),.HPS_LW_WRITE(1'b0),.HPS_LW_READ(1'b0),
  .OVERLAY_HOST_HOLD(hold),.OVERLAY_LOAD_CMD(cmd),.OVERLAY_LOAD_PAGES(count),
  .OVERLAY_LOAD_ADDR(addr),.OVERLAY_LOAD_DATA(data),.OVERLAY_IMAGE_READY(ready),
  .OVERLAY_CPU_BLOCKED(blocked),.OVERLAY_LOAD_ACTIVE(active),.OVERLAY_VERIFY_PENDING(pending),
  .OVERLAY_LOADER_FAULT(load_fault),.OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),
  .OVERLAY_VERIFIED_DATA(readback),.OVERLAY_PUBLISHED_PAGES(published),.OVERLAY_SELECTED_PAGE(selected),
  .OVERLAY_SELECTOR_FAULT(select_fault),.OVERLAY_IRQ_FAULT(irq_fault),.OVERLAY_TRAP(trap));
 logic [15:0] fixture[0:WORDS-1];
 string path;
 integer checks=0,retires=0,selector_writes=0,entries=0,returns=0,last_word=0;
 task ck(input logic ok,input string msg);
  checks++; if(ok!==1'b1)$fatal(1,"%s pc=%h sel=%d count=%d written=%d verified=%d",msg,dut.cpu_pc,selected,published,written,verified);
 endtask
 task tick; @(posedge clk); #1; endtask
 task step(input [4:0] c,input [AW-1:0] a,input [15:0] w);
  @(negedge clk);cmd=c;addr=a;data=w;tick;
 endtask
 always @(posedge clk)begin
  if(blocked)ck(!dut.cpu_retire&&!dut.cpu_mem_write,"held CPU isolated");
  if(dut.cpu_retire)begin
   retires++;
   ck(ready&&dut.cpu_instruction===fixture[dut.cpu_pc+(dut.cpu_pc>=24576 ? 8192*int'(selected):0)],"exact linked fetch");
   if(dut.cpu_pc==15'h7fff)begin last_word++;ck(selected==PAGES-1&&dut.cpu_instruction==16'h1234,"last physical word executed");end
   if(dut.cpu_mem_write&&dut.cpu_mem_addr==16'h64a0)begin
    selector_writes++;
    ck(!dut.per_write&&!dut.bank_owned,"selector isolated from memory/MMIO");
   end
   if(dut.cpu_irq_accept)begin entries++;ck(selected==PAGES-1&&dut.irq_vector<24576,"IRQ final bank");end
   if(dut.cpu_irq_return_commit)begin returns++;ck(selected==PAGES-1,"IRQ return preserves final bank");end
  end
 end
 task full_load(input bit corrupt);
  step(1,0,0);ck(active&&!ready&&blocked,"begin full image");
  for(integer j=0;j<WORDS;j++)begin
   step(2,AW'(j),fixture[j]);ck(written==j+1&&!ready&&blocked,"write full address");
  end
  for(integer j=0;j<WORDS;j++)begin
   step(4,AW'(j),fixture[j]^(corrupt&&j==WORDS-1?16'h1:16'h0));
   ck(pending&&!ready&&blocked,"verify starts");
   step(0,0,0);
   if(corrupt&&j==WORDS-1)ck(load_fault&&!active&&!ready&&blocked,"last word mismatch denies publication");
   else ck(verified==j+1&&readback==fixture[j]&&!ready&&blocked,"exact readback");
  end
  if(!corrupt)begin step(8,0,0);ck(ready&&blocked&&published==PAGES&&!load_fault,"full publication");end
  step(0,0,0);
 endtask
 initial begin
  if(!$value$plusargs("fixture=%s",path))$fatal;
  $readmemh(path,fixture);
  repeat(4)tick; @(negedge clk);key[0]=1;repeat(8)tick;
  ck(dut.hack_plus&&!dut.rst&&blocked&&!ready,"reset");
  full_load(1);full_load(0);
  @(negedge clk);hold=0;
  for(integer i=0;i<80000&&dut.ram_inst.ram[40]!=16'h1234;i++)tick;
  ck(dut.ram_inst.ram[40]==16'h1234,"all program stages and physical last word returned");
  for(integer i=0;i<PAGES;i++)begin
   ck(dut.ram_inst.ram[16+i]==100+i,"bank signature");
   ck(dut.ram_inst.ram[24+i]==i,"selector readback");
  end
  ck(selected==PAGES-1&&selector_writes==PAGES&&!trap&&!select_fault&&!irq_fault,"full selector range");
  ck(last_word==1,"one high-address final retirement");
  ck(entries==1&&returns==1&&dut.ram_inst.ram[32]==PAGES-1,"IRQ preserves final bank");
  @(negedge clk);hold=1;repeat(4)tick;ck(ready&&blocked&&selected==0,"warm held reset");
  @(negedge clk);key[0]=0;repeat(4)tick;ck(!ready&&blocked&&published==0,"board reset revokes");
  $display("PASS top %0d-bank: %0d checks, %0d retirements, %0d selectors, %0d IRQ entries/%0d returns",PAGES,checks,retires,selector_writes,entries,returns);
  $finish;
 end
 initial begin #20000000;$fatal(1,"top test timeout");end
endmodule
