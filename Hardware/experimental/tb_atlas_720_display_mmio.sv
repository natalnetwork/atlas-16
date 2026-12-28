`timescale 1ns/1ps
// Integration regression: guest-visible command/status with actual CDC.
module tb_atlas_720_display_mmio;
 reg sys_clk=0,pixel_clk=0;always #10 sys_clk=~sys_clk;always #7 pixel_clk=~pixel_clk;
 reg sys_rst=1,pixel_rst=1,cpu_select=0,cpu_write=0,cpu_offset=0;
 reg [15:0] cpu_wdata=0;wire [15:0] cpu_rdata;
 reg frame_start=0;
 wire request,busy,reject,active_mode;
 wire [15:0] requested_mode;
 atlas_720_display_mmio mmio(.rst(sys_rst),.*);
 atlas_720_display_select selector(.sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
   .request(request),.requested_mode(requested_mode),.frame_start(frame_start),.busy(busy),.reject(reject),.active_mode(active_mode),
   .text_hs(1'b0),.text_vs(1'b0),.text_de(1'b0),.text_rgb(24'd0),.graphics_rgb(24'd0),.hs(),.vs(),.de(),.rgb());
 integer checks=0;
 task ck(input logic good,input string msg);begin
   checks=checks+1;if(good!==1'b1)$fatal(1,"%s",msg);
 end endtask
 task wr(input bit sel,input bit offset,input [15:0] value);begin
   @(negedge sys_clk);cpu_select=sel;cpu_write=1;cpu_offset=offset;cpu_wdata=value;
   @(posedge sys_clk);#1;
   @(negedge sys_clk);cpu_write=0;
 end endtask
 task rd(input bit sel,input bit offset,input [15:0] value);begin
   cpu_select=sel;cpu_offset=offset;#1;ck(cpu_rdata===value,"exact status/capability");
 end endtask
 task boundary;begin
   repeat(6)@(posedge pixel_clk);
   @(negedge pixel_clk);frame_start=1;
   @(posedge pixel_clk);#1;
   @(negedge pixel_clk);frame_start=0;
   repeat(5)@(posedge sys_clk);#1;
 end endtask
 initial begin
  repeat(4)@(posedge sys_clk);rd(1,1,16'd0);
  @(negedge sys_clk);sys_rst=0;
  @(negedge pixel_clk);pixel_rst=0;
  rd(0,1,16'd0);rd(1,0,16'd0);rd(1,1,16'h8000);
  wr(0,0,1);rd(1,1,16'h8000);
  wr(1,1,1);rd(1,1,16'h8000);
  wr(1,0,16'h100);rd(1,1,16'h8002);
  wr(1,0,1);rd(1,1,16'h8001);
  wr(1,0,0);rd(1,1,16'h8003);
  boundary();rd(1,1,16'h8006);
  wr(1,0,0);rd(1,1,16'h8005);
  boundary();rd(1,1,16'h8000);
  wr(1,0,1);rd(1,1,16'h8001);
  @(negedge sys_clk);sys_rst=1;@(negedge pixel_clk);pixel_rst=1;
  rd(1,1,0);repeat(4)@(posedge sys_clk);
  @(negedge sys_clk);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
  boundary();rd(1,1,16'h8000);
  $display("PASS mode aperture command/status %0d checks",checks);$finish;
 end
 initial begin #200000;$fatal(1,"display MMIO timeout");end
endmodule
