`timescale 1ns/1ps
// Actual probe ticket lifecycle, independent status publication and cancellation.
module tb_ne2000_tx_ticket;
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
    logic frame_commit_valid=0,frame_fault_valid=0;
    logic [7:0] frame_commit_next_page=0,frame_commit_status=0;
    logic [15:0] frame_commit_count=0;
    logic [1:0] frame_fault_kind=0;
    wire frame_commit_ready,frame_fault_ready;
    wire [7:0] rx_pstart,rx_pstop,rx_bnry,rx_curr;
    wire [47:0] rx_station_mac;
    wire rx_allow_broadcast,rx_monitor,rx_started;
    logic tx_admit_ready=1;
    wire tx_pending,tx_cancel_now;
    wire tx_reserved,tx_begin_ready,tx_end_ready,tx_owned,tx_req_ready,tx_rsp_valid,tx_rsp_error;
    wire [7:0] tx_tpsr,tx_rdata;
    wire [15:0] tx_tbcr;
    logic tx_begin_valid=0,tx_end_valid=0,tx_req_valid=0,tx_rsp_ready=0;
    logic [15:0] tx_addr=0;
    wire [63:0] tx_ticket;
    wire tx_armed,tx_snapshot_ready,tx_snapshot_accepted,tx_complete_ready,tx_complete_accepted;
    logic tx_snapshot_valid=0,tx_snapshot_ok=0,tx_complete_valid=0,tx_complete_ok=0;
    logic [63:0] tx_snapshot_ticket=0,tx_complete_ticket=0;
    // Small counter exercises saturation without ever forcing internal state.
    atlas_ne2000_probe #(.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1),.ENABLE_TX(1),.TX_TICKET_BITS(3)) dut(.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0,i,j,seq;
    logic [63:0] expected_ticket;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
        checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input bit err,input [15:0] want_data);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(rsp_error==err&&rsp_rdata===want_data,"CPU response");
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"response drained");
        @(negedge clk);rsp_ready=0;
    endtask
    task configure(input [7:0] tpsr,input [15:0] count);
        cpu(0,0,31,0,0,0);cpu(1,0,1,16'h46,0,0);cpu(1,0,2,16'h50,0,0);cpu(1,0,3,16'h4e,0,0);
        cpu(1,0,4,{8'b0,tpsr},0,0);cpu(1,0,5,{8'b0,count[7:0]},0,0);cpu(1,0,6,{8'b0,count[15:8]},0,0);
        cpu(1,0,0,16'h61,0,0);cpu(1,0,7,16'h46,0,0);cpu(1,0,0,16'h22,0,0);
    endtask
    task descriptor(input [15:0] address,count,input bit write_op);
        cpu(1,0,14,1,0,0);cpu(1,0,8,{8'b0,address[7:0]},0,0);cpu(1,0,9,{8'b0,address[15:8]},0,0);
        cpu(1,0,10,{8'b0,count[7:0]},0,0);cpu(1,0,11,{8'b0,count[15:8]},0,0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0,0);
    endtask
    function automatic [7:0] pattern(input integer k);pattern=(k*73)^(k>>4)^8'hb5;endfunction
    task snapshot(input [63:0] ticket,input bit ok,input bit accepted);
        @(negedge clk);tx_snapshot_valid=1;tx_snapshot_ticket=ticket;tx_snapshot_ok=ok;#1;
        ck(tx_snapshot_ready&&tx_snapshot_accepted==accepted,"snapshot decision");tick();
        @(negedge clk);tx_snapshot_valid=0;
    endtask
    task complete(input [63:0] ticket,input bit ok,input bit accepted);
        @(negedge clk);tx_complete_valid=1;tx_complete_ticket=ticket;tx_complete_ok=ok;#1;
        ck(tx_complete_ready&&tx_complete_accepted==accepted,"completion decision");tick();
        @(negedge clk);tx_complete_valid=0;
    endtask
    task submit(input [63:0] want);
        cpu(1,0,0,16'h26,0,0);
        ck(tx_pending&&tx_reserved&&tx_ticket==want&&!tx_armed,"unique nonzero ticket at command");
        @(negedge clk);tx_snapshot_valid=1;tx_snapshot_ticket=want;tx_snapshot_ok=1;
        tx_complete_valid=1;tx_complete_ticket=want;tx_complete_ok=1;#1;
        ck(!tx_snapshot_ready&&!tx_complete_ready&&!tx_armed,"copy not drained");
        tx_begin_valid=1;tick();ck(tx_owned,"copy claims");
        @(negedge clk);tx_begin_valid=0;tx_end_valid=1;tick();ck(!tx_owned&&!tx_reserved&&tx_pending,"copy releases");
        @(negedge clk);tx_end_valid=0;tx_snapshot_valid=0;tx_complete_valid=0;
        ck(!tx_armed,"premature reports never accepted");
        cpu(0,0,4,0,0,0); // TSR clears on submission
    endtask
    task competing_stop(input [63:0] ticket,input bit use_reset);
        @(negedge clk);tx_complete_valid=1;tx_complete_ticket=ticket;tx_complete_ok=1;
        req_valid=1;req_write=!use_reset;req_word=0;req_port=use_reset?31:0;req_wdata=16'h21;#1;
        ck(req_ready&&tx_cancel_now&&!tx_complete_ready&&!tx_complete_accepted,"guest cancel wins same edge");
        tick();ck(rsp_valid&&!rsp_error&&!tx_pending&&!tx_armed&&tx_ticket==0,"canceled ticket invalid");
        @(negedge clk);req_valid=0;rsp_ready=1;tick();
        @(negedge clk);rsp_ready=0;tx_complete_valid=0;
        complete(ticket,1,0);
        cpu(0,0,4,0,0,0);
        cpu(0,0,7,0,0,16'h80);
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        ck(!tx_pending&&!tx_armed&&tx_ticket==0,"reset ticket");
        configure(8'h40,60);
        // Full memory stays intact across every status event.
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{pattern(i*2+1),pattern(i*2)},0,0);
        cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,15,16'h0a,0,0);
        submit(1);
        complete(1,1,0);complete(0,1,0);snapshot(2,1,0);snapshot(64'h8000000000000001,1,0);ck(!tx_armed&&tx_pending,"wrong and early");
        // Arm and matching completion on same edge: only arm takes effect.
        @(negedge clk);tx_snapshot_valid=1;tx_snapshot_ticket=1;tx_snapshot_ok=1;
        tx_complete_valid=1;tx_complete_ticket=1;tx_complete_ok=1;#1;
        ck(tx_snapshot_ready&&tx_snapshot_accepted&&tx_complete_ready&&!tx_complete_accepted,"arm is not completion");tick();
        ck(tx_pending&&tx_armed,"armed pending");
        @(negedge clk);tx_snapshot_valid=0;tx_complete_valid=0;
        snapshot(1,0,0);complete(2,0,0);complete(64'h8000000000000001,1,0);ck(tx_pending&&tx_armed&&!irq,"duplicate/wrong no effect");
        // A registered CPU response is immutable; completion can use a
        // non-accept edge even while a subsequent request is held valid.
        @(negedge clk);req_valid=1;req_write=0;req_word=0;req_port=0;req_wdata=0;tick();
        ck(rsp_valid&&rsp_rdata==16'h26,"TXP visible");
        @(negedge clk);tx_complete_valid=1;tx_complete_ticket=1;tx_complete_ok=1;
        #1;ck(!req_ready&&tx_complete_ready&&tx_complete_accepted,"completion on non-accept edge");tick();
        ck(!tx_pending&&!tx_armed&&tx_ticket==0&&irq,"PTX completion");
        repeat(4)begin tick();ck(rsp_valid&&rsp_rdata==16'h26&&!tx_complete_accepted,"frozen CPU response despite completion");end
        @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"CPU response drains");
        @(negedge clk);rsp_ready=0;tx_complete_valid=0;
        cpu(0,0,4,0,0,1);cpu(0,0,7,0,0,2);cpu(0,0,0,0,0,16'h22);
        complete(1,0,0);cpu(0,0,4,0,0,1);
        cpu(1,0,15,0,0,0);ck(!irq,"mask gates not clears");
        cpu(0,0,7,0,0,2);cpu(1,0,15,16'h0a,0,0);ck(irq,"unmask sticky");
        submit(2);complete(1,1,0);snapshot(2,1,1);
        // RX owner blocks completion until release.
        @(negedge clk);frame_begin_valid=1;tick();ck(frame_owned,"RX claim");
        @(negedge clk);frame_begin_valid=0;tx_complete_valid=1;tx_complete_ticket=2;tx_complete_ok=0;
        repeat(3)begin #1;ck(!tx_complete_ready&&tx_pending,"RX blocks publication");tick();end
        frame_commit_valid=1;frame_commit_next_page=8'h47;frame_commit_status=1;frame_commit_count=64;
        #1;ck(frame_commit_ready&&!tx_complete_ready,"PRX publication precedes TX");tick();
        @(negedge clk);frame_commit_valid=0;
        @(negedge clk);frame_end_valid=1;tick();ck(!frame_owned&&tx_complete_ready&&tx_complete_accepted,"RX drained");tick();
        @(negedge clk);frame_end_valid=0;tx_complete_valid=0;
        cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,11);
        cpu(1,0,7,2,0,0);ck(irq,"independent TXE");
        cpu(0,0,7,0,0,9);cpu(1,0,7,8,0,0);ck(!irq,"W1C");
        cpu(0,0,7,0,0,1);cpu(1,0,7,1,0,0);
        cpu(0,0,4,0,0,8); // W1C does not clear TSR
        submit(3);snapshot(3,1,1);competing_stop(3,0);
        cpu(1,0,0,16'h22,0,0);submit(4);snapshot(4,1,1);competing_stop(4,1);
        configure(8'h40,60);
        submit(5);snapshot(4,0,0);snapshot(5,0,1);ck(!tx_pending&&!tx_armed,"local copy failure");
        cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,8);complete(5,1,0);
        cpu(1,0,7,8,0,0);submit(6);snapshot(6,1,1);complete(6,1,1);
        cpu(1,0,7,2,0,0);submit(7);snapshot(7,1,1);complete(7,1,1);
        cpu(1,0,7,2,0,0);
        cpu(1,0,0,16'h26,1,0);ck(!tx_pending&&tx_ticket==0,"saturation rejected");
        configure(8'h40,60);cpu(1,0,0,16'h26,1,0);ck(!tx_pending,"guest reset cannot recycle ticket");
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{pattern(i*2+1),pattern(i*2)});
        @(negedge clk);rst=1;tick();ck(!tx_snapshot_ready&&!tx_complete_ready&&!tx_pending,"shared reset");
        @(negedge clk);rst=0;configure(8'h40,60);submit(1);
        snapshot(1,1,1);complete(1,1,1);cpu(0,0,4,0,0,1);
        $display("PASS TX ticket and guest status %0d checks",checks);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
