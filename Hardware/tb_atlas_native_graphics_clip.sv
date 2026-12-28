`timescale 1ns/1ps
// Same assembled pure-word helper executed by real Hack RTL; no
// DDR/MMIO fixture or forced CPU results. Memory writes are bounded.
module tb_atlas_native_graphics_clip #(parameter ROM_WORDS=256, CASES=279);
 reg clk=0,rst=1;always #10 clk=~clk;
 reg [15:0] rom[0:ROM_WORDS-1],ram[0:14];
 reg [15:0] vectors[0:CASES*13-1];
 wire [14:0] pc;wire [15:0] mem_addr,mem_out;wire mem_write;
 wire [15:0] mem_in=(mem_addr>=13700&&mem_addr<=13714)?ram[mem_addr-13700]:16'b0;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(rom[pc]),.mem_in(mem_in),
     .mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.pc(pc));
 integer checks=0,steps=0,max_steps=0;
 always @(posedge clk)if(!rst&&mem_write)begin
    if(mem_addr<13705||mem_addr>13714)$fatal(1,"unexpected write %h PC=%h",mem_addr,pc);
    ram[mem_addr-13700]<=mem_out;checks=checks+1;
 end
 initial begin
    $readmemh("clip.hex",rom);$readmemh("cases.hex",vectors);
    for(integer c=0;c<CASES;c=c+1)begin
      @(negedge clk);rst=1;
      for(integer j=0;j<15;j=j+1)ram[j]=16'hface;
      for(integer j=0;j<5;j=j+1)ram[j]=vectors[c*13+j];
      repeat(3)@(negedge clk);rst=0;steps=0;
      while(pc!=6 && steps<18000)begin @(negedge clk);steps=steps+1;end
      if(pc!==6)$fatal(1,"helper timeout case=%d PC=%h",c,pc);
      if(steps>500)$fatal(1,"clip exceeds 500-cycle test budget");
      if(steps>max_steps)max_steps=steps;
      for(integer j=0;j<5;j=j+1)begin
        if(ram[j]!==vectors[c*13+j])$fatal(1,"input corruption case=%d field=%d",c,j);
        checks=checks+1;
      end
      for(integer j=0;j<8;j=j+1)begin
        if(ram[6+j]!==vectors[c*13+5+j])$fatal(1,"clip/address case=%d field=%d got=%h expected=%h",c,j,ram[6+j],vectors[c*13+5+j]);
        checks=checks+1;
      end
    end
    $display("PASS actual Hack RTL graphics clip %0d cases, %0d assertions, max %0d clocks",CASES,checks,max_steps);$finish;
 end
 initial begin #100000000;$fatal(1,"RTL clip suite timeout");end
endmodule
