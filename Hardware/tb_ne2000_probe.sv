`timescale 1ns/1ps
module tb_ne2000_probe;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    atlas_ne2000_probe #(.MAC(48'h024154160001)) dut(
        .tx_ticket(),.tx_armed(),.tx_snapshot_valid(1'b1),.tx_snapshot_ok(1'b1),
        .tx_snapshot_ticket(64'b0),.tx_snapshot_ready(),.tx_snapshot_accepted(),
        .tx_complete_valid(1'b1),.tx_complete_ok(1'b1),.tx_complete_ticket(64'b0),
        .tx_complete_ready(),.tx_complete_accepted(),
        .tx_admit_ready(1'b0),.tx_pending(),.tx_cancel_now(),.tx_reserved(),.tx_tpsr(),.tx_tbcr(),.tx_begin_valid(1'b1),.tx_end_valid(1'b1),
        .tx_begin_ready(),.tx_end_ready(),.tx_owned(),.tx_req_valid(1'b1),
        .tx_addr(16'h4000),.tx_req_ready(),.tx_rsp_valid(),.tx_rsp_error(),.tx_rdata(),.tx_rsp_ready(1'b1),
        .frame_begin_valid(1'b1),.frame_end_valid(1'b0),
        .frame_req_valid(1'b1),.frame_req_write(1'b1),.frame_addr(16'h4000),
        .frame_wdata(8'hff),.frame_rsp_ready(1'b1),
        .frame_begin_ready(),.frame_end_ready(),.frame_owned(),
        .frame_req_ready(),.frame_rsp_valid(),.frame_rsp_error(),.frame_rdata(), .frame_fault_valid(1'b1),.frame_fault_kind(2'd1),.frame_fault_ready(),.frame_commit_valid(1'b1),.frame_commit_ready(),.frame_commit_next_page(8'h47),
        .frame_commit_status(8'h01),.frame_commit_count(16'd64),
        .rx_pstart(),.rx_pstop(),.rx_bnry(),.rx_curr(),.rx_station_mac(),
        .rx_allow_broadcast(),.rx_monitor(),.rx_started(),.tx_local_abort_valid(1'b0),.tx_local_abort_ticket(64'b0),.tx_local_abort_ready(),.tx_local_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0,transactions=0,cycles,stall,i,f,n,total;
    integer wr,word_mode,port,wdata,error_expected,rdata_expected,irq_expected;
    string vectors;
    task check(input logic condition);
        begin
            checks=checks+1;
            if(condition !== 1'b1)
                $fatal(1,"check %0d txn %0d port=%h wr=%d word=%d wdata=%h error=%d data=%h irq=%d expected err=%d data=%h irq=%d",
                    checks,transactions,req_port,req_write,req_word,req_wdata,
                    rsp_error,rsp_rdata,irq,error_expected,rdata_expected,irq_expected);
        end
    endtask
    task txn(input bit wr,input bit word_mode,input logic [4:0] port,
             input logic [15:0] data,input bit error_want,input logic [15:0] result,
             input bit irq_want);
        begin
            @(negedge clk);
            req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;
            rsp_ready=0;
            cycles=0;
            while(!req_ready)begin @(negedge clk);cycles=cycles+1;if(cycles>10)$fatal(1,"request timeout");end
            @(posedge clk);#1;
            cycles=0;
            while(!rsp_valid)begin
                check(!req_ready);
                @(posedge clk);#1;cycles=cycles+1;if(cycles>10)$fatal(1,"response timeout");
            end
            check(!req_ready&&rsp_error==error_want&&rsp_rdata==result&&irq==irq_want);
            stall=transactions%3;
            // Keep the accepted request presented during response
            // backpressure. No further acceptance or duplicate effect.
            repeat(stall)begin
                @(posedge clk);#1;
                check(!req_ready&&rsp_valid&&rsp_error==error_want&&rsp_rdata==result&&irq==irq_want);
            end
            @(negedge clk);req_valid=0;rsp_ready=1;
            @(posedge clk);#1;check(!rsp_valid&&req_ready);
            transactions=transactions+1;
        end
    endtask
    initial begin
        repeat(2)@(posedge clk);
        @(negedge clk);rst=0;
        if(!$value$plusargs("vectors=%s",vectors)||!$value$plusargs("count=%d",total))
            $fatal(1,"vector and count plusargs required");
        f=$fopen(vectors,"r");if(!f)$fatal(1,"open vectors");
        for(i=0;i<total;i=i+1)begin
            n=$fscanf(f,"%h %h %h %h %h %h %h\n",wr,word_mode,port,wdata,error_expected,rdata_expected,irq_expected);
            if(n!=7)$fatal(1,"truncated vector %d",i);
            txn(wr[0],word_mode[0],port[4:0],wdata[15:0],error_expected[0],rdata_expected[15:0],irq_expected[0]);
        end
        $fclose(f);
        // Known RAM word, then a pending read canceled by synchronous reset.
        txn(1,0,0,16'h22,0,0,0);txn(1,0,15,0,0,0,0);txn(1,0,7,16'h7f,0,0,0);
        txn(1,0,8,0,0,0,0);txn(1,0,9,16'h40,0,0,0);
        txn(1,0,10,2,0,0,0);txn(1,0,11,0,0,0,0);txn(1,0,14,1,0,0,0);
        txn(1,0,0,16'h12,0,0,0);txn(1,1,16,16'hcafe,0,0,0);
        txn(1,0,7,16'h7f,0,0,0);txn(1,0,8,0,0,0,0);
        txn(1,0,10,2,0,0,0);txn(1,0,0,16'h0a,0,0,0);
        @(negedge clk);req_valid=1;req_write=0;req_word=1;req_port=16;rsp_ready=0;
        check(req_ready);
        @(posedge clk);#1;check(!req_ready&&!rsp_valid); // synchronous path
        @(negedge clk);rst=1;req_valid=0;
        @(posedge clk);#1;check(!rsp_valid&&!irq);
        @(negedge clk);rst=0;
        txn(0,0,0,0,0,16'h21,0);txn(0,0,7,0,0,16'h80,0);
        txn(1,0,0,16'h22,0,0,0);txn(1,0,8,0,0,0,0);
        txn(1,0,9,16'h40,0,0,0);txn(1,0,10,2,0,0,0);
        txn(1,0,14,1,0,0,0);txn(1,0,0,16'h0a,0,0,0);
        txn(0,1,16,0,0,16'hcafe,0);
        // Present a write on the data port while reset is high. Reset
        // aborts the armed descriptor before the edge; no SRAM mutation.
        txn(1,0,8,0,0,0,0);txn(1,0,10,2,0,0,0);txn(1,0,0,16'h12,0,0,0);
        @(negedge clk);rst=1;req_valid=1;req_write=1;req_word=1;req_port=16;req_wdata=16'hdead;
        #1;check(!req_ready);
        @(posedge clk);#1;check(!rsp_valid);
        @(negedge clk);rst=0;req_valid=0;
        txn(1,0,0,16'h22,0,0,0);txn(1,0,8,0,0,0,0);
        txn(1,0,9,16'h40,0,0,0);txn(1,0,10,2,0,0,0);
        txn(1,0,14,1,0,0,0);txn(1,0,0,16'h0a,0,0,0);
        txn(0,1,16,0,0,16'hcafe,0);
        $display("PASS NE2000 probe RTL %0d transactions %0d checks (read canceled by reset, RAM retained)",transactions,checks);
        $finish;
    end
endmodule
