`timescale 1ns/1ps
// Actual guest TXP -> dedicated NIC lease -> immutable snapshot. Offline.
module tb_ne2000_tx_lifecycle;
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
    wire result_valid,read_ready,read_valid,read_error;
    wire [1:0] result;
    wire [15:0] frame_len;
    wire [7:0] read_byte;
    logic result_ready=0,read_req=0;
    logic [15:0] read_index=0;
    wire [63:0] result_ticket;
    wire complete_ready,complete_accepted;
    logic complete_valid=0,complete_ok=0;
    logic [63:0] complete_ticket=0;
    logic [63:0] expected_ticket=0,saved_ticket=0;
    logic host_admit=0,host_abort_valid=0;
    logic [63:0] host_abort_ticket=0;
    wire host_pending,host_cancel,host_drained,host_abort_ready,host_abort_accepted;
    wire [63:0] host_ticket;
    atlas_ne2000_tx_frontend #(.ENABLE_HOST_CONTROL(1)) dut(.*);
    always #5 clk=~clk;
    integer checks=0,i,j,n,frames=0,cycles,seen_reads;
    logic [7:0] expected_ram [0:16383],expected_frame[0:1513];
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
        checks=checks+1;
    endtask
    task tick; @(posedge clk);#1;endtask
    task cpu(input bit wr,input bit word_mode,input [4:0] port,input [15:0] data,input bit err,input [15:0] want_data);
        @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
        #1;ck(req_ready,"CPU port readiness");tick();
        while(!rsp_valid)tick();
        ck(rsp_error==err&&rsp_rdata===want_data,$sformatf("CPU response frame=%0d port=%0d wr=%b data=%h err=%b expected=%h err=%b actual=%h",frames,port,wr,data,rsp_error,want_data,err,rsp_rdata));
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
    task read_snapshot(input [15:0] idx,input bit err,input [7:0] val);
        @(negedge clk);read_req=1;read_index=idx;#1;ck(read_ready,"snapshot ready");
        tick();ck(read_valid&&read_error==err&&read_byte===val,"snapshot byte");
        @(negedge clk);read_req=0;tick();ck(!read_valid,"single read pulse");
    endtask
    task complete(input [63:0] ticket,input bit ok,input bit accepted);
        @(negedge clk);complete_valid=1;complete_ok=ok;complete_ticket=ticket;#1;
        ck(complete_ready&&complete_accepted==accepted,"completion decision");tick();
        @(negedge clk);complete_valid=0;
    endtask
    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
    endtask

    task wait_snapshot(input [63:0] want,input integer len);
        cycles=0;
        while(!result_valid)begin tick();ck(host_pending&&host_ticket==want&&!host_drained,"pending across copy");cycles=cycles+1;if(cycles>3*len+20)$fatal(1,"snapshot timeout");end
        ck(result==1&&result_ticket==want&&frame_len==len,"exact actual snapshot");
    endtask
    task wait_drained;
        cycles=0;
        while(!host_drained)begin tick();cycles=cycles+1;if(cycles>8)$fatal(1,"drain timeout");end
        ck(!host_pending&&!host_ticket&&!result_valid&&!read_valid&&!read_ready,"true drained certificate");
    endtask
    task abort_status;
        cpu(0,0,0,0,0,16'h22);cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,8);ck(irq,"local ABT/TXE, not PTX");
        cpu(1,0,7,8,0,0);ck(!irq,"W1C local abort");
    endtask
    initial begin
        tick();@(negedge clk);rst=0;#1;ck(host_drained,"initial TX idle");
        configure(8'h40,60);cpu(1,0,15,16'h0a,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[i*2+1],expected_ram[i*2]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h26,1,0);ck(host_drained&&!irq,"closed session rejects TXP without side effect");
        // Close exactly after accepted TXP while guest response is held.
        @(negedge clk);host_admit=1;req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;#1;
        ck(req_ready,"TXP admitted when enabled");tick();ck(host_pending&&host_ticket==1&&!host_drained&&rsp_valid&&!rsp_error,"pending before copy");
        @(negedge clk);req_valid=0;host_admit=0;host_abort_valid=1;host_abort_ticket=1;
        complete_valid=1;complete_ok=1;complete_ticket=1;
        repeat(15)begin #1;ck(!host_abort_ready&&!host_abort_accepted&&!complete_ready&&!host_drained&&!result_valid&&rsp_valid,"cannot cancel reservation or discard held guest response");tick();end
        @(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        cycles=0;
        while(!host_abort_accepted)begin
            #1;ck(!host_drained&&!complete_accepted,"old pending while actual copy drains");tick();cycles=cycles+1;if(cycles>210)$fatal(1,"local abort timeout");
        end
        ck(host_cancel&&!complete_ready&&!result_valid&&!read_ready&&!dut.tx_armed&&dut.stage_result_valid,"admin abort wins unarmed report");
        tick();@(negedge clk);host_abort_valid=0;complete_valid=0;wait_drained();abort_status();
        cpu(1,0,0,16'h26,1,0);ck(host_drained,"closed after drain");
        // Next actual ticket is 2. Invalid abort while session open
        // or with high-bit alias may not affect it.
        host_admit=1;cpu(1,0,0,16'h26,0,0);wait_snapshot(2,60);
        @(negedge clk);host_abort_valid=1;host_abort_ticket=2;#1;
        ck(!host_abort_ready&&!host_abort_accepted&&result_valid,"abort requires admission closed");tick();
        @(negedge clk);host_admit=0;host_abort_ticket=64'h100000002;#1;
        ck(host_abort_ready&&!host_abort_accepted&&result_valid,"full ticket alias rejected");tick();
        @(negedge clk);host_abort_valid=0;
        read_snapshot(0,0,expected_ram[0]);
        // Snapshot release is not guest TX completion/drain.
        @(negedge clk);result_ready=1;tick();@(negedge clk);result_ready=0;#1;
        ck(host_pending&&host_ticket==2&&!host_drained&&!result_valid,"released snapshot leaves pending ticket");
        @(negedge clk);complete_valid=1;complete_ok=1;complete_ticket=2;#1;
        ck(!complete_ready&&!complete_accepted,"closed session blocks normal completion even without abort");
        tick();@(negedge clk);complete_valid=0;ck(host_pending&&host_ticket==2,"no fabricated success while closed");
        cpu(0,0,0,0,0,16'h26);
        cpu(1,0,0,16'h26,1,0);
        // Existing RX lease blocks admin status. It is not revoked.
        @(negedge clk);frame_begin_valid=1;#1;ck(frame_begin_ready,"RX lease");tick();
        @(negedge clk);frame_begin_valid=0;host_abort_valid=1;host_abort_ticket=2;#1;
        ck(frame_owned&&!host_abort_ready&&!host_abort_accepted&&!host_drained,"RX ownership excludes abort");
        repeat(5)tick();@(negedge clk);frame_end_valid=1;tick();
        @(negedge clk);frame_end_valid=0;#1;ck(host_abort_accepted&&host_cancel,"abort after RX release");tick();
        @(negedge clk);host_abort_valid=0;wait_drained();abort_status();
        // Held snapshot and read response, accepted exact abort masks
        // stale output on its own edge and wins competing completion.
        host_admit=1;cpu(1,0,0,16'h26,0,0);wait_snapshot(3,60);
        @(negedge clk);read_req=1;read_index=0;tick();ck(read_valid&&read_byte==expected_ram[0],"last byte before abort");
        @(negedge clk);read_req=0;host_admit=0;host_abort_valid=1;host_abort_ticket=3;
        complete_valid=1;complete_ok=1;complete_ticket=3;#1;
        ck(host_abort_accepted&&host_cancel&&!read_valid&&!result_valid&&!complete_ready&&!complete_accepted,"exact abort masks result and competing terminal");
        tick();@(negedge clk);host_abort_valid=0;complete_valid=0;wait_drained();abort_status();
        // Guest STOP wins accepted-edge status arbitration.
        host_admit=1;cpu(1,0,0,16'h26,0,0);wait_snapshot(4,60);
        @(negedge clk);host_admit=0;host_abort_valid=1;host_abort_ticket=4;
        req_valid=1;req_write=1;req_port=0;req_wdata=16'h21;#1;
        ck(req_ready&&host_cancel&&!host_abort_ready&&!result_valid,"legal STOP wins");
        tick();@(negedge clk);req_valid=0;rsp_ready=1;host_abort_valid=0;tick();@(negedge clk);rsp_ready=0;
        wait_drained();cpu(0,0,7,0,0,16'h80);cpu(0,0,4,0,0,0);
        cpu(1,0,0,16'h22,0,0);
        // An unrelated guest register response may remain held while a
        // real status-slot abort occurs, without modifying frozen data.
        host_admit=1;cpu(1,0,0,16'h26,0,0);wait_snapshot(5,60);
        @(negedge clk);req_valid=1;req_write=0;req_port=0;req_wdata=0;#1;ck(req_ready,"CPU takes read");
        tick();ck(rsp_valid&&rsp_rdata==16'h26&&!rsp_error,"pending response frozen");
        @(negedge clk);req_valid=0;host_admit=0;host_abort_valid=1;host_abort_ticket=5;#1;
        ck(host_abort_accepted&&host_cancel,"abort independent of unrelated held response");tick();
        ck(rsp_valid&&rsp_rdata==16'h26&&!rsp_error,"frozen CPU response unchanged");
        @(negedge clk);host_abort_valid=0;wait_drained();
        ck(rsp_valid&&rsp_rdata==16'h26,"TX drain does not discard unrelated guest response");
        @(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;abort_status();
        // Old ticket cannot be accepted after reset/stop; fresh ticket
        // can still complete normally via the trusted terminal path.
        host_admit=1;cpu(1,0,0,16'h26,0,0);wait_snapshot(6,60);
        complete(5,1,0);complete(6,1,1);wait_drained();
        cpu(0,0,4,0,0,1);cpu(0,0,7,0,0,2);
        cpu(1,0,7,2,0,0);
        verify_ram();
        host_admit=0;cpu(1,0,0,16'h26,1,0);ck(host_drained,"final closed");
        $display("PASS actual optional TX lifecycle %0d checks, full SRAM retained",checks);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
