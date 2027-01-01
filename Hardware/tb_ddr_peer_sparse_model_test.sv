`timescale 1ns/1ps
// Independent sparse peer unit: prove distinct line tags and byte lane writes.
module tb_ddr_peer_sparse_model_test;
 reg clk=0;always #5 clk=~clk;reg rst=1;
 reg [26:0] av_address=0;reg [7:0] av_burstcount=1;reg av_read=0,av_write=0;
 reg [255:0] av_writedata=0;reg [31:0] av_byteenable=0;
 wire av_waitrequest,av_readdatavalid;wire [255:0] av_readdata;
 atlas_test_ddr_peer dut(.*);
 integer checks=0;
 task tick;@(posedge clk);#1;endtask
 task put(input [26:0] a,input integer lane,input [15:0] w);
  @(negedge clk);av_address=a;av_writedata=0;av_writedata[lane*16+:16]=w;av_byteenable=32'h3<<(2*lane);av_write=1;
  @(posedge clk);while(av_waitrequest)@(posedge clk);#1;@(negedge clk);av_write=0;
 endtask
 task get(input [26:0] a,input [255:0] expected);
  @(negedge clk);av_address=a;av_byteenable='1;av_read=1;
  @(posedge clk);while(av_waitrequest)@(posedge clk);#1;@(negedge clk);av_read=0;
  while(!av_readdatavalid)tick;
  if(av_readdata!==expected)$fatal(1,"line %h got %h expected %h",a,av_readdata,expected);
  checks++;
 endtask
 reg [255:0] a,b,c;
 initial begin
  repeat(3)tick;@(negedge clk);rst=0;
  get(27'h0400001,0);get(27'h0440000,0);
  // Offsets 1 and 2^18 deliberately collide in the peer hash.
  put(27'h0400001,0,16'h1234);put(27'h0440000,15,16'hbeef);
  a=0;a[15:0]=16'h1234;b=0;b[255:240]=16'hbeef;
  get(27'h0400001,a);get(27'h0440000,b);
  put(27'h0400001,7,16'h7654);a[127:112]=16'h7654;
  get(27'h0400001,a);get(27'h0440000,b);
  put(27'h07fffff,3,16'habcd);c=0;c[63:48]=16'habcd;
  get(27'h07fffff,c);get(27'h0400000,0);
  if(dut.allocated!=3||dut.writes!=4)$fatal(1,"allocation counters");
  @(negedge clk);rst=1;repeat(2)tick;@(negedge clk);rst=0;
  get(27'h0400001,0);get(27'h0440000,0);get(27'h07fffff,0);
  if($test$plusargs("bad"))begin put(27'h0800000,0,16'h1234);$fatal(1,"out-of-window not rejected");end
  $display("PASS sparse synthetic DDR peer %0d readbacks, collisions, exact byte masks, reset and full aperture edge",checks);$finish;
 end
 initial begin #20000;$fatal(1,"timeout");end
endmodule
