`timescale 1ns/1ps
// Single-ROM pure actual Hack RTL address, row masks, and packet encoding.
module tb_atlas_writer_damage_row_pack #(parameter ROM_WORDS=1024,CASES=1);
 reg clk=0,rst=1;always #10 clk=~clk;
 reg [15:0] rom[0:ROM_WORDS-1],ram[0:210];reg [15:0] vectors[0:CASES*83-1];
 wire [14:0] pc;wire [15:0] mem_addr,mem_out;wire mem_write,mem_read_intent;
 wire [15:0] mem_in=(mem_addr>=12200&&mem_addr<=12410)?ram[mem_addr-12200]:16'b0;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(rom[pc]),.mem_in(mem_in),.mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.mem_read_intent(mem_read_intent),.pc(pc));
 integer checks=0,steps=0,max_steps=0;
 always @(posedge clk)if(!rst)begin
    if(mem_read_intent)begin if(mem_addr<12200||mem_addr>12410)$fatal(1,"unexpected read %h PC=%h",mem_addr,pc);checks++;end
    if(mem_write)begin
      if(!((mem_addr>=12200&&mem_addr<=12202)||(mem_addr>=12215&&mem_addr<=12280)||mem_addr==12310||(mem_addr>=12314&&mem_addr<=12325)||(mem_addr>=12331&&mem_addr<=12410)))$fatal(1,"unexpected write %h PC=%h",mem_addr,pc);
      ram[mem_addr-12200]<=mem_out;checks++;
    end
 end
 initial begin
    $readmemh("pack.hex",rom);$readmemh("cases.hex",vectors);
    for(integer c=0;c<CASES;c++)begin
      @(negedge clk);rst=1;for(integer j=0;j<211;j++)ram[j]=16'hbeef;
      ram[130]=16'd2;for(integer j=0;j<3;j++)ram[111+j]=vectors[c*83+j];
      for(integer j=0;j<12;j++)ram[3+j]=vectors[c*83+3+j];
      repeat(3)@(negedge clk);rst=0;steps=0;
      while(pc!=2&&steps<12000)begin @(negedge clk);steps++;end
      if(pc!==2)$fatal(1,"pack timeout case=%d PC=%h",c,pc);
      if(steps>max_steps)max_steps=steps;
      if(ram[130]!==16'd2)$fatal(1,"return pointer corrupted");checks++;
      for(integer j=0;j<3;j++)begin if(ram[111+j]!==vectors[c*83+j])$fatal(1,"geometry corruption");checks++;end
      for(integer j=0;j<12;j++)begin if(ram[3+j]!==vectors[c*83+3+j])$fatal(1,"mask input corruption");checks++;end
      for(integer j=0;j<68;j++)begin if(ram[131+j]!==vectors[c*83+15+j])$fatal(1,"pack case=%d field=%d got=%h expected=%h",c,j,ram[131+j],vectors[c*83+15+j]);checks++;end
      for(integer j=199;j<=210;j++)begin if(ram[j]!==0)$fatal(1,"pack scratch not cleared");checks++;end
    end
    $display("PASS actual Hack RTL single-ROM row packet composition %0d cases, %0d checks, max %0d clocks",CASES,checks,max_steps);$finish;
 end
 initial begin #200000000;$fatal(1,"pack timeout");end
endmodule
