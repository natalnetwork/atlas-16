// Exact synchronous Hack+ CPU, IR2 source, modeled protected data window.
`timescale 1ns/1ps
module tb_atlas_aes_calc_client;
 localparam N=90112, AW=$clog2(N+1);
 logic clk=0,rst=1,cpu_rst=1,host_hold=1,running=0,is_hit=0;
 logic [4:0] cmd=0;logic [AW-1:0] load_addr=0;logic [15:0] load_data=0;
 wire ready,blocked,load_fault,sel_fault,irq_fault,pending_verify;
 wire [AW-1:0] written,verified;wire [3:0] published;wire [2:0] selected;
 wire [15:0] selector,inst,addr,alu;wire [14:0] pc;
 wire valid,ri,wi,retire,we,irq_forward,irq_accept,irq_return_commit,irq_context;
 reg [15:0] image[0:N-1],ram[0:32767],expect_row[0:7];
 reg [1023:0] romfile,fixture;
 integer entry,hit,target,n,hits,i,j,f,sel,orig,word0,checks=0,clocks=0,retires=0,steps,reads=0,select_writes=0,prev_reads,prev_writes,expect_action,expect_error;
 wire [15:0] local_data=addr==16'h64a0 ? selector:ram[addr];
 atlas_instruction_overlay #(.MAX_PAGES(8)) store(.clk(clk),.rst(rst),.cpu_reset(cpu_rst),.hack_plus(1'b1),.host_hold(host_hold),.load_cmd(cmd),.load_pages(4'd8),.load_addr(load_addr),.load_data(load_data),.image_ready(ready),.cpu_blocked(blocked),.load_active(),.verify_pending(pending_verify),.loader_fault(load_fault),.written_words(written),.verified_words(verified),.verified_read_data(),.published_pages(published),.pc(pc),.instruction(inst),.selector_write(we&&addr==16'h64a0),.selector_wdata(alu),.selector_rdata(selector),.selected_page(selected),.irq_context_valid(irq_context),.irq_request(1'b0),.irq_vector(15'b0),.irq_forward(irq_forward),.irq_fault(irq_fault),.selector_fault(sel_fault));
 hack_cpu #(.SYNC_ROM(1),.STALLABLE(1),.IRQ_EXT(1)) cpu(.clk(clk),.rst(blocked|cpu_rst),.hold(1'b0),.instruction(inst),.mem_in(local_data),.mem_out(alu),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),.mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b1),.irq_valid(irq_forward),.irq_vector(15'b0),.irq_accept(irq_accept),.irq_return_request(1'b0),.irq_return_commit(irq_return_commit),.irq_context_valid(irq_context));
 task ck(input logic ok,input string what);checks++;if(ok!==1'b1)$fatal(1,"%s row=%0d hit=%0d PC=%0d sel=%0d addr=%0d",what,i,is_hit,pc,selected,addr);endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task command(input [4:0] op,input [AW-1:0] a,input [15:0] d);begin cmd=op;load_addr=a;load_data=d;tick;end endtask
 always @(posedge clk) if(running)begin
  clocks++;if(retire)begin retires++;ck(pc<24576&&inst===image[pc], "exact resident mapper word");
   if(ri&&addr>=28672)begin
    ck((!is_hit&&addr>=28676&&addr<28684)||(is_hit&&addr>=28672&&addr<28716&&ram[25648]==16594), "protected bounded record read");reads++;
   end
  end
  if(we)begin
   ck((addr>=3051&&addr<=3060)||(is_hit&&(addr==14079||addr==3102||addr==25648||addr==3042||addr==3043||addr==3047||addr==3048)), "only record or hit scratch/checked selector store");
   if(addr==25648)begin ck(alu==16594||alu==orig,"select/readback/restore only");select_writes++;end
   ram[addr]<=alu;
  end
 end
 task setup;
 begin
  cpu_rst=1;tick;cpu_rst=0;
  // Only test-local regions may contain data; all unrelated addresses
  // are poisoned, writes are independently checked above.
  for(j=0;j<32768;j++)ram[j]=16'hdead;
  if($fscanf(f,"%h %h %h %h %h %h",sel,ram[14109],ram[14462],ram[9905],ram[3724],ram[3706])!=6)$fatal(1,"scope");
  orig=16401;ram[25648]=orig;ram[3059]=target;ram[3047]=28676;ram[14081]=target;ram[3102]=0;
  store.bank=sel;cpu.reg_pc=is_hit?hit:entry;cpu.reg_d=16'hbeef;cpu.reg_a=0;cpu.execute_phase=0;
  prev_reads=reads;prev_writes=select_writes;steps=0;
 end endtask
 task execute;
 begin
  running=1;while(pc!==target&&steps<5000&&!sel_fault&&!irq_fault)begin tick;steps++;end
  running=0;ck(pc==target&&!sel_fault&&!irq_fault&&steps<5000&&selected==sel&&ram[25648]==orig,"bounded exact selector and return");
 end endtask
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("entry=%d",entry)||!$value$plusargs("hit=%d",hit)||!$value$plusargs("target=%d",target))$fatal(1,"args");
  $readmemh(romfile,image);tick;rst=0;command(1,0,0);
  for(j=0;j<N;j++)begin command(2,j,image[j]);ck(written==j+1&&!ready,"loaded");end
  for(j=0;j<N;j++)begin command(4,j,image[j]);ck(pending_verify,"verify pending");command(0,0,0);ck(verified==j+1&&!pending_verify&&!ready,"verified");end
  command(8,0,0);ck(ready&&blocked&&published==8&&!load_fault,"exact publication");cmd=0;host_hold=0;
  f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d %d",n,hits)!=2)$fatal(1,"fixture");
  for(i=0;i<n;i++)begin
   setup;
   for(j=0;j<8;j++)begin if($fscanf(f,"%h",word0)!=1)$fatal(1,"raw record");ram[28676+j]=word0;end
   for(j=0;j<8;j++)begin if($fscanf(f,"%h",word0)!=1)$fatal(1,"expected record");expect_row[j]=word0;end
   execute;
   for(j=0;j<8;j++)ck(ram[3051+j]===expect_row[j],"exact checked mapped record");
   ck(reads-prev_reads==8&&select_writes==prev_writes,"read each original record once, no selector writes");
  end
  is_hit=1;
  for(i=0;i<hits;i++)begin
   setup;
   if($fscanf(f,"%h %h %h %h %h",ram[14076],ram[14077],ram[2806],expect_action,expect_error)!=5)$fatal(1,"hit");
   ram[28672]=5;ram[28673]=9;ram[28674]=0;ram[28675]=2;
   for(j=0;j<40;j++)begin if($fscanf(f,"%h",word0)!=1)$fatal(1,"frame");ram[28676+j]=word0;end
   execute;
   ck(ram[14079]==expect_action&&ram[3102]==expect_error,"native hit action and error");
   ck(select_writes-prev_writes==((ram[2806]==0)?2:0),"closed selector transaction");
   if(ram[2806]!=0)ck(reads==prev_reads,"invalid frame selector no read");
  end
  $display("PASS native Calc %0d records %0d hits %0d checks %0d retires %0d clocks %0d reads %0d selector writes",n,hits,checks,retires,clocks,reads,select_writes);$finish;
 end
endmodule
