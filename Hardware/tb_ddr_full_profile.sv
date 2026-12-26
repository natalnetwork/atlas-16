`timescale 1ns/1ps
module tb_ddr_full_profile;
 reg client_hold=1;reg [4:0] host_addr=0;reg [26:0] cfg_base_line=27'h1800000;
 reg [31:0] core_rdata=32'hdeadbeef;wire [31:0] host_core_rdata;
 atlas_ddr_full_profile dut(.*);
 integer checks=0;
 task ck(input [31:0] expected);begin #1;checks=checks+1;if(host_core_rdata!==expected)$fatal(1,"addr %d hold %b got %h expected %h",host_addr,client_hold,host_core_rdata,expected);end endtask
 initial begin
  ck(32'h41544431);
  host_addr=11;ck({5'b0,cfg_base_line});
  for(integer a=1;a<32;a=a+1)if(a!=11)begin host_addr=a;ck(core_rdata);end
  client_hold=0;host_addr=0;ck(32'h415444ef);
  core_rdata=6;ck(32'h41544406);
  for(integer a=1;a<32;a=a+1)begin host_addr=a;ck(core_rdata);end
  client_hold=1;host_addr=0;ck(32'h41544431);
  $display("PASS full DDR stable profile identity and legacy low-byte semantics %0d checks",checks);$finish;
 end
endmodule
