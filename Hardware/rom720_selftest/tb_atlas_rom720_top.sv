`timescale 1ns/1ps
// Simulation PLL only. Real board uses the existing generated vendor IP.
module tb_atlas_rom720_top;
 reg CLOCK_50=0;always #10 CLOCK_50=~CLOCK_50;
 reg KEY0=0,KEY1=1,SW0=1;
 wire [5:0] LED;wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE;wire [23:0] HDMI_TX_D;
 tri1 HDMI_I2C_SCL,HDMI_I2C_SDA;
 reg ack=0;
 assign HDMI_I2C_SDA=ack?1'b0:1'bz;
 atlas_rom720_top #(.I2C_HALF_PERIOD(8),.I2C_WAIT_TICKS(20),.DEBOUNCE_CYCLES(4)) dut(.*);
 integer count=0,transfers=0,checks=0;
 reg active=0;
 reg [23:0] rx=0;
 task ck(input logic good,input string msg);
   if(good!==1'b1)$fatal(1,"%s",msg);else checks=checks+1;
 endtask
 always @(negedge HDMI_I2C_SDA)if(HDMI_I2C_SCL&&!dut.sys_rst)begin active=1;count=0;rx=0;end
 always @(posedge HDMI_I2C_SCL)if(active&&!dut.sys_rst)begin
   if(count<27&&count%9!=8)rx={rx[22:0],HDMI_I2C_SDA};count=count+1;
 end
 always @(negedge HDMI_I2C_SCL)if(active&&!dut.sys_rst)ack=count<27&&count%9==8;
 always @(posedge HDMI_I2C_SDA)if(active&&HDMI_I2C_SCL&&!dut.sys_rst)begin
   active=0;ck(count==28&&rx[23:16]==8'h72,"actual HDMI I2C transfer");
   transfers=transfers+1;
 end
 task textword(input integer index,input [7:0] ch);
   reg [15:0] w;
   begin
      w=dut.core.front_bank?dut.core.text_plane.text1[index]:dut.core.text_plane.text0[index];
      ck(w[7:0]==ch,"published native text");
   end
 endtask
 initial begin
   repeat(10)@(posedge CLOCK_50);#1;
   ck(!LED[1]&&!LED[2]&&!LED[5]&&HDMI_TX_D==0&&!HDMI_TX_DE,"cold reset black");
   @(negedge CLOCK_50);KEY0=1;wait(LED[1]);wait(LED[2]);
   ck(transfers==37&&!LED[3],"real transmitter init complete");
   wait(LED[4]&&LED[5]&&!dut.core.pending&&dut.core.ram_inst.ram[13619]==0);
   textword(0,"A");textword(1,"T");textword(106,"A");
   // Wait for real lit pixels through the registered output path.
   wait(HDMI_TX_DE&&HDMI_TX_D==24'hffff00);
   @(negedge CLOCK_50);KEY1=0;repeat(20)@(negedge CLOCK_50);KEY1=1;
   wait(dut.core.demo_done&&!dut.core.pending&&dut.core.ram_inst.ram[13619]==0);
   textword(106+7,"V");textword(212,"A");textword(212+6,"O");
   ck(!LED[3]&&LED[4]&&LED[5],"front panel command complete");
   @(negedge CLOCK_50);#1;dut.pll.sim_force_unlock=1;#1;
   ck(dut.sys_rst&&!HDMI_TX_DE&&HDMI_TX_D==0&&!LED[1],"short lock loss immediately blanks output");
   #1;dut.pll.sim_force_unlock=0;
   $display("PASS native ROM 720p board path %0d checks, %0d real I2C transfers, Key1 Version",checks,transfers);
   $finish;
 end
 initial begin #180000000;$fatal(1,"board watchdog LED=%b pc=%d",LED,dut.core.pc);end
endmodule
