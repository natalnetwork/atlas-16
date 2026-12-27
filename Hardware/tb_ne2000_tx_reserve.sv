`timescale 1ns/1ps
// Guest TXP acceptance must reserve real packet SRAM before any later CPU/RX access.
module tb_ne2000_tx_reserve;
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
    atlas_ne2000_probe #(.ENABLE_FRAME(1),.ENABLE_RX_COMMIT(1),.ENABLE_TX(1)) dut(.tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b0),.tx_snapshot_ok(1'b0),
        .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(1'b0),.tx_complete_ok(1'b0),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0,i,j;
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
    task txbyte(input [15:0] addr,input bit err,input [7:0] value);
        @(negedge clk);tx_req_valid=1;tx_addr=addr;tx_rsp_ready=0;#1;
        ck(tx_req_ready&&!frame_req_ready&&!frame_commit_ready&&!frame_fault_ready&&!req_ready,"sole TX read owner");tick();
        @(negedge clk);tx_req_valid=0;tx_addr=16'hffff;
        while(!tx_rsp_valid)tick();
        ck(tx_rsp_error==err&&tx_rdata===value&&!frame_rsp_valid,"TX byte");
        for(j=0;j<2;j=j+1)begin
            tx_end_valid=1;frame_rsp_ready=1;#1;ck(!tx_end_ready&&!tx_req_ready,"no release while response held");
            tick();ck(tx_rsp_valid&&tx_rsp_error==err&&tx_rdata===value,"response stable");
        end
        @(negedge clk);tx_end_valid=0;frame_rsp_ready=0;tx_rsp_ready=1;tick();ck(!tx_rsp_valid,"TX drained");
        @(negedge clk);tx_rsp_ready=0;
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        configure(8'h40,60);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{pattern(i*2+1),pattern(i*2)},0,0);
        // Reject while DMA active, then abort DMA without a TX reservation.
        descriptor(16'h4000,2,0);
        cpu(1,0,0,16'h26,1,0);ck(!tx_reserved,"DMA busy rejected");
        cpu(1,0,0,16'h22,0,0);
        configure(8'h45,257);cpu(1,0,0,16'h26,1,0);ck(!tx_reserved,"partition overflow rejected");
        configure(8'h40,59);cpu(1,0,0,16'h26,1,0);
        configure(8'h45,256);
        tx_admit_ready=0;
        cpu(1,0,0,16'h26,1,0);ck(!tx_reserved&&!tx_pending,"busy stage rejects TXP");
        tx_admit_ready=1;
        cpu(1,0,15,16'h7f,0,0); // all IRQ sources unmasked
        // Command wins competing RX claim and reserves at acceptance, not response.
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;
        frame_begin_valid=1;tx_begin_valid=1;#1;ck(req_ready&&!frame_begin_ready&&!tx_begin_ready,"CPU command wins");
        tick();ck(rsp_valid&&!rsp_error&&tx_reserved&&!tx_owned,"accepted TXP reserves immediately");
        ck(tx_tpsr==8'h45&&tx_tbcr==256,"frozen descriptor");
        @(negedge clk);req_valid=0;
        repeat(5)begin tick();ck(rsp_valid&&!tx_begin_ready&&!frame_begin_ready&&!req_ready,"response stall excludes competitors");end
        @(negedge clk);rsp_ready=1;tick();ck(!rsp_valid&&tx_begin_ready&&!frame_begin_ready&&!req_ready,"response drains before lease");
        // Even a continuously presented CPU command cannot starve the reserved TX owner.
        @(negedge clk);rsp_ready=0;req_valid=1;req_port=4;req_wdata=16'h40;tick();
        ck(tx_owned&&!frame_owned&&!req_ready&&!frame_begin_ready,"TX claims despite held CPU request");
        @(negedge clk);tx_begin_valid=0;
        frame_commit_valid=1;frame_commit_next_page=8'h47;frame_commit_status=1;frame_commit_count=64;
        frame_fault_valid=1;frame_fault_kind=1;
        for(i=0;i<256;i=i+1)begin
            frame_commit_valid=i[0];frame_fault_valid=!i[0];
            txbyte(16'h4500+i,0,pattern(16'h500+i));
        end
        txbyte(16'h44ff,1,0);txbyte(16'h4600,1,0);txbyte(16'hffff,1,0);
        @(negedge clk);tx_end_valid=1;tx_req_valid=1;tx_addr=16'h4500;#1;
        ck(tx_end_ready&&!tx_req_ready,"release wins new read");tick();
        ck(!tx_owned&&!tx_reserved&&req_ready&&!frame_begin_ready,"reservation released, CPU wins");
        @(negedge clk);tx_end_valid=0;tx_req_valid=0;req_valid=0;frame_begin_valid=0;frame_commit_valid=0;frame_fault_valid=0;
        ck(!irq,"no fabricated send IRQ on copy release");
        cpu(0,0,7,0,0,0);
        cpu(0,0,0,0,0,16'h26); // TXP stays pending until future completion or STOP.
        cpu(1,0,0,16'h62,0,0);
        cpu(0,0,0,0,0,16'h66);
        cpu(1,0,0,16'h22,0,0);
        // RX may claim again while TXP pending, but never sees the TX owner.
        @(negedge clk);frame_begin_valid=1;#1;ck(frame_begin_ready&&!tx_begin_ready,"RX available after copy");
        tick();ck(frame_owned&&!tx_owned&&!req_ready,"RX owns and excludes CPU");
        @(negedge clk);frame_begin_valid=0;frame_req_valid=1;frame_addr=16'h4600;#1;
        ck(frame_req_ready&&!tx_req_ready,"RX reads outside TX partition");tick();
        @(negedge clk);frame_req_valid=0;while(!frame_rsp_valid)tick();
        ck(!frame_rsp_error&&frame_rdata==pattern(16'h600)&&!tx_rsp_valid,"RX response isolated");
        @(negedge clk);frame_rsp_ready=1;tick();
        @(negedge clk);frame_rsp_ready=0;frame_end_valid=1;tick();ck(!frame_owned,"RX release");
        @(negedge clk);frame_end_valid=0;
        cpu(0,0,0,0,0,16'h26);
        cpu(1,0,0,16'h26,1,0);ck(!tx_reserved,"second TXP rejected");
        cpu(1,0,0,16'h21,0,0);cpu(0,0,0,0,0,16'h21);
        cpu(1,0,0,16'h26,1,0);ck(!tx_reserved,"stopped TXP rejected");
        // Verify all original NIC bytes after copy and rejected descriptors.
        cpu(1,0,0,16'h22,0,0);descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{pattern(i*2+1),pattern(i*2)});
        configure(8'h40,60);cpu(1,0,0,16'h26,0,0);
        @(negedge clk);tx_begin_valid=1;tick();ck(tx_owned,"restart claim");
        @(negedge clk);tx_begin_valid=0;tx_req_valid=1;tx_addr=16'h4000;tick();
        @(negedge clk);rst=1;tick();ck(!tx_reserved&&!tx_owned&&!tx_rsp_valid&&!req_ready,"shared reset discards request");
        @(negedge clk);rst=0;tx_req_valid=0;cpu(0,0,0,0,0,16'h21);
        // Shared reset while a command response is held must also clear reservation.
        configure(8'h40,60);
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;
        tick();ck(rsp_valid&&tx_reserved&&!tx_owned,"second command accepted");
        @(negedge clk);rst=1;tick();ck(!tx_reserved&&!rsp_valid&&!tx_owned&&!tx_begin_ready,"reset while response held");
        @(negedge clk);rst=0;req_valid=0;cpu(0,0,0,0,0,16'h21);
        $display("PASS TX reservation / exclusive byte lease / full SRAM: %0d checks",checks);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
