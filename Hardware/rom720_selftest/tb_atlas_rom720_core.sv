`timescale 1ns/1ps
// Genuine initialized ROM, normal guest writes, no host memory mutation.
module tb_atlas_rom720_core;
 reg sys_clk=0,pixel_clk=0,sys_rst=1,pixel_rst=1;
 always #10 sys_clk=~sys_clk;
 always #6.734 pixel_clk=~pixel_clk;
 reg demo_press=0,demo_select=0;
 wire boot_ready,shell_ready,boot_fail,demo_busy,demo_done,hs,vs,de,front_valid;
 wire [23:0] rgb;
 wire [10:0] hcount;
 wire [9:0] vcount;
 atlas_rom720_core dut(.*);
 integer cycles=0,checks=0,commits=0;
 always @(posedge sys_clk)if(!sys_rst)begin
   cycles<=cycles+1;
   if(dut.stage_commit)commits<=commits+1;
   if(dut.reject)$fatal(1,"text bank protocol rejected");
 end
 task ck(input logic good,input string msg);
   if(good!==1'b1)$fatal(1,"%s pc=%0d cycles=%0d",msg,dut.pc,cycles);
   else checks=checks+1;
 endtask
 task tick;@(posedge sys_clk);#1;endtask
 task row(input integer row_index,input integer col,input string s);
   reg [15:0] w;
   for(integer i=0;i<s.len();i=i+1)begin
      w=dut.front_bank?dut.text_plane.text1[row_index*106+col+i]:dut.text_plane.text0[row_index*106+col+i];
      ck(w[7:0]==s[i],"visible native text character");
   end
 endtask
 task wait_frame;
   wait(front_valid&&!dut.pending&&!dut.stage_start&&!dut.stage_put&&dut.ram_inst.ram[13619]==0);
   repeat(10)tick;
 endtask
 task command(input bit select_version,input integer expected_count,input integer expected_result);
   begin
      @(negedge sys_clk);demo_select=select_version;demo_press=1;tick;@(negedge sys_clk);demo_press=0;
      wait(demo_done&&!demo_busy&&shell_ready);
      ck(dut.ram_inst.ram[187]==expected_count&&dut.ram_inst.ram[188]==expected_result,"native shell completion");
      wait_frame();
   end
 endtask
 initial begin
    for(integer i=0;i<8192;i=i+1)dut.ram_inst.framebuffer[i]=16'ha55a;
    for(integer i=0;i<16384;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
    repeat(5)tick;
    @(negedge sys_clk);sys_rst=0;
    @(negedge pixel_clk);pixel_rst=0;
    wait(boot_ready&&shell_ready);wait_frame();
    ck(!boot_fail&&dut.ram_inst.ram[16]==16'h1602&&dut.ram_inst.ram[20]==1,"native classic diagnostic boot");
    row(0,0,"ATLAS16");row(1,0,"ATLAS> ");
    command(1,1,2);
    row(1,7,"VERSION");row(2,0,"ATLAS OS 0.1");row(3,0,"ATLAS> ");
    command(0,2,1);
    row(3,7,"HELP");row(4,0,"VERSION MOUNT TYPE DIR MORE RUN");
    ck(commits>=3&&!boot_fail,"three complete guest frames");
    @(negedge sys_clk);sys_rst=1;pixel_rst=1;repeat(5)tick;
    ck(!boot_ready&&!shell_ready&&!front_valid,"reset clears cold boot readiness");
    @(negedge sys_clk);sys_rst=0;
    @(negedge pixel_clk);pixel_rst=0;
    wait(boot_ready&&shell_ready);wait_frame();
    row(0,0,"ATLAS16");row(1,0,"ATLAS> ");
    ck(!demo_done&&dut.ram_inst.ram[187]==0,"cold boot is repeatable");
    $display("PASS actual AtlasOS 720p ROM boot, native shell, repeated cold reset, %0d checks %0d cycles",checks,cycles);
    $finish;
 end
 initial begin #180000000;$fatal(1,"watchdog, pc=%0d cycles=%0d",dut.pc,cycles);end
endmodule
