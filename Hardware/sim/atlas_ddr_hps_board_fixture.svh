// Simulation-only body for an exact generated HPS port-declaration stub.
// It is NOT generated HPS RTL or a hardware DDR model. The real Atlas
// Avalon mailbox agent/DDR guard/backend connect a bounded data fixture.
reg [4:0] avs_addr=0;
reg [31:0] avs_wdata=0;
reg avs_read=0,avs_write=0;
wire avs_wait,avs_rv,avs_wv;
wire [31:0] avs_rdata;
wire [1:0] avs_response;
atlas_hps_avalon_agent agent(.clk(clk_clk),.rst(!reset_reset_n),
    .avs_address(avs_addr),.avs_writedata(avs_wdata),.avs_byteenable(4'hf),
    .avs_read(avs_read),.avs_write(avs_write),.avs_waitrequest(avs_wait),
    .avs_readdata(avs_rdata),.avs_readdatavalid(avs_rv),.avs_writeresponsevalid(avs_wv),
    .avs_response(avs_response),.mailbox_addr(mailbox_ctrl_mailbox_addr),
    .mailbox_wdata(mailbox_ctrl_mailbox_wdata),.mailbox_read(mailbox_ctrl_mailbox_read),
    .mailbox_write(mailbox_ctrl_mailbox_write),.mailbox_rdata(mailbox_ctrl_mailbox_rdata),
    .protocol_fault(mailbox_ctrl_protocol_fault));
wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
wire [255:0] av_writedata;wire [31:0] av_byteenable;
reg av_readdatavalid=0,pending=0;
reg [255:0] av_readdata=0;
reg service_stall=0;
integer cycles=0,reads=0,delay_count=0;
wire av_waitrequest=service_stall||cycles%7==1;
atlas_hps_ddr_guard guard(.clk(clk_clk),.port_rst(!reset_reset_n),
    .hps_ready(ddr_ctrl_hps_ready),.cfg_verified(ddr_ctrl_cfg_verified),
    .enable_request(ddr_ctrl_enable_request),.quiesce_request(ddr_ctrl_quiesce_request),
    .cfg_base_line(ddr_ctrl_cfg_base_line),.enabled(ddr_ctrl_enabled),
    .quiescent(ddr_ctrl_quiescent),.config_rejected(ddr_ctrl_config_rejected),
    .port_reset_active(ddr_ctrl_port_reset_active),
    .req_valid(ddr_ctrl_req_valid),.req_write(ddr_ctrl_req_write),.req_addr(ddr_ctrl_req_addr),
    .req_wdata(ddr_ctrl_req_wdata),.req_len(ddr_ctrl_req_len),.req_ready(ddr_ctrl_req_ready),
    .rsp_valid(ddr_ctrl_rsp_valid),.rsp_error(ddr_ctrl_rsp_error),.rsp_last(ddr_ctrl_rsp_last),
    .rsp_data(ddr_ctrl_rsp_data),.rsp_ready(ddr_ctrl_rsp_ready),.av_address(av_address),
    .av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),
    .av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),
    .av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
always @(posedge clk_clk)begin
    cycles<=cycles+1;av_readdatavalid<=0;
    if(!reset_reset_n)pending<=0;
    else begin
        if(pending)begin
            if(delay_count==0)begin av_readdatavalid<=1;pending<=0;end
            else delay_count<=delay_count-1;
        end
        if((av_read||av_write)&&!av_waitrequest)begin
            if(av_write||pending||av_burstcount!=1||av_byteenable!=32'hffffffff||
               !guard.pending||av_address<27'h0400000||av_address>=27'h0800000)
                $fatal(1,"unexpected native board fixture access");
            reads<=reads+1;pending<=1;delay_count<=cycles%7;
            av_readdata<={16{16'h1c1c}}; // RGB332 green, not external DDR.
        end
    end
end
