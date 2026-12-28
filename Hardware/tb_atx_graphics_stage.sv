`timescale 1ns/1ps
// Actual guest stage-only ROM on real Hack CPU. No external MMIO.
// Every read/write is confined to existing ATX ranges and new queue.
module tb_atx_graphics_stage #(parameter ROM_WORDS=1000);
 reg clk=0,rst=1;wire[14:0] pc;wire[15:0] addr,dataout;wire write_enable;
 reg[15:0] rom[0:ROM_WORDS-1],ram[0:16383];
 wire[15:0] insn=rom[pc],datain=addr<16384?ram[addr]:16'hxxxx;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(insn),.mem_in(datain),.mem_out(dataout),.mem_addr(addr),.mem_write(write_enable),.pc(pc));
 integer n,f,rc,i,j,k,limit,cycles,total,checks=0;
 integer size_bytes,word_count,expected_status,expected_value,expected_len,expected_steps,expected_count;
 reg[15:0] word;
 task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
 always @(posedge clk)if(!rst)begin
  if(insn[15]&&insn[12])begin
   if(!(addr==44||addr==131||(addr>=4096&&addr<limit)||(addr>=9216&&addr<9664)||(addr>=13800&&addr<=13969)))
    $fatal(1,"stage read outside bounds %h PC=%h",addr,pc);
   checks=checks+1;
  end
  if(write_enable)begin
   if(!((addr>=9217&&addr<9664)||(addr>=13800&&addr<=13969)))$fatal(1,"stage write outside bounds %h PC=%h",addr,pc);
   ram[addr]<=dataout;checks=checks+1;
  end
 end
 initial begin
  $readmemh("stage.hex",rom);f=$fopen("stage.vec","r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"fixture");
  for(j=0;j<16384;j=j+1)ram[j]=16'hdead;
  total=0;
  for(i=0;i<n;i=i+1)begin
   rc=$fscanf(f,"%d %d %d %d %d %d %d",size_bytes,word_count,expected_status,expected_value,expected_len,expected_steps,expected_count);
   if(rc!=7||word_count<0||word_count>2048||expected_len<0||expected_len>256||expected_count<0||expected_count>32)$fatal(1,"fixture header %d",i);
   ram[44]=12;ram[131]=size_bytes;ram[9216]=2;limit=4096+word_count;
   for(j=0;j<word_count;j=j+1)begin if($fscanf(f,"%h",word)!=1)$fatal(1,"image");ram[4096+j]=word;end
   rst=1;pulse();rst=0;cycles=0;
   while(pc!==2&&cycles<1200000)begin pulse();cycles=cycles+1;end
   if(pc!==2)$fatal(1,"stage timeout case %d",i);total=total+cycles;
   if(ram[9217]!==expected_status||ram[9218]!==expected_value||ram[9219]!==expected_len||ram[9220]!==expected_steps)
    $fatal(1,"ATX outputs case=%d status=%h/%h value=%h/%h len=%h/%h steps=%h/%h",i,ram[9217],expected_status,ram[9218],expected_value,ram[9219],expected_len,ram[9220],expected_steps);
   checks=checks+4;
   if(ram[13960]!==expected_count||ram[13963]!==16'(expected_count!=0))$fatal(1,"queue metadata case=%d count=%h committed=%h",i,ram[13960],ram[13963]);
   checks=checks+2;
   for(k=0;k<expected_len;k=k+1)begin if($fscanf(f,"%h",word)!=1||ram[9408+k]!==word)$fatal(1,"console case=%d byte=%d",i,k);checks=checks+1;end
   for(k=0;k<expected_count*5;k=k+1)begin if($fscanf(f,"%h",word)!=1||ram[13800+k]!==word)$fatal(1,"batch case=%d item=%d got=%h expected=%h",i,k,ram[13800+k],word);checks=checks+1;end
  end
  $fclose(f);$display("PASS actual ATX graphics stage CPU RTL %0d cases, %0d retired instructions, %0d assertions",n,total,checks);$finish;
 end
endmodule
