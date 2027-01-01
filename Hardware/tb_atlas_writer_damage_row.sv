// Pure isolated actual four-state Hack CPU row planner. No external bus.
`timescale 1ns/1ps
module tb_atlas_writer_damage_row #(parameter ROM_WORDS=512,CASES=1);
 reg clk=0,rst=1;always #10 clk=~clk;
 reg [15:0] rom[0:ROM_WORDS-1],ram[0:80];
 reg [15:0] vectors[0:CASES*60-1];
 wire [14:0] pc;wire [15:0] mem_addr,mem_out;wire mem_write,mem_read_intent;
 wire [15:0] mem_in=(mem_addr>=12200&&mem_addr<=12280)?ram[mem_addr-12200]:16'b0;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(rom[pc]),.mem_in(mem_in),.mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.mem_read_intent(mem_read_intent),.pc(pc));
 integer checks=0,steps=0,max_steps=0;
 always @(posedge clk)if(!rst)begin
    if(mem_read_intent)begin if(mem_addr<12200||mem_addr>12280)$fatal(1,"unexpected row read %h PC=%h",mem_addr,pc);checks++;end
    if(mem_write)begin if(mem_addr<12215||mem_addr>12280)$fatal(1,"unexpected row write %h PC=%h",mem_addr,pc);ram[mem_addr-12200]<=mem_out;checks++;end
 end
 initial begin
    $readmemh("row.hex",rom);$readmemh("cases.hex",vectors);
    for(integer c=0;c<CASES;c=c+1)begin
      @(negedge clk);rst=1;for(integer j=0;j<81;j++)ram[j]=16'hbeef;
      ram[0]=16'd2;for(integer j=0;j<14;j++)ram[j+1]=vectors[c*60+j];
      repeat(3)@(negedge clk);rst=0;steps=0;
      while(pc!=2&&steps<12000)begin @(negedge clk);steps=steps+1;end
      if(pc!==2)$fatal(1,"row planner timeout case=%d PC=%h",c,pc);
      if(steps>max_steps)max_steps=steps;
      if(ram[0]!==16'd2)$fatal(1,"return pointer corrupted");checks++;
      for(integer j=0;j<14;j++)begin if(ram[j+1]!==vectors[c*60+j])$fatal(1,"input corruption case=%d field=%d",c,j);checks++;end
      for(integer j=0;j<46;j++)begin if(ram[15+j]!==vectors[c*60+14+j])$fatal(1,"row case=%d field=%d got=%h expected=%h",c,j,ram[15+j],vectors[c*60+14+j]);checks++;end
      for(integer j=61;j<=80;j++)begin if(ram[j]!==0)$fatal(1,"row scratch not cleared");checks++;end
    end
    $display("PASS actual Hack RTL row mask planner %0d cases, %0d checks, max %0d clocks",CASES,checks,max_steps);$finish;
 end
 initial begin #200000000;$fatal(1,"row planner timeout");end
endmodule
