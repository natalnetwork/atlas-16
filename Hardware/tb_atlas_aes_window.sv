// AES2a: synchronous Hack+ CPU and ROM, isolated Window table fixture.
`timescale 1ns/1ps
module tb_atlas_aes_window;
 logic clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] inst,addr,data;
 wire ri,wi,retire,we,valid;
 reg [15:0] ram[0:16383],ram_data=0,request[0:8],want[0:20],table_want[0:63];
 integer f,seqs,seq,call,gen,active,n,j,return_pc,cycles,total=0,total_calls=0,retired=0,checks=0,table_writes=0,accepted=0,max_call=0,tmp_word;
 reg [1023:0] romfile,fixture;
 hack_rom rom (.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
 hack_cpu #(.SYNC_ROM(1)) cpu(.clk(clk),.rst(rst),.hold(1'b0),.instruction(inst),.mem_in(ram_data),
  .mem_out(data),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),
  .mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input logic good,input string msg);begin checks++;if(good!==1'b1)$fatal(1,"%s seq=%0d call=%0d pc=%0d addr=%0d",msg,seq,call,pc,addr);end endtask
 wire table_addr=addr>=512&&addr<=575;
 always @(posedge clk)begin
  if(addr<16384)ram_data<=ram[addr];else ram_data<=16'hxxxx;
  if(!rst&&retire)begin
   retired++;
   if(ri)ck((addr>=32&&addr<=61)||(addr>=80&&addr<=99)||table_addr,"local read bound");
   if(wi)begin
    ck(we&&((addr>=41&&addr<=61)||(addr>=80&&addr<=99)||table_addr),"local write bound");
    if(table_addr||addr==60||addr==61)begin ck(accepted==1,"only accepted request writes object state");table_writes++;end
    ram[addr]<=data;
   end
  end
  if(!rst&&!retire)ck(!we,"no write without retire");
 end
 initial begin
  if(!$value$plusargs("rom=%s",romfile)||!$value$plusargs("fixture=%s",fixture)||!$value$plusargs("return_pc=%d",return_pc))$fatal(1,"args");
  $readmemh(romfile,rom.rom_mem);f=$fopen(fixture,"r");if(!f||$fscanf(f,"%d",seqs)!=1)$fatal(1,"fixture");
  for(seq=0;seq<seqs;seq++)begin
   for(j=0;j<16384;j++)ram[j]=16'hdead;
   if($fscanf(f,"%d %d %d",gen,active,n)!=3)$fatal(1,"sequence");ram[60]=gen;ram[61]=active;
   for(j=0;j<64;j++)begin if($fscanf(f,"%h",tmp_word)!=1)$fatal(1,"initial record");ram[512+j]=tmp_word;end
   for(call=0;call<n;call++)begin
    for(j=0;j<9;j++)begin if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");ram[32+j]=request[j];end
    for(j=0;j<21;j++)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"state");
    for(j=0;j<64;j++)if($fscanf(f,"%h",table_want[j])!=1)$fatal(1,"table");
    accepted=want[0]==1;rst=1;tick;rst=0;cycles=0;
    while(pc!==return_pc&&cycles<20000)begin tick;cycles++;end
    ck(pc==return_pc,"bounded return");
    for(j=0;j<21;j++)begin if(ram[41+j]!==want[j])$fatal(1,"state mismatch seq %0d call %0d word %0d actual %h expected %h",seq,call,j,ram[41+j],want[j]);checks++;end
    for(j=0;j<64;j++)begin if(ram[512+j]!==table_want[j])$fatal(1,"record mismatch seq %0d call %0d word %0d",seq,call,j);checks++;end
    for(j=0;j<9;j++)ck(ram[32+j]===request[j],"request unchanged");
    if(cycles>max_call)max_call=cycles;total+=cycles;total_calls++;
   end
  end
  $display("PASS native Window RTL %0d calls, %0d checks, %0d retires, %0d clocks, %0d object writes, max %0d clocks",total_calls,checks,retired,total,table_writes,max_call);$finish;
 end
endmodule
