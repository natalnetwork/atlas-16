`timescale 1ns/1ps
module tb_ddr_client_bridge;
 reg clk=0;always #10 clk=~clk;
 reg port_rst=1,client_rst=1;
 reg c_req_valid=0,c_req_write=0,c_rsp_ready=0;
 reg [25:0] c_req_addr=0;reg [15:0] c_req_wdata=0;reg [5:0] c_req_len=1;
 wire c_req_ready,c_rsp_valid,c_rsp_error,c_rsp_last,drained;
 wire [15:0] c_rsp_data;
 wire m_req_valid,m_req_write,m_rsp_ready;
 wire [25:0] m_req_addr;wire [15:0] m_req_wdata;wire [5:0] m_req_len;
 reg m_req_ready=0,m_rsp_valid=0,m_rsp_error=0,m_rsp_last=0;reg [15:0] m_rsp_data=0;
 integer checks=0,accepted=0,consumed=0;
 atlas_ddr_client_bridge dut(.*);
 task check(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s time %t",msg,$time);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task request(input [25:0] a,input bit wr,input [5:0] len);
  begin @(negedge clk);c_req_addr=a;c_req_write=wr;c_req_len=len;c_req_wdata=16'h55aa;c_req_valid=1;#1;check(m_req_valid&&m_req_addr==a&&m_req_write==wr&&m_req_len==len,"request payload"); do @(posedge clk);while(!c_req_ready);@(negedge clk);c_req_valid=0;end
 endtask
 task response(input [15:0] v,input bit last,input bit error,input bit deliver);
  begin @(negedge clk);m_rsp_data=v;m_rsp_last=last;m_rsp_error=error;m_rsp_valid=1;#1;
   if(deliver)begin check(c_rsp_valid&&c_rsp_data==v&&c_rsp_last==last&&c_rsp_error==error&&!m_rsp_ready,"valid client data held");c_rsp_ready=1;end
   else check(!c_rsp_valid&&m_rsp_ready,"drop/drain response after client reset");
   tick();@(negedge clk);m_rsp_valid=0;c_rsp_ready=0;
  end
 endtask
 always @(posedge clk)begin if(m_req_valid&&m_req_ready)accepted<=accepted+1;if(m_rsp_valid&&m_rsp_ready)consumed<=consumed+1;end
 initial begin
  repeat(3)tick();@(negedge clk);port_rst=0;client_rst=0;tick();check(drained,"init idle");
  // Reset while request waits but has not been accepted: no transaction.
  @(negedge clk);c_req_valid=1;c_req_addr=7;tick();check(m_req_valid&&!c_req_ready,"wait before acceptance");
  @(negedge clk);client_rst=1;m_req_ready=1;tick();check(!m_req_valid&&!c_req_ready&&drained&&accepted==0,"cancel unaccepted request");
  @(negedge clk);c_req_valid=0;client_rst=0;
  request(32,0,3);check(!drained,"active read");response(1,0,0,1);
  // Reset while client is backpressuring a valid beat. Backend accepts
  // the old response, but new client generation must never see it.
  @(negedge clk);m_rsp_data=2;m_rsp_valid=1;m_rsp_last=0;#1;check(c_rsp_valid&&!m_rsp_ready,"stalled response");
  client_rst=1;#1;check(!c_rsp_valid&&m_rsp_ready,"reset suppresses old client response");tick();
  @(negedge clk);m_rsp_valid=0;client_rst=0;c_req_valid=1;c_req_addr=512;
  repeat(4)begin tick();check(!c_req_ready&&!m_req_valid&&!drained,"new request blocked during drop");end
  response(3,1,0,0);check(drained&&!c_rsp_valid,"old terminal drained");
  // New pending command is only now eligible, distinct response.
  tick();@(negedge clk);c_req_valid=0;check(!drained&&accepted==2,"new request after old terminal");response(16'hcafe,1,0,1);check(drained,"ordinary read finishes");
  request(9,1,1);@(negedge clk);client_rst=1;tick();@(negedge clk);client_rst=0;response(0,1,0,0);check(drained,"accepted write drains even if client reset");
  request(11,0,2);response(0,1,1,1);check(drained,"terminal error permits next request");
  request(12,0,1);@(negedge clk);port_rst=1;client_rst=1;tick();check(!m_req_valid&&!c_rsp_valid,"peer reset closes interface");
  @(negedge clk);port_rst=0;client_rst=0;tick();check(drained,"matching peer reset discards prior operation");
  check(consumed==6,"all six actual response beats consumed exactly once");
  $display("PASS HPS DDR reset-safe client bridge %0d checks, %0d accepted requests, %0d consumed responses",checks,accepted,consumed);$finish;
 end
 initial begin #100000;$fatal(1,"timeout");end
endmodule
