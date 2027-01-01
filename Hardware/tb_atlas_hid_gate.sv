`timescale 1ns/1ps
module tb_atlas_hid_gate;
 reg clk=0,rst=1,permit=0,key_write=0,mouse_write=0;always #10 clk=~clk;
 reg [31:0] key_data=0,mouse_data=0;
 wire [15:0] key;wire [31:0] mouse_packed;wire [13:0] mouse_sequence;wire mouse_valid,rejected,ready;
 atlas_hid_gate dut(.*);
 integer checks=0;
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s",msg);else checks++;endtask
 task tick;@(posedge clk);#1;endtask
 task kw(input [31:0] v);@(negedge clk);key_data=v;key_write=1;tick;@(negedge clk);key_write=0;endtask
 task mw(input [31:0] v);@(negedge clk);mouse_data=v;mouse_write=1;tick;@(negedge clk);mouse_write=0;endtask
 function automatic [31:0] mouse(input [9:0] x,input [8:0] y,input [3:0] b,input bit connected);return {8'ha6,connected,b,y,x};endfunction
 initial begin
  repeat(3)tick;@(negedge clk);rst=0;
  kw(65);mw(mouse(853,479,4'hf,1));ck(key==0&&!mouse_valid,"disabled input cannot stage");
  @(negedge clk);permit=1;tick;ck(key==0&&!mouse_valid,"permit starts neutral");repeat(3)tick;
  for(integer i=0;i<256;i++)begin
    reg legal;reg [15:0] before_key;legal=i==0||i==9||(i>=32&&i<=126)||(i>=128&&i<=152);before_key=key;
    kw(i);ck(rejected==!legal&&key==(legal?16'(i):before_key),"key code range");
  end
  kw(32'h1_0041);ck(rejected&&key==152,"bad upper bits rejected");
  mw(mouse(853,479,4'hf,1));ck(!rejected&&mouse_valid&&mouse_packed==mouse(853,479,4'hf,1)&&mouse_sequence==1,"native mouse bound");
  mw(mouse(854,479,1,1));ck(rejected&&mouse_sequence==1,"bad X no mutation");
  mw(mouse(853,480,1,1));ck(rejected&&mouse_sequence==1,"bad Y no mutation");
  mw(mouse(0,0,1,0));ck(rejected&&mouse_sequence==1,"disconnected mouse cannot press");
  mw(32'hdeadbeef);ck(rejected&&mouse_sequence==1,"packed magic rejected");
  @(negedge clk);key_write=1;mouse_write=1;key_data=65;mouse_data=mouse(0,0,0,0);tick;ck(rejected&&key==152&&mouse_sequence==1,"ambiguous simultaneous commands refused");@(negedge clk);key_write=0;mouse_write=0;
  mw(mouse(0,0,0,0));ck(!rejected&&!mouse_valid&&mouse_sequence==2,"disconnect neutral sample");
  kw(65);mw(mouse(1,1,1,1));#2;permit=0;#1;ck(key==0&&!mouse_valid&&mouse_packed==32'ha6000000,"short permit loss clears data immediately");#2;permit=1;#1;ck(key==0&&!mouse_valid,"no replay after subcycle revoke");
  @(negedge clk);key_data=65;key_write=1;tick;ck(key==0,"not yet qualified");@(negedge clk);key_write=0;repeat(4)tick;ck(key==0,"write during qualification cannot replay");
  kw(0);ck(!rejected&&key==0,"fresh explicit zero");
  $display("PASS protected typed HID gate %0d checks, no replay after authority loss",checks);$finish;
 end
 initial begin #2000000;$fatal(1,"watchdog");end
endmodule
