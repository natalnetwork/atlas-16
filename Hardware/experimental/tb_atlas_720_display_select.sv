`timescale 1ns/1ps
// Independent CDC and pixel mux oracle. Common 720p raster originates
// with the text plane; graphics is two pixel clocks shallower.
module tb_atlas_720_display_select;
 reg sys_clk=0,pixel_clk=0;always #10 sys_clk=~sys_clk;always #7 pixel_clk=~pixel_clk;
 reg sys_rst=1,pixel_rst=1,request=0,frame_start=0;
 reg [15:0] requested_mode=0;
 reg text_hs=0,text_vs=0,text_de=0;
 reg [23:0] text_rgb=0,graphics_rgb=0;
 wire busy,reject,active_mode,hs,vs,de;
 wire [23:0] rgb;
 atlas_720_display_select dut(.*);
 integer checks=0;
 task ck(input logic good,input string msg);begin
   checks=checks+1;if(good!==1'b1)$fatal(1,"%s",msg);
 end endtask
 task sys_tick;begin @(posedge sys_clk);#1;end endtask
 task pixel_tick;begin @(posedge pixel_clk);#1;end endtask
 task cmd(input [15:0] value);begin
   @(negedge sys_clk);requested_mode=value;request=1;sys_tick();
   @(negedge sys_clk);request=0;
 end endtask
 task frame;begin
   @(negedge pixel_clk);frame_start=1;pixel_tick();
   @(negedge pixel_clk);frame_start=0;repeat(5)sys_tick();
 end endtask
 reg [23:0] previous0,previous1;
 integer i;
 initial begin
   repeat(4)sys_tick();ck(!busy&&!reject&&!active_mode&&!de&&rgb==0,"reset safe");
   @(negedge sys_clk);sys_rst=0;
   @(negedge pixel_clk);pixel_rst=0;
   cmd(16'hffff);ck(reject&&!busy&&!active_mode,"invalid mode inert");
   cmd(0);ck(!busy&&!reject&&!active_mode,"same mode idempotent");
   cmd(1);ck(busy&&!active_mode&&!reject,"request pending");
   repeat(7)pixel_tick();ck(busy&&!active_mode,"no midframe switch");
   cmd(0);ck(reject&&busy&&!active_mode,"reject overwrite while pending");
   frame();ck(!busy&&active_mode&&reject,"applied exactly at frame boundary");
   previous0=0;previous1=0;
   for(i=0;i<64;i=i+1)begin
      @(negedge pixel_clk);graphics_rgb=24'h123400+i;text_rgb=24'hf0e000+i;
      text_hs=i[0];text_vs=i[1];text_de=i%7!=0;
      #1;
      ck({hs,vs,de}==={text_hs,text_vs,text_de},"common HDMI sync untouched");
      if(i>=2)ck(rgb===(text_de?previous1:24'd0),"two-cycle aligned graphics; blanking masked");
      previous1=previous0;previous0=graphics_rgb;pixel_tick();
   end
   cmd(0);ck(busy&&active_mode&&!reject,"can switch back");
   repeat(6)pixel_tick();ck(active_mode,"keeps graphics until boundary");
   frame();ck(!busy&&!active_mode,"text restored");
   @(negedge pixel_clk);text_de=1;text_rgb=24'hfedcba;pixel_tick();ck(rgb==24'hfedcba&&de,"text no extra delay");
   cmd(1);ck(busy,"pending before reset");
   @(negedge sys_clk);sys_rst=1;@(negedge pixel_clk);pixel_rst=1;
   repeat(5)sys_tick();ck(!busy&&!active_mode&&!reject&&!de&&rgb==0,"reset cancels in-flight");
   @(negedge sys_clk);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
   frame();ck(!busy&&!active_mode,"no stale request after reset");
   $display("PASS 720p display selector %0d checks",checks);$finish;
 end
 initial begin #200000;$fatal(1,"display selector timeout");end
endmodule
