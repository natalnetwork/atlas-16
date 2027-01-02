`timescale 1ns/1ps
// Actual synchronous full protected ROM overlay + native page validator.
// No file service, video, authorization or physical device port.
module tb_atlas_native_office_dialog_page #(
 parameter integer ENTRY=-1,RETURN_PC=-1
);
 logic clk=0,rst=1,run_cpu=0,store_hold=1;
 logic [15:0] rom[0:90111],ram[0:16383],initial_ram[0:16383],page[0:103];
 wire [14:0] pc;wire [15:0] addr,dout,insn,verified_data;
 wire we,retire,ri,wi,image_ready,store_blocked,load_active,store_fault,selector_fault;
 wire [2:0] sel;wire [16:0] written_words,verified_words;wire [3:0] published_pages;
 logic [4:0] load_cmd=0;logic [16:0] load_addr=0;logic [15:0] load_data=0;
 wire [15:0] local_data=addr<16384?ram[addr]:16'hxxxx;
 atlas_instruction_overlay #(.MAX_PAGES(8)) iram(.clk(clk),.rst(rst),.cpu_reset(1'b0),.hack_plus(1'b1),.host_hold(store_hold),
  .load_cmd(load_cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(image_ready),.cpu_blocked(store_blocked),
  .load_active(load_active),.loader_fault(store_fault),.written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_data),.published_pages(published_pages),
  .pc(pc),.instruction(insn),.selector_write(1'b0),.selector_wdata(16'd0),.selected_page(sel),.selector_fault(selector_fault),
  .irq_context_valid(1'b0),.irq_request(1'b0),.irq_vector(15'd0));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1)) dut(.clk(clk),.rst(rst),.hold(!run_cpu||store_blocked),.instruction(insn),.mem_in(local_data),.mem_out(dout),.mem_addr(addr),.mem_write(we),.pc(pc),.retire(retire),.mem_read_intent(ri),.mem_write_intent(wi),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 reg [1023:0] romfile,fixture;
 int checks=0,clocks=0,cases=0,retired=0,f,i,j,rc,want,owner,profile,mode,bank,key,keyseq,lo,hi,first,k;
 logic [15:0] word;
 task tick;begin #1;clk=1;#1;clk=0;#1;clocks++;end endtask
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s case %0d PC=%0d addr=%0d",msg,cases,pc,addr);checks++;end endtask
 always @(posedge clk)if(!rst&&retire)begin
  retired<=retired+1;
  if(ri&&!we)ck((addr>=3616&&addr<=3731)||addr==3610||addr==3611||addr==2805||addr==2806||addr==25||addr==156,"read-only page/scope");
  if(we)begin ck(addr>=3724&&addr<=3730,"validator scratch only");ram[addr]<=dout;end
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture))$fatal;
  ck(ENTRY>=24576&&RETURN_PC>=24576,"page0 labels");
  $readmemh(romfile,rom);f=$fopen(fixture,"r");if(!f)$fatal;
  for(i=0;i<16384;i++)ram[i]=0;
  repeat(4)tick;rst=0;repeat(2)tick;load_cmd=1;tick;ck(load_active,"overlay begin");
  for(i=0;i<90112;i++)begin load_cmd=2;load_addr=i;load_data=rom[i];tick;end
  ck(written_words==90112&&!store_fault,"load all words");
  for(i=0;i<90112;i++)begin load_cmd=4;load_addr=i;load_data=rom[i];tick;load_cmd=0;tick;ck(verified_data===rom[i],"exact readback");end
  load_cmd=8;tick;load_cmd=0;ck(image_ready&&published_pages==8&&verified_words==90112&&!store_fault&&sel==0,"publish image");
  store_hold=0;tick;
  rc=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d",want,owner,profile,mode,bank,key,keyseq,lo,hi,first);
  while(rc==10)begin
   for(i=0;i<16384;i++)ram[i]=16'h2468;
   for(i=0;i<104;i++)begin if($fscanf(f,"%h",word)!=1)$fatal;ram[3616+i]=word;end
   ram[3610]=owner;ram[3611]=owner;ram[2805]=mode;ram[2806]=bank;ram[25]=key;ram[156]=keyseq;
   ram[3720]=lo;ram[3721]=hi;ram[3722]=first;ram[3723]=profile;ram[3731]=RETURN_PC;
   for(i=0;i<16384;i++)initial_ram[i]=ram[i];
   force dut.reg_pc=ENTRY[14:0];tick;release dut.reg_pc;tick;ck(pc==ENTRY,"cold PC fixture");
   run_cpu=1;k=0;while(pc!=RETURN_PC&&k<15000)begin tick;k++;end
   ck(k<15000&&ram[3724]==want,"exact native validation status");run_cpu=0;tick;
   for(i=0;i<16384;i++)if(i<3724||i>3730)ck(ram[i]===initial_ram[i],"immutable memory outside scratch");
   ck(sel==0&&!selector_fault&&!store_fault,"protected overlay unchanged");
   cases++;
   rc=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d",want,owner,profile,mode,bank,key,keyseq,lo,hi,first);
  end
  ck(cases>=12,"complete vector set");$fclose(f);
  $display("PASS full protected ROM dialog page: %0d cases, %0d checks, %0d retires, %0d clocks",cases,checks,retired,clocks);$finish;
 end
endmodule
