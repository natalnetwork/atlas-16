`timescale 1ns/1ps
module tb_ddr_diag_core;
 reg clk=0;always #10 clk=~clk;
 reg board_rst=1,port_rst=1;reg [4:0] host_addr=0;reg [31:0] host_wdata=0;reg host_write=0,host_read=0;wire [31:0] host_rdata;
 wire hps_ready,cfg_verified,enable_request,quiesce_request;
 wire [26:0] cfg_base_line;wire guard_enabled,guard_quiescent,guard_config_rejected,port_reset_active;
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready;wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg [255:0] av_readdata=0;reg av_readdatavalid=0;
 wire [5:0] LED;wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE;wire [23:0] HDMI_TX_D;tri1 HDMI_I2C_SCL,HDMI_I2C_SDA;
 reg [15:0] words[0:63];integer cycles=0,native_writes=0,native_reads=0,checks=0,a,count;
 reg [255:0] delayed;reg pending=0;wire av_waitrequest=(cycles%5==1);
 atlas_hps_ddr_diag_core #(.WORD_COUNT(64),.FPGA_HDMI_INIT(0)) dut(.*);
 atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.cfg_base_line(cfg_base_line),.enabled(guard_enabled),.quiescent(guard_quiescent),.config_rejected(guard_config_rejected),.port_reset_active(port_reset_active),
 .req_valid(req_valid),.req_write(req_write),.req_ready(req_ready),.req_addr(req_addr),.req_wdata(req_wdata),.req_len(req_len),.rsp_ready(rsp_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_last(rsp_last),.rsp_data(rsp_data),
 .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),.av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),.av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
 task ck(input logic condition,input string msg);begin checks=checks+1;if(condition!==1'b1)$fatal(1,"%s time %t",msg,$time);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task wr(input [4:0] addr,input [31:0] data);begin @(negedge clk);host_addr=addr;host_wdata=data;host_write=1;tick();@(negedge clk);host_write=0;end endtask
 task rd(input [4:0] addr,input [31:0] expected);begin @(negedge clk);host_addr=addr;host_read=1;#1;ck(host_rdata===expected,"diagnostic MMIO readback");@(negedge clk);host_read=0;end endtask
 always @(posedge clk)begin
  cycles<=cycles+1;av_readdatavalid<=0;
  if(port_rst)pending<=0;
  else begin
   if(pending)begin av_readdata<=delayed;av_readdatavalid<=1;pending<=0;end
   if((av_read||av_write)&&!av_waitrequest)begin
    ck(av_address>=27'h0400000&&av_address<27'h0400004,"diagnostic within synthetic 64-word test");
    ck(av_burstcount==1,"native single line");a=(av_address-27'h0400000)*16;
    if(av_read)begin native_reads<=native_reads+1;for(integer j=0;j<16;j=j+1)delayed[j*16+:16]=words[a+j];pending<=1;end
    else begin native_writes<=native_writes+1;for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)words[a+j]<=av_writedata[j*16+:16];end
   end
  end
 end
 initial begin
  for(integer j=0;j<64;j=j+1)words[j]=16'hf00d;
  repeat(4)tick();@(negedge clk);port_rst=0;board_rst=0;repeat(8)tick();
  ck(native_reads==0&&native_writes==0&&!LED[0],"boot locked");rd(0,32'h44445231);
  wr(3,32'h08000000);wr(0,32'ha716dd11);repeat(10)tick();ck(guard_enabled&&LED[0]&&native_writes==0&&native_reads==0,"arm alone no SDRAM access");rd(11,32'h0400000);
  wr(0,32'ha716dd13);count=0;while(!LED[4]&&count<10000)begin tick();count=count+1;end
  ck(count<10000&&LED[2]&&!LED[3],"complete test no errors");rd(3,256);rd(4,256);rd(5,0);ck(native_writes==256&&native_reads==16,"all four passes, each word once per pass");
  wr(0,32'ha716dd12);repeat(10)tick();ck(!guard_enabled&&guard_quiescent&&native_writes==256,"revoke cleanly releases guarded range");
  $display("PASS HPS DDR diagnostic core %0d checks, %0d words written, %0d native reads",checks,native_writes,native_reads);$finish;
 end
 initial begin #2000000;$fatal(1,"timeout");end
endmodule
