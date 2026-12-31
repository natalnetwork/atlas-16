// AES2b: synchronous native Window/drag CPU, independent state vectors.
`timescale 1ns/1ps
module tb_atlas_aes_window_drag;
 logic clk=0,rst=1;
 wire [14:0] pc;
 wire [15:0] inst,addr,data;
 wire ri,wi,retire,we,valid;
 reg [15:0] ram[0:16383],ram_data=0,request[0:11],want[0:20],table_want[0:63],cap_want[0:15];
 integer f,seqs,seq,call,gen,active,n,j,return_pc,cycles,total=0,total_calls=0,retired=0,checks=0,table_writes=0,cap_writes=0,may_write_table=0,max_call=0,tmp_word;
 reg [1023:0] romfile,fixture;
 hack_rom rom (.clk(clk),.pc(pc),.instruction(inst),.wr_addr(15'h0),.wr_data(16'h0),.wr_en(1'b0));
 hack_cpu #(.SYNC_ROM(1)) cpu(.clk(clk),.rst(rst),.hold(1'b0),.instruction(inst),.mem_in(ram_data),
  .mem_out(data),.mem_addr(addr),.mem_write(we),.instruction_valid(valid),.mem_read_intent(ri),
  .mem_write_intent(wi),.retire(retire),.pc(pc),.irq_mode(1'b0),.irq_valid(1'b0),.irq_vector(15'd0),.irq_return_request(1'b0));
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input logic good,input string msg);begin checks++;if(good!==1'b1)$fatal(1,"%s seq=%0d call=%0d pc=%0d addr=%0d",msg,seq,call,pc,addr);end endtask
 wire table_addr=addr>=512&&addr<=575;
 wire capture_addr=addr>=64&&addr<=79;
 always @(posedge clk)begin
  if(addr<16384)ram_data<=ram[addr];else ram_data<=16'hxxxx;
  if(!rst&&retire)begin
   retired++;
   if(ri)ck((addr>=32&&addr<=99)||(addr>=110&&addr<=119)||table_addr,"local read bound");
   if(wi)begin
    ck(we&&((addr>=41&&addr<=61)||(addr>=64&&addr<=99)||(addr>=111&&addr<=119)||table_addr),"local write bound");
    if(table_addr||addr==60||addr==61)begin ck(may_write_table==1,"only permitted accepted request writes object state");table_writes++;end
    if(capture_addr)begin ck(request[0]>=9&&request[0]<=12,"only drag request writes capture");cap_writes++;end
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
   for(j=0;j<16;j++)begin if($fscanf(f,"%h",tmp_word)!=1)$fatal(1,"initial capture");ram[64+j]=tmp_word;end
   for(call=0;call<n;call++)begin
    for(j=0;j<12;j++)begin
     if($fscanf(f,"%h",request[j])!=1)$fatal(1,"request");
     if(j<9)ram[32+j]=request[j];else if(j<11)ram[62+j-9]=request[j];else ram[110]=request[j];
    end
    for(j=0;j<21;j++)if($fscanf(f,"%h",want[j])!=1)$fatal(1,"state");
    for(j=0;j<64;j++)if($fscanf(f,"%h",table_want[j])!=1)$fatal(1,"table");
    for(j=0;j<16;j++)if($fscanf(f,"%h",cap_want[j])!=1)$fatal(1,"capture");
    may_write_table=want[0]==1&&request[0]!=3&&request[0]!=9&&request[0]!=10&&request[0]!=12&&request[0]!=13&&request[0]!=14;
    rst=1;tick;rst=0;cycles=0;
    while(pc!==return_pc&&cycles<20000)begin tick;cycles++;end
    ck(pc==return_pc,"bounded return");
    for(j=0;j<21;j++)begin if(ram[41+j]!==want[j])$fatal(1,"state mismatch seq %0d call %0d word %0d actual %h expected %h",seq,call,j,ram[41+j],want[j]);checks++;end
    for(j=0;j<64;j++)begin if(ram[512+j]!==table_want[j])$fatal(1,"record mismatch seq %0d call %0d word %0d",seq,call,j);checks++;end
    for(j=0;j<16;j++)begin if(ram[64+j]!==cap_want[j])$fatal(1,"capture mismatch seq %0d call %0d word %0d",seq,call,j);checks++;end
    for(j=0;j<9;j++)ck(ram[32+j]===request[j],"request unchanged");
    ck(ram[62]===request[9]&&ram[63]===request[10]&&ram[110]===request[11],"extended request unchanged");
    if(cycles>max_call)max_call=cycles;total+=cycles;total_calls++;
   end
  end
  $display("PASS native Window drag RTL %0d calls, %0d checks, %0d retires, %0d clocks, %0d object writes, %0d capture writes, max %0d clocks",total_calls,checks,retired,total,table_writes,cap_writes,max_call);$finish;
 end
endmodule
