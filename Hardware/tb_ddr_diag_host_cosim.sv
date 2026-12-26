`timescale 1ns/1ps
module tb_ddr_diag_host_cosim;
 reg clk=0;always #10 clk=~clk;
 reg board_rst=1,port_rst=1;wire [4:0] host_addr;wire [31:0] host_wdata,host_rdata;wire host_write,host_read;
 reg [4:0] avs_addr=0;reg [31:0] avs_wdata=0;reg avs_read=0,avs_write=0;
 wire waitrequest,rv,wv,agent_fault;wire [31:0] avs_rdata;wire [1:0] avs_response;
 atlas_hps_avalon_agent agent(.clk(clk),.rst(port_rst),.avs_address(avs_addr),.avs_writedata(avs_wdata),.avs_byteenable(4'hf),
 .avs_read(avs_read),.avs_write(avs_write),.avs_waitrequest(waitrequest),.avs_readdata(avs_rdata),.avs_readdatavalid(rv),.avs_writeresponsevalid(wv),.avs_response(avs_response),
 .mailbox_addr(host_addr),.mailbox_wdata(host_wdata),.mailbox_read(host_read),.mailbox_write(host_write),.mailbox_rdata(host_rdata),.protocol_fault(agent_fault));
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
 task transaction(input bit write_op,input [4:0] addr,input [31:0] data,output reg [31:0] result);
  begin while(waitrequest)@(negedge clk);avs_addr=addr;avs_wdata=data;avs_read=!write_op;avs_write=write_op;tick();
  @(negedge clk);avs_read=0;avs_write=0;wait(rv||wv);#1;ck(avs_response==0&&rv!=write_op&&wv==write_op&&!agent_fault,"actual Avalon response");result=avs_rdata;tick();end
 endtask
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
 integer rc;reg [31:0] op,index,data,result;
 initial begin
  for(integer j=0;j<64;j=j+1)words[j]=16'hf00d;
  repeat(4)tick();@(negedge clk);port_rst=0;board_rst=0;repeat(8)tick();
  rc=$fscanf(32'h80000000,"%h %h %h",op,index,data);
  while(rc==3)begin
    @(negedge clk);result=0;
    case(op)
      0:transaction(0,index[4:0],data,result);
      1:transaction(1,index[4:0],data,result);
      2:begin repeat(10000)tick();case(index)0:result=native_writes;1:result=native_reads;2:result={31'b0,guard_enabled};default:$fatal(1,"observation");endcase end
      default:$fatal(1,"invalid operation");
    endcase
    $display("R %08h",result);$fflush();rc=$fscanf(32'h80000000,"%h %h %h",op,index,data);
  end
  $finish;
 end
 initial begin #20000000;$fatal(1,"cosim timeout");end
endmodule
