`timescale 1ns/1ps
// Actual linked page2 image, explicit synthetic call only.
module tb_atlas_writer_marker_overlay #(parameter CASES=1,ENTRY=0,RETURN_PC=0);
 reg clk=0,rst=1;always #10 clk=~clk;
 reg [15:0] rom[0:90111],ram[0:60],vectors[0:CASES*47-1];
 wire [14:0] pc;
 wire [15:0] mem_addr,mem_out;
 wire mem_write,mem_read_intent;
 wire [15:0] mem_in=mem_addr>=5500&&mem_addr<=5560?ram[mem_addr-5500]:16'b0;
 hack_cpu dut(.clk(clk),.rst(rst),.hold(1'b0),.instruction(pc==0?16'(ENTRY):pc==1?16'hea87:rom[pc<24576?pc:pc+16384]),.mem_in(mem_in),.mem_out(mem_out),.mem_addr(mem_addr),.mem_write(mem_write),.mem_read_intent(mem_read_intent),.pc(pc));
 integer checks=0,steps=0,max_steps=0;
 always @(posedge clk)if(!rst)begin
   if(mem_read_intent)begin if(mem_addr<5500||mem_addr>5560)$fatal(1,"unexpected marker read %h",mem_addr);checks++;end
   if(mem_write)begin
     if(!(mem_addr==5500||mem_addr==5517||(mem_addr>=5535&&mem_addr<=5560)))$fatal(1,"unexpected marker write %h",mem_addr);
     ram[mem_addr-5500]<=mem_out;checks++;
   end
 end
 initial begin
   $readmemh("rom.hex",rom);$readmemh("cases.hex",vectors);
   for(integer c=0;c<CASES;c++)begin
    @(negedge clk);rst=1;for(integer j=0;j<61;j++)ram[j]=16'hbeef;
    for(integer j=0;j<16;j++)ram[j+1]=vectors[c*47+j];
    ram[20]=16'(RETURN_PC);for(integer j=0;j<14;j++)ram[21+j]=vectors[c*47+16+j];
    repeat(3)@(negedge clk);rst=0;steps=0;
    while(pc!=RETURN_PC&&steps<1500)begin @(negedge clk);steps++;end
    if(pc!==RETURN_PC)$fatal(1,"transition timeout case %d",c);
    if(steps>max_steps)max_steps=steps;
    for(integer j=0;j<16;j++)begin if(ram[1+j]!==vectors[c*47+j])$fatal(1,"old marker modified %d %d",c,j);checks++;end
    if(ram[20]!==16'(RETURN_PC))$fatal(1,"return changed");checks++;
    for(integer j=0;j<14;j++)begin if(ram[21+j]!==vectors[c*47+16+j])$fatal(1,"input modified %d %d",c,j);checks++;end
    for(integer j=0;j<17;j++)begin if(ram[35+j]!==vectors[c*47+30+j])$fatal(1,"result mismatch %d %d got=%h want=%h",c,j,ram[35+j],vectors[c*47+30+j]);checks++;end
    if(ram[0]!==0||ram[17]!==0)$fatal(1,"inner ABI not cleared");checks+=2;
    for(integer j=52;j<61;j++)begin if(ram[j]!==0)$fatal(1,"scratch not cleared");checks++;end
   end
   $display("PASS actual linked Hack RTL marker transitions %0d cases, %0d checks, max %0d clocks",CASES,checks,max_steps);$finish;
 end
 initial begin #200000000;$fatal(1,"marker transition timeout");end
endmodule
