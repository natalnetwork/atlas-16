`timescale 1ns/1ps
// Trusted publication port guard / CPU-visible register contract in isolation.
// Does not pretend that a descriptor proves the SRAM payload was written.
module tb_ne2000_rx_commit_guard;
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
    logic frame_commit_valid=0;
    wire frame_commit_ready;
    logic [7:0] frame_commit_next_page=8'h47,frame_commit_status=1;
    logic [15:0] frame_commit_count=64;
    wire [7:0] rx_pstart,rx_pstop,rx_bnry,rx_curr;
    wire [47:0] rx_station_mac;
    wire rx_allow_broadcast,rx_monitor,rx_started;
    atlas_ne2000_probe #(.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1)) dut(
        .tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b1),.tx_snapshot_ok(1'b1),
        .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(1'b1),.tx_complete_ok(1'b1),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),
        .tx_admit_ready(1'b0),.tx_pending(),.tx_cancel_now(),.tx_reserved(),.tx_tpsr(),.tx_tbcr(),.tx_begin_valid(1'b1),.tx_end_valid(1'b1),
        .tx_begin_ready(),.tx_end_ready(),.tx_owned(),.tx_req_valid(1'b1),
        .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b1),.frame_fault_valid(1'b0),.frame_fault_kind(2'd0),.frame_fault_ready(),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d %s ready=%b curr=%h irq=%b",checks,msg,frame_commit_ready,rx_curr,irq);
        else checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input [4:0] port,input [7:0] val,input [7:0] want);
        @(negedge clk);req_valid=1;req_write=wr;req_port=port;req_wdata={8'b0,val};rsp_ready=0;
        #1;ck(req_ready,"CPU ready");tick();ck(rsp_valid&&!rsp_error&&rsp_rdata=={8'b0,want},"CPU register");
        @(negedge clk);req_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
    endtask
    task claim;
        @(negedge clk);frame_begin_valid=1;#1;ck(frame_begin_ready,"acquire");tick();
        ck(frame_owned&&!req_ready,"lease excludes CPU");
        @(negedge clk);frame_begin_valid=0;
    endtask
    task release_frame;
        @(negedge clk);frame_end_valid=1;#1;ck(frame_end_ready&&!frame_commit_ready,"end wins");
        tick();ck(!frame_owned&&req_ready,"released");
        @(negedge clk);frame_end_valid=0;frame_commit_valid=0;
    endtask
    task reject(input [7:0] next_page,status,input [15:0] count);
        @(negedge clk);frame_commit_valid=1;frame_commit_next_page=next_page;
        frame_commit_status=status;frame_commit_count=count;#1;
        ck(!frame_commit_ready,"invalid descriptor refused");tick();
        ck(rx_curr==8'h46&&!irq,"no metadata on rejection");
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        frame_commit_valid=1;#1;ck(!frame_commit_ready&&!rx_started,"no lease / stopped");tick();
        @(negedge clk);frame_commit_valid=0;
        cpu(1,1,8'h46,0);cpu(1,2,8'h50,0);cpu(1,3,8'h4e,0);
        cpu(1,0,8'h61,0);cpu(1,7,8'h46,0);cpu(1,0,8'h22,0);
        cpu(1,15,1,0);
        // Produce RDC, masked, and verify it survives PRX publication/ACK.
        cpu(1,8,0,0);cpu(1,9,0,0);cpu(1,10,0,0);cpu(1,11,0,0);
        cpu(1,0,8'h0a,0);cpu(0,7,0,8'h40);
        claim();
        reject(8'h45,1,64);reject(8'h50,1,64);reject(8'h46,1,64);
        reject(8'h4e,1,64);reject(8'h47,0,64);reject(8'h47,8'h21,64);
        reject(8'h47,1,63);reject(8'h47,1,1519);
        // Byte request wins neither a simultaneously asserted commit nor release.
        @(negedge clk);frame_commit_valid=0;frame_req_valid=1;frame_req_write=1;frame_addr=16'h4600;
        frame_wdata=8'h41;#1;ck(frame_req_ready,"byte accepted");tick();
        @(negedge clk);frame_req_valid=0;frame_commit_valid=1;frame_commit_next_page=8'h47;
        frame_commit_status=1;frame_commit_count=64;#1;
        ck(frame_rsp_valid&&!frame_commit_ready,"response not drained");
        repeat(3)begin tick();ck(!frame_commit_ready&&!irq&&rx_curr==8'h46,"hold response, no commit");end
        @(negedge clk);frame_rsp_ready=1;tick();
        ck(!frame_rsp_valid&&frame_commit_ready&&!irq,"drained, ready but not committed");
        @(negedge clk);frame_rsp_ready=0;tick();
        ck(rx_curr==8'h47&&irq&&!frame_commit_ready&&!frame_req_ready,"one commit, no later bytes or duplicate");
        @(negedge clk);frame_commit_next_page=8'h48;repeat(3)begin tick();
            ck(rx_curr==8'h47&&!frame_commit_ready,"duplicate rejected");end
        release_frame();
        cpu(0,7,0,8'h41);cpu(0,12,0,1);
        cpu(1,7,1,0);ck(!irq,"PRX ACK masked RDC");cpu(0,7,0,8'h40);cpu(0,12,0,1);
        cpu(1,15,8'h40,0);ck(irq,"RDC unaffected");cpu(1,7,8'h40,0);ck(!irq,"RDC ACK");
        // Valid descriptor + release concurrently never publishes a new page.
        claim();@(negedge clk);frame_commit_valid=1;frame_commit_next_page=8'h48;
        frame_commit_status=1;frame_commit_count=64;frame_end_valid=1;#1;
        ck(frame_end_ready&&!frame_commit_ready,"simultaneous release wins");tick();
        ck(!frame_owned&&rx_curr==8'h47&&!irq,"released without publication");
        @(negedge clk);frame_commit_valid=0;frame_end_valid=0;
        cpu(0,7,0,0);cpu(1,0,8'h62,0);cpu(0,7,0,8'h47);
        // Reset masks and clears publication state, and lease/control registers.
        @(negedge clk);rst=1;tick();ck(!irq&&!frame_owned&&!frame_commit_ready&&rx_curr==0,"reset");
        $display("PASS receive commit guard %0d checks",checks);$finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
