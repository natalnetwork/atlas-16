`timescale 1ns/1ps
// Native cursor descriptor is atomic, default sprite bank is unchanged.
module tb_atlas_cursor_descriptor;
 reg clk=0,rst=1,wr=0,disable_cursor=0;
 always #10 clk=~clk;
 reg[6:0] a=0;reg[15:0] wd=0;
 integer checks=0;
 atlas_sprite_pipeline #(.NATIVE_854(1),.CURSOR_ATOMIC(1)) n(
   .sys_clk(clk),.sys_rst(rst),.pixel_clk(clk),.pixel_rst(rst),.reg_addr(a),.reg_wdata(wd),.reg_write(wr),
   .cursor_disable(disable_cursor),.frame_start(1'b0),.frame_id(16'b0),.active_mode(1'b0),.config_error(1'b0),
   .hcount(10'b0),.vcount(10'b0),.background_opaque(1'b0),.native_current_valid(1'b0),.native_look_valid(1'b0),
   .native_first_active(1'b0),.native_look_x(10'b0),.native_look_y(10'b0),.mem_req_ready(1'b0),.mem_rsp_valid(1'b0),
   .mem_rsp_data(16'b0),.mem_rsp_error(1'b0),.mem_rsp_last(1'b0));
 atlas_sprite_pipeline #(.NATIVE_854(1)) l(
   .sys_clk(clk),.sys_rst(rst),.pixel_clk(clk),.pixel_rst(rst),.reg_addr(a),.reg_wdata(wd),.reg_write(wr),
   .cursor_disable(disable_cursor),.frame_start(1'b0),.frame_id(16'b0),.active_mode(1'b0),.config_error(1'b0),
   .hcount(10'b0),.vcount(10'b0),.background_opaque(1'b0),.native_current_valid(1'b0),.native_look_valid(1'b0),
   .native_first_active(1'b0),.native_look_x(10'b0),.native_look_y(10'b0),.mem_req_ready(1'b0),.mem_rsp_valid(1'b0),
   .mem_rsp_data(16'b0),.mem_rsp_error(1'b0),.mem_rsp_last(1'b0));
 task ck(input logic ok,input string what);
  if(ok!==1'b1)$fatal(1,"%s",what);else checks=checks+1;
 endtask
 task put(input[6:0] addr,input[15:0] d);
  @(negedge clk);a=addr;wd=d;wr=1;@(posedge clk);#1;@(negedge clk);wr=0;
 endtask
 task desc(input[9:0] x,input[8:0] y,input[26:0] b,input[3:0] flags,input[7:0] key);
  ck(n.xs[9:0]==x&&n.ys[8:0]==y&&n.bases[26:0]==b&&n.flags[3:0]==flags&&n.keys[7:0]==key,"native committed descriptor");
 endtask
 initial begin
  repeat(3)@(posedge clk);@(negedge clk);rst=0;
  desc(0,0,0,0,0);
  put(0,853);desc(0,0,0,0,0);ck(l.xs[9:0]==853,"legacy immediate x");
  put(1,479);desc(0,0,0,0,0);ck(l.ys[8:0]==479,"legacy immediate y");
  put(2,0);put(3,12);put(4,1);put(5,8'h01);desc(0,0,0,0,0);
  put(6,16'h0001);desc(0,0,0,0,0);
  put(6,16'hc016);desc(853,479,27'hc0000,1,1);
  put(0,12);desc(853,479,27'hc0000,1,1);
  put(1,34);desc(853,479,27'hc0000,1,1);
  put(6,16'hc016);desc(12,34,27'hc0000,1,1);
  put(8,123);put(9,45);put(12,1);
  ck(n.xs[19:10]==123&&n.ys[17:9]==45&&n.flags[7:4]==1,"other sprite unchanged");
  put(4,0);desc(12,34,27'hc0000,1,1);
  put(6,16'hc016);desc(12,34,27'hc0000,0,1);
  put(4,1);put(6,16'hc016);desc(12,34,27'hc0000,1,1);
  @(negedge clk);disable_cursor=1;@(posedge clk);#1;desc(0,0,0,0,0);
  ck(l.flags[3:0]==1&&n.flags[7:4]==1,"disable only native cursor");
  put(4,1);put(6,16'hc016);desc(0,0,0,0,0);
  @(negedge clk);disable_cursor=0;put(6,16'hc016);desc(0,0,0,0,0);
  $display("PASS atomic cursor descriptor %0d checks, legacy and other sprites unchanged",checks);$finish;
 end
 initial begin #1000000;$fatal(1,"timeout");end
endmodule
