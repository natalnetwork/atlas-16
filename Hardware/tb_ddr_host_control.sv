`timescale 1ns/1ps
module tb_ddr_host_control;
 reg clk=0;always #10 clk=~clk;
 reg port_rst=1;reg [4:0] host_addr=0;reg [31:0] host_wdata=0;reg host_write=0,host_read=0;
 reg [31:0] core_rdata=32'h00000003;
 wire [31:0] host_rdata;wire core_write,core_read;
 wire hps_ready,cfg_verified,enable_request,quiesce_request,client_hold;
 wire [26:0] cfg_base_line;
 wire guard_enabled,guard_quiescent,guard_config_rejected,port_reset_active;
 reg client_drained=1;
 wire clock_ready=1;
 reg req_valid=0,req_write=0,rsp_ready=0;reg [25:0] req_addr=0;reg [15:0] req_wdata=0;reg [5:0] req_len=1;
 wire req_ready,rsp_valid,rsp_error,rsp_last;wire [15:0] rsp_data;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg av_waitrequest=1,av_readdatavalid=0;reg [255:0] av_readdata={16{16'hbabe}};
 integer checks=0,core_writes=0,arm_pulses=0;
 atlas_ddr_host_control dut(.*);
 atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.cfg_base_line(cfg_base_line),.enabled(guard_enabled),.quiescent(guard_quiescent),.config_rejected(guard_config_rejected),.port_reset_active(port_reset_active),
 .req_valid(req_valid),.req_write(req_write),.req_ready(req_ready),.req_addr(req_addr),.req_wdata(req_wdata),.req_len(req_len),.rsp_ready(rsp_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_last(rsp_last),.rsp_data(rsp_data),
 .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),.av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),.av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
 task ck(input logic ok,input string msg);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s time %t",msg,$time);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task wr(input [4:0] a,input [31:0] v,input bit forward);
  begin @(negedge clk);host_addr=a;host_wdata=v;host_write=1;#1;ck(core_write==forward,"special command interception, ordinary write forward");tick();@(negedge clk);host_write=0;end
 endtask
 task status(input [7:0] expected,input [7:0] mask);
  begin @(negedge clk);host_addr=1;host_read=1;#1;ck(host_rdata[31:24]==8'hd3&&host_rdata[15:0]==core_rdata[15:0],"extended status preserves legacy low half");ck((host_rdata[23:16]&mask)==expected,"status flags");@(negedge clk);host_read=0;end
 endtask
 always @(posedge clk)begin if(core_write)core_writes<=core_writes+1;if(enable_request)arm_pulses<=arm_pulses+1;end
 initial begin
  repeat(3)tick();@(negedge clk);port_rst=0;tick();ck(client_hold&&!cfg_verified&&!hps_ready&&quiesce_request,"start disabled");
  wr(0,32'h00000004,1);wr(0,32'ha716dd11,0);status(8'h10,8'h10);ck(arm_pulses==0,"cannot arm without staging");
  wr(3,32'h3c000000,1);wr(0,32'ha716dd11,0);ck(!cfg_verified&&arm_pulses==0,"range overflow fails closed");
  wr(3,32'h10000001,1);wr(0,32'ha716dd11,0);ck(!cfg_verified&&arm_pulses==0,"misaligned physical base fails");
  wr(3,32'h08000000,1);wr(0,32'ha716dd11,0);repeat(4)tick();
  ck(guard_enabled&&client_hold&&cfg_verified&&hps_ready&&cfg_base_line==27'h0400000&&arm_pulses==1,"explicit verified window latch, client still held");status(8'h21,8'h31);
  wr(0,32'ha716dd13,0);repeat(2)tick();ck(!client_hold,"explicit START after window readback releases client");status(8'h01,8'h31);
  wr(3,32'h10000000,1);wr(0,32'ha716dd11,0);ck(guard_enabled&&cfg_base_line==27'h0400000&&arm_pulses==1,"active base cannot change");
  // Native request accepted, then host revokes. Client must retain reset
  // hold until guard drain and local client drain both acknowledged.
  @(negedge clk);req_addr=26'h3ffffff;req_write=1;req_wdata=16'h1111;req_valid=1;client_drained=0;do @(posedge clk);while(!req_ready);@(negedge clk);req_valid=0;
  ck(av_write&&av_address==27'h07fffff,"last word within original capability");
  wr(0,32'ha716dd12,0);repeat(4)tick();ck(client_hold&&quiesce_request&&cfg_verified&&av_write&&!guard_quiescent,"revoke retains ownership during stalled command");
  @(negedge clk);av_waitrequest=0;tick();@(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;repeat(2)tick();ck(guard_quiescent&&cfg_verified&&client_hold,"wait for local client drain too");
  client_drained=1;repeat(2)tick();ck(!cfg_verified&&!hps_ready&&client_hold&&quiesce_request,"release acknowledgement after both drains");status(8'h06,8'h07);
  wr(0,32'ha716dd11,0);ck(!guard_enabled&&arm_pulses==1,"fresh staging required after revoke");
  wr(3,32'h10000000,1);wr(0,32'ha716dd11,0);repeat(3)tick();ck(guard_enabled&&client_hold&&cfg_base_line==27'h0800000&&arm_pulses==2,"new explicit capability still held");
  @(negedge clk);port_rst=1;tick();ck(client_hold&&!hps_ready&&!cfg_verified&&!guard_enabled,"matching HPS reset clears authorization");
  $display("PASS HPS host DDR provision control %0d checks, %0d legacy writes, %0d arm pulses",checks,core_writes,arm_pulses);$finish;
 end
 initial begin #100000;$fatal(1,"timeout");end
endmodule
