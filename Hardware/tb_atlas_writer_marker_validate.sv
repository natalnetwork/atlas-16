`timescale 1ns/1ps
// Pure actual Hack RTL marker validation, no external bus.
module tb_atlas_writer_marker_validate #(parameter ROM_WORDS=256,CASES=1);
 reg clk=0,rst=1;always #10 clk=~clk;
 reg [15:0] rom[0:ROM_WORDS-1],ram[0:17];reg [15:0] vectors[0:CASES*17-1];
 wire [14:0] pc;wire [15:0] mem_addr,mem_out;wire mem_write,mem_read_intent;
 wire [15:0] mem_in=(mem_addr>=12500&&mem_addr<=12517)?ram[mem_addr-12500]:16'b0;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(rom[pc]),.mem_in(mem_in),.mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.mem_read_intent(mem_read_intent),.pc(pc));
 integer checks=0,steps=0,max_steps=0;
 always @(posedge clk)if(!rst)begin
    if(mem_read_intent)begin if(mem_addr<12500||mem_addr>12517)$fatal(1,"unexpected marker read %h PC=%h",mem_addr,pc);checks++;end
    if(mem_write)begin if(mem_addr<12517||mem_addr>12517)$fatal(1,"unexpected marker write %h PC=%h",mem_addr,pc);ram[mem_addr-12500]<=mem_out;checks++;end
 end
 initial begin
    $readmemh("marker.hex",rom);$readmemh("cases.hex",vectors);
    for(integer c=0;c<CASES;c=c+1)begin
      @(negedge clk);rst=1;for(integer j=0;j<18;j++)ram[j]=16'hbeef;
      ram[0]=16'd2;for(integer j=0;j<16;j++)ram[j+1]=vectors[c*17+j];
      repeat(3)@(negedge clk);rst=0;steps=0;
      while(pc!=2&&steps<500)begin @(negedge clk);steps=steps+1;end
      if(pc!==2)$fatal(1,"marker validator timeout case=%d PC=%h",c,pc);
      if(steps>max_steps)max_steps=steps;
      if(ram[0]!==16'd2)$fatal(1,"return pointer corrupted");checks++;
      for(integer j=0;j<16;j++)begin if(ram[j+1]!==vectors[c*17+j])$fatal(1,"input corruption case=%d field=%d",c,j);checks++;end
      for(integer j=0;j<1;j++)begin if(ram[17+j]!==vectors[c*17+16+j])$fatal(1,"marker case=%d field=%d got=%h expected=%h",c,j,ram[17+j],vectors[c*17+16+j]);checks++;end
    end
    $display("PASS actual Hack RTL marker validation %0d cases, %0d checks, max %0d clocks",CASES,checks,max_steps);$finish;
 end
 initial begin #200000000;$fatal(1,"marker validator timeout");end
endmodule
