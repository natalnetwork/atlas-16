`timescale 1ns/1ps
// Exact linked overlay and actual synchronous CPU, only the scheduler hop.
// No scheduler authority: an explicit token fixture tests branch logic.
// No native cold grant, AFSB request, data/file or physical action.
module tb_atlas_native_office_save_scheduler_fit #(
 parameter integer READ_PC=-1,ENTRY_PC=-1,SAVE_PC=-1,BASE=-1
);
 logic clk=0,rst=1,run_cpu=0,store_hold=1;
 logic [15:0] rom[0:90111];
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire [14:0] pc;wire [15:0] insn,data,addr,dout,verified_data,selector_data;
 wire image_ready,store_blocked,load_active,store_fault,selector_fault,retire,ri,wi,we;
 wire [2:0] selected;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),
  .verified_read_data(verified_data),.published_pages(published_pages),.pc(pc),.instruction(insn),
  .selector_write(1'b0),.selector_wdata(16'd0),.selector_rdata(selector_data),.selected_page(selected),
  .selector_fault(selector_fault),.irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked),.instruction(insn),
  .mem_in(data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),
  .mem_read_intent(ri),.mem_write_intent(wi),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 logic [15:0] token=0;
 assign data=addr==BASE?token:16'd0;
 int checks=0,retires=0,reads=0,keyboard=0,i,steps,case_id;
 reg [4095:0] rompath;
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input bit value,input string msg);if(value!==1'b1)$fatal(1,"%s pc=%d token=%h",msg,pc,token);else checks++;endtask
 always @(posedge clk)if(retire)begin
  ck(run_cpu&&!we,"no native RAM/file write before gate entry");retires++;
  if(pc==READ_PC)begin
   ck(ri&&!wi&&addr==BASE&&data==token,"actual exact typed status read");reads++;
  end
  if(ri&&addr==24576)begin ck(token!=1&&token!=16'hffff&&pc==READ_PC+8,"no exact token returns to ordinary key read");keyboard++;end
 end
 initial begin
  if(!$value$plusargs("rom=%s",rompath)||!$value$plusargs("case=%d",case_id))$fatal;
  token=16'(case_id);
  $readmemh(rompath,rom);repeat(4)tick;rst=0;tick;
  load_cmd=1;tick;ck(load_active,"opened actual overlay load");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"all words loaded");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact overlay readback");end
  load_cmd=8;tick;load_cmd=0;store_hold=0;tick;ck(image_ready&&written_words==90112&&verified_words==90112&&published_pages==8&&selected==0,"exact publish");
  // Only ordinary scheduler PC fixture. The token is deliberately
  // supplied by this bench; no actual grant or entry function is run.
  force dut.reg_pc=15'(READ_PC-1);tick;release dut.reg_pc;tick;ck(pc==READ_PC-1,"ordinary scheduler entry fixture");
  run_cpu=1;steps=0;while(pc!=ENTRY_PC&&pc!=SAVE_PC&&!keyboard&&steps<40)begin tick;steps++;end
  run_cpu=0;ck(steps<40&&reads==1,"one token read");
  if(token==1)ck(pc==ENTRY_PC&&keyboard==0&&retires==6,"only exact OPEN token branches");
  else if(token==16'hffff)ck(pc==SAVE_PC&&keyboard==0&&retires==8,"only exact SAVE token branches");
  else ck(keyboard==1&&pc==READ_PC+9&&retires==(token==0?6:10),"invalid/no token stays in keyboard path");
  $display("PASS fixed-token CPU fit case %0d checks %0d retires %0d",case_id,checks,retires);$finish;
 end
endmodule
