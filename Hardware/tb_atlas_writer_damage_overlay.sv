`timescale 1ns/1ps
// Actual linked page4 image, synthetic two-instruction call entry only.
module tb_atlas_writer_damage_overlay #(parameter CASES=1,ENTRY=0,RETURN_PC=0);
 reg clk=0,rst=1;always #10 clk=~clk;
 reg [15:0] rom[0:90111],ram[0:210];reg [15:0] vectors[0:CASES*83-1];
 wire [14:0] pc;wire [15:0] mem_addr,mem_out;wire mem_write,mem_read_intent;
 wire [15:0] mem_in=(mem_addr>=5700&&mem_addr<=5910)?ram[mem_addr-5700]:16'b0;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(pc==0?16'(ENTRY):pc==1?16'hea87:rom[pc<24576?pc:pc+32768]),.mem_in(mem_in),.mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.mem_read_intent(mem_read_intent),.pc(pc));
 integer checks=0,steps=0,max_steps=0;
 always @(posedge clk)if(!rst)begin
    if(mem_read_intent)begin if(mem_addr<5700||mem_addr>5910)$fatal(1,"unexpected read %h PC=%h",mem_addr,pc);checks++;end
    if(mem_write)begin
      if(!((mem_addr>=5700&&mem_addr<=5702)||(mem_addr>=5715&&mem_addr<=5780)||mem_addr==5810||(mem_addr>=5814&&mem_addr<=5825)||(mem_addr>=5831&&mem_addr<=5910)))$fatal(1,"unexpected write %h PC=%h",mem_addr,pc);
      ram[mem_addr-5700]<=mem_out;checks++;
    end
 end
 initial begin
    $readmemh("rom.hex",rom);$readmemh("cases.hex",vectors);
    for(integer c=0;c<CASES;c++)begin
      @(negedge clk);rst=1;for(integer j=0;j<211;j++)ram[j]=16'hbeef;
      ram[130]=16'(RETURN_PC);for(integer j=0;j<3;j++)ram[111+j]=vectors[c*83+j];
      for(integer j=0;j<12;j++)ram[3+j]=vectors[c*83+3+j];
      repeat(3)@(negedge clk);rst=0;steps=0;
      while(pc!=RETURN_PC&&steps<12000)begin @(negedge clk);steps++;end
      if(pc!==RETURN_PC)$fatal(1,"pack timeout case=%d PC=%h",c,pc);
      if(steps>max_steps)max_steps=steps;
      if(ram[130]!==16'(RETURN_PC))$fatal(1,"return pointer corrupted");checks++;
      for(integer j=0;j<3;j++)begin if(ram[111+j]!==vectors[c*83+j])$fatal(1,"geometry corruption");checks++;end
      for(integer j=0;j<12;j++)begin if(ram[3+j]!==vectors[c*83+3+j])$fatal(1,"mask input corruption");checks++;end
      for(integer j=0;j<68;j++)begin if(ram[131+j]!==vectors[c*83+15+j])$fatal(1,"pack case=%d field=%d got=%h expected=%h",c,j,ram[131+j],vectors[c*83+15+j]);checks++;end
      for(integer j=199;j<=210;j++)begin if(ram[j]!==0)$fatal(1,"pack scratch not cleared");checks++;end
    end
    $display("PASS actual Hack RTL linked page4 relocated row packets %0d cases, %0d checks, max %0d clocks",CASES,checks,max_steps);$finish;
 end
 initial begin #200000000;$fatal(1,"pack timeout");end
endmodule
