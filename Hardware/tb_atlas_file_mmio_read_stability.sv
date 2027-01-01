`timescale 1ns/1ps
module tb_atlas_file_mmio_read_stability;
 logic clk=0;always #5 clk=~clk;
 logic rst=1,selected=0,read_intent=0,write_intent=0,other_hold=0;
 logic [15:0] raw=0;wire [15:0] operand;wire hold;
 wire retire=selected&&read_intent&&!hold&&!other_hold&&!rst;
 atlas_file_mmio_read_stability dut(.clk(clk),.rst(rst),.selected(selected),.read_intent(read_intent),.write_intent(write_intent),.raw_data(raw),.retire(retire),.hold(hold),.operand(operand));
 integer checks=0;
 task ck(input bit h,input [15:0] data,input bit r);begin #1;if(hold!==h||operand!==data||retire!==r)$fatal(1,"h=%b/%b operand=%h/%h retire=%b/%b",hold,h,operand,data,retire,r);checks++;end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task setup(input bit s,input bit ri,input bit wi,input [15:0] value);begin @(negedge clk);selected=s;read_intent=ri;write_intent=wi;raw=value;end endtask
 initial begin
  tick();@(negedge clk);rst=0;
  setup(0,0,0,16'hface);ck(0,0,0);tick();
  setup(1,1,0,16'h1234);ck(1,0,0);tick();ck(0,16'h1234,1);
  // Revoke between capture and retirement. Stale operand may exist on
  // the combinational ALU, but there must be no architectural retirement.
  @(negedge clk);raw=0;ck(1,16'h1234,0);tick();ck(0,0,1);tick();ck(1,0,0);
  setup(0,0,0,16'h1234);ck(0,0,0);tick();
  // Current status/data changes through successive capture edges; no
  // retirement until the captured exact word agrees with current data.
  setup(1,1,0,16'h0100);ck(1,0,0);tick();ck(0,16'h0100,1);
  @(negedge clk);raw=16'h0200;ck(1,16'h0100,0);tick();ck(0,16'h0200,1);
  @(negedge clk);raw=16'h0300;ck(1,16'h0200,0);tick();ck(0,16'h0300,1);
  @(negedge clk);other_hold=1;ck(0,16'h0300,0);tick();ck(0,16'h0300,0);
  @(negedge clk);other_hold=0;ck(0,16'h0300,1);tick();
  setup(1,1,1,16'hffff);ck(0,0,1);tick(); // illegal RMW: raw cannot influence M operand
  setup(1,0,1,16'hffff);ck(0,0,0);tick(); // pure store uses A/D, no new hold
  setup(1,1,0,16'hbeef);ck(1,0,0);tick();ck(0,16'hbeef,1);
  @(negedge clk);rst=1;ck(0,0,0);tick();@(negedge clk);rst=0;ck(1,0,0);tick();ck(0,16'hbeef,1);
  tick();setup(0,1,0,16'hface);ck(0,0,0);tick();
  $display("PASS %0d stability checks: deny/change/reset/hold/RMW",checks);$finish;
 end
endmodule
