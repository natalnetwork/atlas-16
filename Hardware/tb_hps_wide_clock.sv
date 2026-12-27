`timescale 1ns/1ps
module tb_hps_wide_clock;
    logic clk=0; always #10 clk=~clk;
    logic physical_reset=1, locked=0, port_rst=1;
    wire clock_ready;
    atlas_pixel_pll_guard qualification(.clk(clk),.reset(physical_reset),.locked(locked),.ready(clock_ready));
    logic [4:0] host_addr=0;
    logic [31:0] host_wdata=0,core_rdata=0;
    logic host_write=0,host_read=0;
    wire [31:0] host_rdata;
    wire core_write,core_read,guard_enabled,guard_quiescent,guard_config_rejected,client_drained;
    wire hps_ready,cfg_verified,enable_request,quiesce_request,client_hold;
    wire [26:0] cfg_base_line;
    atlas_ddr_host_control dut(.*);
    logic c_req_valid=0,c_req_write=1,c_rsp_ready=0;
    logic [25:0] c_req_addr=26'h3ffffff;
    logic [15:0] c_req_wdata=16'habcd;
    logic [5:0] c_req_len=1;
    wire c_req_ready,c_rsp_valid,c_rsp_error,c_rsp_last;
    wire [15:0] c_rsp_data;
    wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready;
    wire [25:0] req_addr; wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
    atlas_ddr_client_bridge bridge(.clk(clk),.port_rst(port_rst),.client_rst(client_hold),
        .c_req_valid(c_req_valid),.c_req_write(c_req_write),.c_req_addr(c_req_addr),.c_req_wdata(c_req_wdata),.c_req_len(c_req_len),
        .c_req_ready(c_req_ready),.c_rsp_valid(c_rsp_valid),.c_rsp_error(c_rsp_error),.c_rsp_last(c_rsp_last),.c_rsp_data(c_rsp_data),
        .c_rsp_ready(c_rsp_ready),.drained(client_drained),.m_req_valid(req_valid),.m_req_write(req_write),
        .m_req_addr(req_addr),.m_req_wdata(req_wdata),.m_req_len(req_len),.m_req_ready(req_ready),
        .m_rsp_valid(rsp_valid),.m_rsp_error(rsp_error),.m_rsp_last(rsp_last),.m_rsp_data(rsp_data),.m_rsp_ready(rsp_ready));
    wire [26:0] av_address; wire [7:0] av_burstcount;wire av_read,av_write,port_reset_active;
    wire [255:0] av_writedata; wire [31:0] av_byteenable;
    logic av_waitrequest=1,av_readdatavalid=0;logic [255:0] av_readdata=0;
    atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(hps_ready),.cfg_verified(cfg_verified),
        .enable_request(enable_request),.quiesce_request(quiesce_request),.cfg_base_line(cfg_base_line),
        .enabled(guard_enabled),.quiescent(guard_quiescent),.config_rejected(guard_config_rejected),.port_reset_active(port_reset_active),
        .req_valid(req_valid),.req_write(req_write),.req_addr(req_addr),.req_wdata(req_wdata),.req_len(req_len),
        .req_ready(req_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_last(rsp_last),.rsp_data(rsp_data),.rsp_ready(rsp_ready),
        .av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),.av_writedata(av_writedata),
        .av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),.av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
    int checks=0, writes=0,arms=0;
    always @(posedge clk)begin if(av_write&&!av_waitrequest)writes<=writes+1;if(enable_request)arms<=arms+1;end
    task ck(input logic ok,input string note);begin checks++;if(ok!==1)$fatal(1,"%s @%0t",note,$time);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task wr(input [4:0] addr,input [31:0] data);begin
        @(negedge clk);host_addr=addr;host_wdata=data;host_write=1;tick();@(negedge clk);host_write=0;
    end endtask
    task arm_start;begin
        wr(3,32'h30000000);wr(0,32'ha716dd11);repeat(4)tick();
        ck(guard_enabled&&client_hold&&cfg_verified,"arm after lock retains hold");
        wr(0,32'ha716dd13);tick();ck(!client_hold,"explicit start");
    end endtask
    task lock_qualified;begin
        @(negedge clk);locked=1;
        repeat(5)begin tick();ck(!clock_ready,"qualification not yet complete");end
        tick();ck(clock_ready,"four qualification plus two synchronizer edges");
    end endtask
    initial begin
        repeat(3)tick();@(negedge clk);port_rst=0;physical_reset=0;
        repeat(2)tick();ck(!clock_ready&&client_hold&&guard_quiescent,"startup no lock");
        wr(3,32'h30000000);wr(0,32'ha716dd11);repeat(3)tick();
        ck(arms==0&&!guard_enabled&&client_hold,"cannot arm unlocked");
        lock_qualified();
        wr(0,32'ha716dd11);tick();ck(arms==0,"staging while unlocked cannot survive lock");
        wr(3,32'h30000000);@(negedge clk);locked=0;repeat(4)tick();
        lock_qualified();wr(0,32'ha716dd11);tick();
        ck(arms==0&&!guard_enabled,"previous staging invalid after lock loss even while disabled");
        arm_start();
        @(negedge clk);c_req_valid=1;#1;ck(c_req_ready,"last word ready");tick();@(negedge clk);c_req_valid=0;
        #1;ck(av_write&&av_address==27'h1bfffff&&!client_drained,"accepted write stalled");
        // Brief asynchronous lock loss between system edges; no automatic restart.
        #2;locked=0;#1;ck(clock_ready&&!client_hold,"no asynchronous change to host admission");
        #2;locked=1;tick();ck(clock_ready,"first synchronizer edge");
        tick();ck(!clock_ready&&client_hold&&quiesce_request&&!req_ready,"short loss synchronized and interlocked");
        repeat(4)tick();ck(clock_ready&&client_hold&&!guard_enabled&&cfg_verified&&!guard_quiescent,"relock does not regrant in-flight");
        wr(0,32'ha716dd13);ck(client_hold&&arms==1,"start cannot bypass drain");
        @(negedge clk);av_waitrequest=0;repeat(5)tick();
        ck(writes==1&&client_drained&&guard_quiescent&&!cfg_verified&&!hps_ready&&client_hold,"accepted write drained exactly once; capability revoked");
        ck(!c_rsp_valid,"old completion not delivered to new client");
        wr(0,32'ha716dd13);wr(0,32'ha716dd11);tick();ck(arms==1&&client_hold,"fresh staging and arm required");
        arm_start();ck(arms==2&&writes==1,"explicit restart only");
        @(negedge clk);locked=0;repeat(6)tick();
        ck(!cfg_verified&&!guard_enabled&&client_hold&&guard_quiescent,"idle lock loss revokes");
        lock_qualified();tick();ck(client_hold,"idle relock still held");
        wr(3,32'h30000000);wr(0,32'ha716dd11);
        // Fault before guard can accept ARM.
        locked=0;repeat(6)tick();ck(!guard_enabled&&client_hold&&guard_quiescent&&!cfg_verified,"fault during arming fails closed");
        lock_qualified();wr(0,32'ha716dd11);tick();ck(arms==3&&client_hold,"arming fault clears staging");
        physical_reset=1;repeat(2)tick();ck(!clock_ready,"board reset removes qualification");
        $display("PASS HPS wide PLL qualification/revoke: %0d checks, %0d arm pulses, %0d native writes",checks,arms,writes);$finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
