`timescale 1ns/1ps
module tb_atlas_gp_witness;
 logic clk=0, run_clock=1;
 logic [31:0] gpo=0;
 logic [22:0] flags=23'h123456;
 wire [31:0] gpi;
 integer checks=0;
 atlas_gp_witness dut(.clk(clk),.hps_gpo(gpo),.status_flags(flags),.hps_gpi(gpi));
 always #11 if(run_clock) clk=~clk;
 task automatic ck(input bit ok,input string msg);
  checks++; if(!ok)$fatal(1,"%s; response %08x",msg,gpi);
 endtask
 task automatic edge_tick; @(posedge clk); #1; endtask
 task automatic ask(input bit req,input [22:0] snapshot);
  @(negedge clk);gpo[0]=req;
  edge_tick(); ck(gpi[23]!=req,"first stage cannot acknowledge");
  edge_tick(); ck(gpi[23]!=req,"second stage cannot acknowledge");
  edge_tick(); ck(gpi[23]!=req,"snapshot captures before ack");
  ck(gpi[22:0]==snapshot,"snapshot captured");
  flags=~snapshot;
  repeat(3)begin edge_tick();ck(gpi[23]!=req,"settle before ack");ck(gpi[22:0]==snapshot,"snapshot remains stable");end
  edge_tick(); ck(gpi=={8'ha9,req,snapshot},"fresh acknowledged status");
  repeat(8)begin edge_tick();ck(gpi=={8'ha9,req,snapshot},"held request cannot recapture");end
 endtask
 initial begin
  #1; ck(gpi==0,"invalid initial response"); repeat(4)edge_tick(); ck(gpi==0,"no response to initial zero request");
  ask(1,23'h123456); ask(0,~23'h123456);
  @(negedge clk);run_clock=0;gpo=32'hffff_ffff;flags=23'h0;#200;ck(gpi=={8'ha9,1'b0,~23'h123456},"stopped clock cannot respond");
  run_clock=1; repeat(10)edge_tick();ck(gpi=={8'ha9,1'b1,23'h0},"restart produces new sample");
  gpo=32'h0000_0001;flags=23'h7fffff;repeat(12)edge_tick();ck(gpi=={8'ha9,1'b1,23'h0},"unused GPO bits have no effect");
  $display("PASS GP witness %0d checks; no authority outputs",checks);$finish;
 end
 initial begin #10000;$fatal(1,"timeout");end
endmodule
