`timescale 1ns/1ps
module tb_hps_ddr_prefetch_guard;
 reg clk=0;always #10 clk=~clk;
 reg port_rst=1,hps_ready=0,cfg_verified=0,enable_request=0,quiesce_request=0;
 reg [26:0] cfg_base_line=27'h0400000;
 wire enabled,quiescent,config_rejected,port_reset_active;
 reg req_valid=0,req_write=0,rsp_ready=0;
 reg [25:0] req_addr=0;reg [15:0] req_wdata=0;reg [5:0] req_len=1;
 wire req_ready,rsp_valid,rsp_error,rsp_last;
 wire [15:0] rsp_data;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
 wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg av_waitrequest=1,av_readdatavalid=0;reg [255:0] av_readdata={16{16'hbabe}};
 integer checks=0,commands=0;
 atlas_hps_ddr_prefetch_guard dut(.*);
 task check(input logic condition,input string msg);begin checks=checks+1;if(condition!==1'b1)$fatal(1,"%s time %0t",msg,$time);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task cfg(input [26:0] b,input bit proof,input bit expect_accept);
  begin @(negedge clk);cfg_base_line=b;cfg_verified=proof;enable_request=1;tick();check(config_rejected==!expect_accept,"config reply");@(negedge clk);enable_request=0;end
 endtask
 task submit(input [25:0] a,input bit w,input [5:0] len);
  begin @(negedge clk);req_addr=a;req_write=w;req_len=len;req_wdata=16'h1234;req_valid=1;do @(posedge clk);while(!req_ready);@(negedge clk);req_valid=0;end
 endtask
 task response(input [15:0] d,input bit e,input bit l);
  begin while(!rsp_valid)@(negedge clk);check(rsp_data===d&&rsp_error==e&&rsp_last==l,"response");rsp_ready=1;tick();@(negedge clk);rsp_ready=0;end
 endtask
 always @(posedge clk)if(!port_rst&&(av_read||av_write)&&!av_waitrequest)commands<=commands+1;
 initial begin
  repeat(3)tick();@(negedge clk);port_rst=0;tick();check(quiescent&&!enabled,"power-up disabled");
  cfg(27'h0400000,1,0); // HPS not ready
  hps_ready=1;cfg(27'h0400000,0,0);cfg(27'h1ffffff,1,0);
  // Unprovisioned Atlas access terminates as a logical error, not Avalon.
  submit(0,1,1);response(0,1,1);check(commands==0&&!av_read&&!av_write,"no raw memory operation before provisioning");
  cfg(27'h0400000,1,1);check(enabled&&!quiescent,"enabled after certificate");
  cfg(27'h0800000,1,0);check(enabled,"reconfiguration rejected while active");
  submit(26'h3ffffff,1,1);check(av_write&&av_address==27'h07fffff,"captured aperture base not replaced");
  // While waitrequest held, revoke and try to replace base. Accepted
  // transaction must complete at the OLD address, no new guest requests.
  @(negedge clk);quiesce_request=1;req_valid=1;req_addr=0;tick();check(!enabled&&!quiescent&&!req_ready,"revoke blocks immediately but not quiescent");
  repeat(4)begin tick();check(av_write&&av_address==27'h07fffff&&!req_ready,"held Avalon command must drain unchanged");end
  @(negedge clk);req_valid=0;av_waitrequest=0;tick();check(rsp_valid&&!quiescent,"accepted write reply pending");
  response(0,0,1);check(quiescent&&!enabled&&commands==1,"drained write permits reset/release");
  cfg(27'h0800000,1,0); // cannot arm while quiesce held
  @(negedge clk);quiesce_request=0;cfg(27'h0800000,1,1);
  submit(15,0,2);check(av_read&&av_address==27'h0800000,"new base starts new transaction");tick();
  // HPS readiness loss must block new work, but outstanding lines and
  // valid response cannot be discarded (ownership retained until drain).
  @(negedge clk);hps_ready=0;av_waitrequest=1;tick();check(!enabled&&!quiescent&&!req_ready,"HPS not ready: drain");
  @(negedge clk);av_readdatavalid=1;tick();@(negedge clk);av_readdatavalid=0;check(rsp_valid&&!rsp_last,"first line held");
  // Second line prefetches while the first word remains unconsumed.
  repeat(4)begin tick();check(av_read&&av_address==27'h0800001&&rsp_valid&&!rsp_last&&!quiescent,"held prefetch offer and held logical response");end
  @(negedge clk);av_waitrequest=0;tick();
  @(negedge clk);av_readdatavalid=1;tick();@(negedge clk);av_readdatavalid=0;
  check(dut.backend.count==2&&!quiescent&&commands==3,"both lines buffered under revoked capability");
  repeat(5)begin tick();check(rsp_valid&&!quiescent&&rsp_data==16'hbabe&&!rsp_last,"revocation waits for first response");end
  response(16'hbabe,0,0);
  repeat(5)begin tick();check(rsp_valid&&!quiescent&&rsp_data==16'hbabe&&rsp_last,"drain waits for last reply consumption");end
  response(16'hbabe,0,1);check(quiescent&&!enabled&&commands==3,"read drained");
  hps_ready=1;repeat(3)tick();check(!enabled,"no automatic reenable");
  cfg(27'h0400000,1,1);submit(0,0,1);tick();@(negedge clk);port_rst=1;tick();check(port_reset_active&&!enabled&&!av_read&&!av_write&&!rsp_valid,"matched peer reset closes port");
  @(negedge clk);port_rst=0;tick();check(quiescent&&!enabled,"fresh capability required after reset");
  $display("PASS HPS DDR prefetch capability guard %0d checks, %0d native commands",checks,commands);$finish;
 end
 initial begin #100000;$fatal(1,"timeout");end
endmodule
