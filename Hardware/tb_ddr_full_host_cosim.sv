`timescale 1ns/1ps
// Real Atlas top + full profile + capability controller + guarded
// synthetic native DDR model. No physical HPS memory.
module tb_ddr_full_host_cosim;
 reg clk=0;always #10 clk=~clk;
 reg port_rst=1;wire [4:0] host_addr;wire [31:0] host_wdata,host_rdata;wire host_write,host_read;
 reg [4:0] avs_addr=0;reg [31:0] avs_wdata=0;reg avs_read=0,avs_write=0;
 wire waitrequest,rv,wv,agent_fault;wire [31:0] avs_rdata;wire [1:0] avs_response;
 atlas_hps_avalon_agent agent(.clk(clk),.rst(port_rst),.avs_address(avs_addr),.avs_writedata(avs_wdata),.avs_byteenable(4'hf),.avs_read(avs_read),.avs_write(avs_write),.avs_waitrequest(waitrequest),.avs_readdata(avs_rdata),.avs_readdatavalid(rv),.avs_writeresponsevalid(wv),.avs_response(avs_response),.mailbox_addr(host_addr),.mailbox_wdata(host_wdata),.mailbox_read(host_read),.mailbox_write(host_write),.mailbox_rdata(host_rdata),.protocol_fault(agent_fault));
 wire hps_ready,cfg_verified,enable_request,quiesce_request,client_hold,client_drained;
 wire [26:0] cfg_base_line;wire guard_enabled,guard_quiescent,guard_config_rejected,port_reset_active;
 wire [31:0] core_rdata,host_core_rdata;wire core_write,core_read;
 atlas_ddr_full_profile profile(.*);
 atlas_ddr_host_control ctl(.clk(clk),.port_rst(port_reset_active),.clock_ready(1'b1),.host_addr(host_addr),.host_wdata(host_wdata),.host_write(host_write),.host_read(host_read),.core_rdata(host_core_rdata),.host_rdata(host_rdata),.core_write(core_write),.core_read(core_read),.guard_enabled(guard_enabled),.guard_quiescent(guard_quiescent),.guard_config_rejected(guard_config_rejected),.client_drained(client_drained),.hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.client_hold(client_hold),.cfg_base_line(cfg_base_line));
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready;wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 atlas16_top #(.USE_HPS_DDR(1),.PIXEL_PHASE_SHIFT(1),.HPS_BOOT_HALT(1)) dut(.CLOCK_50(clk),.KEY({1'b1,!client_hold}),.SW(4'b1),
  .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),.GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
  .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
  .HPS_LW_ADDR(host_addr),.HPS_LW_WDATA(host_wdata),.HPS_LW_WRITE(core_write),.HPS_LW_READ(core_read),.HPS_LW_RDATA(core_rdata),
  .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),.HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
  .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),.HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg [255:0] av_readdata=0,delayed=0;reg av_readdatavalid=0,pending=0;integer cycles=0,native_writes=0,native_reads=0,checks=0,retired=0;
 wire av_waitrequest=(cycles%5==1);reg [15:0] words[0:8191];
 atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.cfg_base_line(cfg_base_line),.enabled(guard_enabled),.quiescent(guard_quiescent),.config_rejected(guard_config_rejected),.port_reset_active(port_reset_active),.req_valid(req_valid),.req_write(req_write),.req_ready(req_ready),.req_addr(req_addr),.req_wdata(req_wdata),.req_len(req_len),.rsp_ready(rsp_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_last(rsp_last),.rsp_data(rsp_data),.av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),.av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),.av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
 task ck(input logic condition,input string msg);begin checks=checks+1;if(condition!==1'b1)$fatal(1,"%s time %t",msg,$time);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task transaction(input bit write_op,input [4:0] addr,input [31:0] data,output reg [31:0] result);
  begin while(waitrequest)@(negedge clk);avs_addr=addr;avs_wdata=data;avs_read=!write_op;avs_write=write_op;tick();
  @(negedge clk);avs_read=0;avs_write=0;wait(rv||wv);#1;ck(avs_response==0&&rv!=write_op&&wv==write_op&&!agent_fault,"actual Avalon response");result=avs_rdata;tick();end
 endtask
 always @(posedge clk)begin
  cycles<=cycles+1;av_readdatavalid<=0;if(dut.cpu_retire)retired<=retired+1;
  if(port_rst)pending<=0;
  else begin
   if(pending)begin av_readdata<=delayed;av_readdatavalid<=1;pending<=0;end
   if((av_read||av_write)&&!av_waitrequest)begin
    ck(av_address>=27'h0400000&&av_address<27'h0800000,"full profile within configured synthetic window");
    ck(av_burstcount==1,"native line");
    if(av_read)begin native_reads<=native_reads+1;for(integer j=0;j<16;j=j+1)delayed[j*16+:16]=(av_address<27'h0400200) ? words[(av_address-27'h0400000)*16+j] : 16'b0;pending<=1;end
    else begin native_writes<=native_writes+1;ck(av_address<27'h0400200,"only bounded framebuffer write");ck($countones(av_byteenable)==2,"one native word write");for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)words[(av_address-27'h0400000)*16+j]<=av_writedata[j*16+:16];end
   end
  end
 end
 integer rc;reg [31:0] op,index,data,result;
 initial begin
  for(integer j=0;j<8192;j=j+1)words[j]=16'hf00d;
  for(integer j=0;j<16384;j=j+1)dut.ram_inst.ram[j]=16'hf00d;
  repeat(4)tick();@(negedge clk);port_rst=0;repeat(8)tick();
  rc=$fscanf(32'h80000000,"%h %h %h",op,index,data);
  while(rc==3)begin
    @(negedge clk);result=0;
    case(op)
      0:transaction(0,index[4:0],data,result);
      1:transaction(1,index[4:0],data,result);
      2:begin repeat(1000)tick();case(index)
        0:result=native_writes;1:result=native_reads;2:result={31'b0,guard_enabled};
        3:result=retired;4:result={16'b0,dut.ram_inst.ram[123]};5:result={16'b0,words[0]};6:result={31'b0,dut.hps_cpu_halt};7:result={16'b0,dut.ram_inst.ram[124]};8:result={16'b0,dut.ram_inst.ram[125]};
        default:$fatal(1,"observation");endcase end
      // Test-only observations of native architectural state; never
      // exposed by physical host code, and never write guest memory.
      3:begin ck(index<16384,"RAM observation bounds");result={16'b0,dut.ram_inst.ram[index]};end
      4:begin ck(index<8192,"framebuffer observation bounds");result={16'b0,words[index]};end
      5:begin ck(data<=100000,"bounded tick");repeat(data)tick();end
      default:$fatal(1,"invalid operation");
    endcase
    $display("R %08h",result);$fflush();rc=$fscanf(32'h80000000,"%h %h %h",op,index,data);
  end
  $finish;
 end
 initial begin #400000000;$fatal(1,"full DDR cosim timeout");end
endmodule
