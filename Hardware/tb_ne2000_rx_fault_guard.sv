`timescale 1ns/1ps
// Trusted RX fault publication port guard; actual CPU register and SRAM accesses.
// Does not pretend that a descriptor proves the SRAM payload was written.
module tb_ne2000_rx_fault_guard;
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
    logic frame_fault_valid=0;
    logic [1:0] frame_fault_kind=1;
    wire frame_fault_ready;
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
        .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b1),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d %s ready=%b curr=%h irq=%b",checks,msg,frame_fault_ready,rx_curr,irq);
        else checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input [4:0] port,input [7:0] val,input [7:0] want);
        @(negedge clk);req_valid=1;req_write=wr;req_port=port;req_wdata={8'b0,val};rsp_ready=0;
        #1;ck(req_ready,"CPU ready");tick();
        if(!rsp_valid)tick();
        ck(rsp_valid&&!rsp_error&&rsp_rdata=={8'b0,want},$sformatf("CPU port=%h wr=%b want=%h data=%h err=%b",port,wr,want,rsp_rdata,rsp_error));
        @(negedge clk);req_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
    endtask
    task claim;
        @(negedge clk);frame_begin_valid=1;#1;ck(frame_begin_ready,"acquire");tick();
        ck(frame_owned&&!req_ready,"lease excludes CPU");
        @(negedge clk);frame_begin_valid=0;
    endtask
    task release_frame;
        @(negedge clk);frame_end_valid=1;#1;ck(frame_end_ready&&!frame_commit_ready&&!frame_fault_ready,"end wins");
        tick();ck(!frame_owned&&req_ready,"released");
        @(negedge clk);frame_end_valid=0;frame_commit_valid=0;frame_fault_valid=0;
    endtask

    task offer_fault(input [1:0] kind);
        @(negedge clk);frame_fault_valid=1;frame_fault_kind=kind;#1;
        ck(frame_fault_ready&&!frame_req_ready&&!req_ready,"fault offer owns boundary");
        tick();ck(!frame_fault_ready&&!frame_commit_ready&&!frame_req_ready,"one publication per lease");
    endtask
    task commit_ok(input [7:0] pg,input [7:0] status);
        claim();@(negedge clk);frame_commit_valid=1;frame_commit_next_page=pg;
        frame_commit_status=status;#1;ck(frame_commit_ready&&!frame_req_ready,"success offer");
        tick();ck(rx_curr==pg&&!frame_fault_ready,"success published");
        release_frame();
    endtask
    function automatic [7:0] pattern(input integer idx);
        pattern=(idx==16'h0600)?8'h6d:((idx*73)^(idx>>3)^8'hb5);
    endfunction
    task dma_full(input bit wr);
        integer i;
        cpu(1,8,0,0);cpu(1,9,8'h40,0);cpu(1,10,0,0);cpu(1,11,8'h40,0);
        cpu(1,0,wr?8'h12:8'h0a,0);
        for(i=0;i<16384;i=i+1)cpu(wr,5'h10,pattern(i),wr?0:pattern(i));
        cpu(1,0,8'h22,0);cpu(1,7,8'h40,0);
    endtask
    task dma_byte(input bit wr,input [7:0] value);
        cpu(1,8,0,0);cpu(1,9,8'h46,0);cpu(1,10,1,0);cpu(1,11,0,0);
        cpu(1,0,wr?8'h12:8'h0a,0);
        cpu(wr,5'h10,value,wr?0:value);
        cpu(1,0,8'h22,0);cpu(1,7,8'h40,0);
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        frame_fault_valid=1;#1;ck(!frame_fault_ready&&!rx_started,"stopped and no lease");tick();
        @(negedge clk);frame_fault_valid=0;
        cpu(1,1,8'h46,0);cpu(1,2,8'h50,0);cpu(1,3,8'h4e,0);
        cpu(1,12,4,0); // permit broadcast
        cpu(1,0,8'h61,0);cpu(1,7,8'h46,0);cpu(1,0,8'h22,0);
        dma_full(1);
        // Initial success sets PRX / RSR then preserve both on overflow.
        commit_ok(8'h47,8'h21);
        cpu(0,7,0,1);cpu(0,12,0,8'h21);
        cpu(1,15,8'h10,0);ck(!irq,"PRX masked");
        claim();
        @(negedge clk);frame_fault_valid=1;frame_fault_kind=0;#1;
        ck(!frame_fault_ready,"invalid kind 0");tick();
        @(negedge clk);frame_fault_kind=3;#1;ck(!frame_fault_ready,"invalid kind 3");tick();
        // fault+commit and fault+byte are forbidden; neither may win.
        @(negedge clk);frame_fault_kind=2;frame_commit_valid=1;frame_commit_next_page=8'h48;
        #1;ck(!frame_fault_ready&&!frame_commit_ready,"conflicting publications blocked");tick();
        @(negedge clk);frame_commit_valid=0;frame_req_valid=1;frame_req_write=1;frame_addr=16'h4600;frame_wdata=8'hff;
        #1;ck(!frame_fault_ready&&!frame_req_ready,"fault and byte blocked");tick();
        @(negedge clk);frame_req_valid=0;frame_fault_valid=0;
        ck(rx_curr==8'h47&&!irq,"conflicts unchanged");
        // Even a read with a response not drained precludes fault publication.
        frame_req_valid=1;frame_req_write=0;#1;ck(frame_req_ready,"read accepted");tick();
        @(negedge clk);frame_req_valid=0;frame_fault_valid=1;
        repeat(3)begin tick();ck(!frame_fault_ready&&rx_curr==8'h47&&!irq,"response barrier");end
        ck(frame_rsp_valid&&frame_rdata==8'h6d,"sentinel preserved");
        @(negedge clk);frame_rsp_ready=1;tick();ck(frame_fault_ready&&!irq,"drained before OVW");
        @(negedge clk);frame_rsp_ready=0;tick();ck(irq&&rx_curr==8'h47&&!frame_fault_ready,"OVW published once, no CURR");
        @(negedge clk);frame_fault_kind=1;repeat(3)begin tick();ck(!frame_fault_ready,"defend against duplicate RXE");end
        release_frame();
        cpu(0,7,0,8'h11);cpu(0,12,0,8'h21);
        cpu(1,7,8'h10,0);ck(!irq,"OVW W1C");cpu(0,7,0,1);cpu(0,12,0,8'h21);
        dma_byte(0,8'h6d);
        // RXE clears RSR, preserves PRX and does not change CURR.
        cpu(1,15,0,0);
        claim();offer_fault(1);ck(!irq&&rx_curr==8'h47,"RXE masked");
        @(negedge clk);frame_fault_valid=0;frame_commit_valid=1;#1;ck(!frame_commit_ready&&!frame_req_ready,"cannot publish success after fault");
        tick();release_frame();
        cpu(0,7,0,5);cpu(0,12,0,0);
        cpu(1,15,4,0);ck(irq,"masked RXE persisted");
        cpu(1,7,4,0);ck(!irq,"RXE W1C");cpu(0,7,0,1);cpu(0,12,0,0);
        // Subsequent success can set RSR again; fault after release is not accepted.
        commit_ok(8'h48,1);
        @(negedge clk);frame_fault_valid=1;#1;ck(!frame_fault_ready,"no lease");tick();
        @(negedge clk);frame_fault_valid=0;
        cpu(0,12,0,1);cpu(0,7,0,1);
        claim();@(negedge clk);frame_fault_valid=1;frame_fault_kind=1;frame_end_valid=1;
        #1;ck(frame_end_ready&&!frame_fault_ready,"release wins");tick();ck(!frame_owned,"released");
        @(negedge clk);frame_fault_valid=0;frame_end_valid=0;
        cpu(0,7,0,1);cpu(0,12,0,1);
        // Bad geometry must not publish RXE/OVW.
        cpu(1,3,8'h40,0);claim();
        @(negedge clk);frame_fault_valid=1;frame_fault_kind=1;#1;ck(!frame_fault_ready,"invalid geometry");tick();
        @(negedge clk);frame_fault_kind=2;#1;ck(!frame_fault_ready,"invalid geometry overflow");tick();release_frame();
        cpu(0,7,0,1);cpu(0,12,0,1);
        // Monitor mode filters valid frames before overflow, but malformed
        // descriptor length still produces RXE. Sticky bits remain independent.
        cpu(1,3,8'h4e,0);cpu(1,12,8'h20,0);
        claim();@(negedge clk);frame_fault_valid=1;frame_fault_kind=2;
        #1;ck(!frame_fault_ready,"monitor excludes overflow");tick();release_frame();
        cpu(0,7,0,1);cpu(0,12,0,1);
        claim();offer_fault(1);release_frame();
        cpu(0,7,0,5);cpu(0,12,0,0);
        cpu(1,12,4,0);cpu(1,15,8'h14,0);ck(irq,"RXE unmasked");
        claim();offer_fault(2);release_frame();
        cpu(0,7,0,8'h15);cpu(0,12,0,0);
        cpu(1,7,4,0);ck(irq,"OVW survives RXE ACK");
        cpu(1,7,8'h10,0);ck(!irq,"OVW independent ACK");
        // Reset preempts even an otherwise valid fault offer.
        cpu(1,3,8'h4e,0);claim();
        @(negedge clk);frame_fault_valid=1;frame_fault_kind=1;#1;ck(frame_fault_ready,"fault offer before reset");
        rst=1;#1;ck(!frame_fault_ready&&!irq,"reset blocks offer");tick();ck(!frame_owned&&rx_curr==0,"reset clears lease");
        @(negedge clk);rst=0;frame_fault_valid=0;
        cpu(0,7,0,8'h80);cpu(0,12,0,0);
        dma_full(0);
        $display("PASS receive fault guard %0d checks, full 16384-byte SRAM write/read",checks);$finish;
    end
    initial begin #3000000;$fatal(1,"timeout");end
endmodule
