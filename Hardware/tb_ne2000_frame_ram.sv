`timescale 1ns/1ps
module tb_ne2000_frame_ram;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    logic frame_begin_valid=0,frame_end_valid=0,frame_req_valid=0,frame_req_write=0,frame_rsp_ready=0;
    logic [15:0] frame_addr=0;
    logic [7:0] frame_wdata=0;
    wire frame_begin_ready,frame_end_ready,frame_owned,frame_req_ready,frame_rsp_valid,frame_rsp_error;
    wire [7:0] frame_rdata;
    atlas_ne2000_probe #(.ENABLE_FRAME(1)) dut(
        .tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b1),.tx_snapshot_ok(1'b1),
        .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(1'b1),.tx_complete_ok(1'b1),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),
        .tx_admit_ready(1'b0),.tx_pending(),.tx_cancel_now(),.tx_reserved(),.tx_tpsr(),.tx_tbcr(),.tx_begin_valid(1'b1),.tx_end_valid(1'b1),
        .tx_begin_ready(),.tx_end_ready(),.tx_owned(),.tx_req_valid(1'b1),
        .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b1), .frame_fault_valid(1'b1),.frame_fault_kind(2'd1),.frame_fault_ready(),.frame_commit_valid(1'b1),.frame_commit_ready(),.frame_commit_next_page(8'h47),
        .frame_commit_status(8'h01),.frame_commit_count(16'd64),
        .rx_pstart(),.rx_pstop(),.rx_bnry(),.rx_curr(),.rx_station_mac(),
        .rx_allow_broadcast(),.rx_monitor(),.rx_started(),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0,i,j;
    function [7:0] pat(input integer x);
        pat=(x*73)^(x>>3)^8'hb5;
    endfunction
    task ck(input logic good);
        if(good!==1'b1) $fatal(1,"check %0d addr=%h owned=%b ready=%b frame_valid=%b data=%h error=%b",checks,frame_addr,frame_owned,req_ready,frame_rsp_valid,frame_rdata,frame_rsp_error);
        else checks=checks+1;
    endtask
    task tick;
        @(posedge clk);#1;
    endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input [15:0] want);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1; ck(req_ready);tick();
        while(!rsp_valid)tick();
        ck(!rsp_error&&rsp_rdata==want&&!frame_owned);
        @(negedge clk);req_valid=0;rsp_ready=1;tick();
        ck(!rsp_valid);
        @(negedge clk);rsp_ready=0;
    endtask
    task descriptor(input [15:0] addr,count,input bit write_op);
        cpu(1,0,14,1,0);cpu(1,0,8,{8'b0,addr[7:0]},0);cpu(1,0,9,{8'b0,addr[15:8]},0);
        cpu(1,0,10,{8'b0,count[7:0]},0);cpu(1,0,11,{8'b0,count[15:8]},0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0);
    endtask
    task claim;
        @(negedge clk);frame_begin_valid=1;#1;ck(frame_begin_ready);tick();
        ck(frame_owned&&!req_ready&&!frame_begin_ready);
        @(negedge clk);frame_begin_valid=0;
    endtask
    task release_frame;
        @(negedge clk);frame_end_valid=1;#1;ck(frame_end_ready);tick();
        ck(!frame_owned&&req_ready);
        @(negedge clk);frame_end_valid=0;
    endtask
    task frame_op(input bit wr,input [15:0] address,input [7:0] value,input bit error_want,input [7:0] want,input integer stall);
        @(negedge clk);frame_req_valid=1;frame_req_write=wr;frame_addr=address;frame_wdata=value;frame_rsp_ready=0;
        #1;ck(frame_req_ready&&!req_ready);tick();
        while(!frame_rsp_valid)tick();
        ck(frame_rsp_error==error_want&&frame_rdata==want&&frame_owned&&!frame_req_ready&&!frame_end_ready);
        repeat(stall)begin tick();ck(frame_rsp_valid&&frame_rsp_error==error_want&&frame_rdata==want&&!req_ready&&!frame_end_ready);end
        @(negedge clk);frame_req_valid=0;frame_rsp_ready=1;tick();
        ck(!frame_rsp_valid&&frame_owned);
        @(negedge clk);frame_rsp_ready=0;
    endtask
    initial begin
        tick();@(negedge clk);rst=0;frame_begin_valid=1;#1;
        ck(!frame_begin_ready&&!frame_req_ready);tick();ck(!frame_owned);
        @(negedge clk);frame_begin_valid=0;
        cpu(1,0,0,16'h22,0);
        descriptor(16'h4000,16'h4000,1);
        // No frame claim during an armed DMA, even when CPU port idle.
        @(negedge clk);frame_begin_valid=1;#1;ck(!frame_begin_ready);tick();ck(!frame_owned);
        @(negedge clk);frame_begin_valid=0;
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{pat(i*2+1),pat(i*2)},0);
        // A CPU request wins over a simultaneous frame claim.
        @(negedge clk);frame_begin_valid=1;req_valid=1;req_write=0;req_word=0;req_port=0;#1;
        ck(req_ready&&!frame_begin_ready);tick();ck(rsp_valid&&!frame_owned&&!frame_begin_ready);
        @(negedge clk);req_valid=0;rsp_ready=1;tick();
        ck(frame_begin_ready);tick();ck(frame_owned);
        @(negedge clk);frame_begin_valid=0;rsp_ready=0;
        // Hold a CPU reset-port request while frame owns SRAM. Must not reset or acknowledge.
        req_valid=1;req_write=0;req_word=0;req_port=31;
        for(i=0;i<16384;i=i+1)frame_op(0,16'h4000+i,0,0,pat(i),i%3);
        ck(!rsp_valid);
        @(negedge clk);req_valid=0;
        frame_op(1,16'h3fff,8'hff,1,0,2);
        frame_op(1,16'h8000,8'hff,1,0,2);
        frame_op(0,16'h0000,0,1,0,2);
        frame_op(0,16'hffff,0,1,0,2);
        // Full-range preflight: neither invalid write may alias the
        // physical beginning/end of packet SRAM.
        frame_op(0,16'h4000,0,0,pat(0),0);
        frame_op(0,16'h7fff,0,0,pat(16383),0);
        for(i=0;i<16384;i=i+1)frame_op(1,16'h4000+i,~pat(i),0,0,i%2);
        // A CPU request held until release is not accepted on the
        // release edge itself; it is serviced once on the next edge.
        @(negedge clk);req_valid=1;req_write=0;req_word=0;req_port=0;rsp_ready=0;
        #1;ck(!req_ready);
        release_frame();
        ck(!rsp_valid&&req_ready);
        tick();ck(rsp_valid&&!rsp_error&&rsp_rdata==16'h12&&!req_ready);
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid&&req_ready);
        @(negedge clk);rsp_ready=0;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,{~pat(i*2+1),~pat(i*2)});
        // End and a new byte request coincide: end has priority, no write.
        claim();
        @(negedge clk);frame_end_valid=1;frame_req_valid=1;frame_req_write=1;frame_addr=16'h4000;frame_wdata=8'ha5;#1;
        ck(frame_end_ready&&!frame_req_ready);tick();ck(!frame_owned&&!frame_rsp_valid);
        @(negedge clk);frame_end_valid=0;frame_req_valid=0;
        claim();
        frame_op(0,16'h4000,0,0,~pat(0),0);
        // Reset cancels synchronous pending read and relinquishes ownership.
        @(negedge clk);frame_req_valid=1;frame_req_write=0;frame_addr=16'h4000;#1;ck(frame_req_ready);tick();
        ck(!frame_rsp_valid);
        @(negedge clk);rst=1;frame_req_valid=0;tick();ck(!frame_owned&&!frame_rsp_valid&&!req_ready);
        @(negedge clk);rst=0;cpu(0,0,0,0,16'h21);
        cpu(1,0,0,16'h22,0);claim();
        frame_op(0,16'h4000,0,0,~pat(0),0);
        // Reset blocks a presented write and invalidates a held response.
        @(negedge clk);rst=1;frame_req_valid=1;frame_req_write=1;frame_addr=16'h4000;frame_wdata=0;#1;ck(!frame_req_ready);tick();
        @(negedge clk);rst=0;frame_req_valid=0;
        cpu(1,0,0,16'h22,0);claim();
        frame_op(0,16'h4000,0,0,~pat(0),0);
        @(negedge clk);frame_req_valid=1;frame_req_write=0;frame_addr=16'h4001;tick();tick();ck(frame_rsp_valid);
        @(negedge clk);rst=1;frame_req_valid=0;tick();ck(!frame_rsp_valid&&!frame_owned);
        $display("PASS frame SRAM ownership %0d checks, full 16384-byte cross-port reads/writes",checks);
        $finish;
    end
    initial begin #20000000;$fatal(1,"timeout");end
endmodule
