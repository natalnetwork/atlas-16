`timescale 1ns/1ps
// Actual composed RX/TX, one NIC SRAM, offline packet source/consumer.
module tb_ne2000_full_frontend;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;

    logic start_valid=0,byte_valid=0,byte_last=0,abort_frame=0,done_ready=0;
    logic [15:0] start_len=0;
    logic [7:0] byte_data=0;
    wire start_ready,byte_ready,done_valid;
    wire [3:0] done_result;
    wire tx_result_valid,tx_read_ready,tx_read_valid,tx_read_error;
    wire [1:0] tx_result;
    wire [15:0] tx_frame_len;
    wire [7:0] tx_read_byte;
    logic tx_result_ready=0,tx_read_req=0;
    logic [15:0] tx_read_index=0;
    wire [63:0] tx_result_ticket;
    wire tx_complete_ready,tx_complete_accepted;
    logic tx_complete_valid=0,tx_complete_ok=0;
    logic [63:0] tx_complete_ticket=0;
    atlas_ne2000_rx_frontend #(.ENABLE_TX(1)) dut(.host_admit(1'b1),.host_abort_valid(1'b0),.host_abort_ticket(64'b0),
        .host_pending(),.host_cancel(),.host_ticket(),.host_drained(),.host_abort_ready(),.host_abort_accepted(),.*);
    always #5 clk=~clk;
    integer checks=0,i,j,cycles,frames=0;
    logic [7:0] expected_ram [0:16383],payload[0:59],packet[0:67];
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
        cpu(1,0,12,16'h04,0,0);
        cpu(1,0,0,16'h61,0,0);
        cpu(1,0,1,2,0,0);cpu(1,0,2,8'h41,0,0);cpu(1,0,3,8'h54,0,0);
        cpu(1,0,4,8'h16,0,0);cpu(1,0,5,0,0,0);cpu(1,0,6,1,0,0);
        cpu(1,0,7,16'h46,0,0);cpu(1,0,0,16'h22,0,0);
    endtask
    task descriptor(input [15:0] address,count,input bit write_op);
        cpu(1,0,14,1,0,0);cpu(1,0,8,{8'b0,address[7:0]},0,0);cpu(1,0,9,{8'b0,address[15:8]},0,0);
        cpu(1,0,10,{8'b0,count[7:0]},0,0);cpu(1,0,11,{8'b0,count[15:8]},0,0);
        cpu(1,0,0,write_op?16'h12:16'h0a,0,0);
    endtask
    function automatic [7:0] pattern(input integer k);pattern=(k*73)^(k>>4)^8'hb5;endfunction

    task start_rx;
        @(negedge clk);start_valid=1;start_len=60;#1;ck(start_ready,"RX descriptor consumed");
        tick();@(negedge clk);start_valid=0;
    endtask
    task send_rx;
        for(j=0;j<60;j=j+1)begin
            byte_valid=1;byte_last=j==59;byte_data=payload[j];#1;
            ck(byte_ready,"private RX stage can accept during TX reservation");
            tick();@(negedge clk);
        end
        byte_valid=0;byte_last=0;
    endtask
    task submit_tx(input bit drain);
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;#1;
        ck(req_ready,"TXP admitted by actual guest port");tick();
        ck(rsp_valid&&!rsp_error&&!req_ready&&!tx_result_valid,"accepted TXP reserves SRAM");
        @(negedge clk);req_valid=0;
        if(drain)begin rsp_ready=1;tick();@(negedge clk);rsp_ready=0;end
    endtask
    task consume_rx(input [3:0] wanted);
        cycles=0;
        while(!done_valid)begin tick();cycles=cycles+1;if(cycles>18000)$fatal(1,"RX timeout");end
        ck(done_result==wanted,"RX outcome");@(negedge clk);done_ready=1;tick();
        @(negedge clk);done_ready=0;#1;ck(start_ready&&!done_valid,"RX result drained");
    endtask
    task wait_tx(input [63:0] ticket,input [15:0] len);
        cycles=0;
        while(!tx_result_valid)begin tick();cycles=cycles+1;if(cycles>18000)$fatal(1,"TX result timeout");end
        ck(tx_result==1&&tx_result_ticket==ticket&&tx_frame_len==len,"armed TX snapshot");
    endtask
    task check_tx(input integer len);
        for(i=0;i<len;i=i+1)begin
            @(negedge clk);tx_read_req=1;tx_read_index=i;#1;ck(tx_read_ready,"TX immutable read ready");
            tick();ck(tx_read_valid&&!tx_read_error&&tx_read_byte==pattern(i),"TX snapshot original bytes");
            @(negedge clk);tx_read_req=0;tick();ck(!tx_read_valid,"single read pulse");
        end
    endtask
    task expected_rx(input integer offset,input [7:0] nxt);
        for(j=0;j<68;j=j+1)expected_ram[offset+j]=j==1?nxt:packet[j];
    endtask
    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
    endtask
    initial begin
        $readmemh("packet.hex",packet);
        for(i=0;i<60;i=i+1)payload[i]=packet[i+4];
        tick();@(negedge clk);rst=0;
        configure(8'h40,1514);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        // Existing RX descriptor arrives before TXP; its short frame is
        // staged while the maximum length TX copy owns SRAM.
        start_rx();submit_tx(1);send_rx();
        consume_rx(7);expected_rx(16'h0600,8'h47);
        wait_tx(1,1514);check_tx(1514);
        // A held TX result does not pin SRAM or prevent actual ingress.
        start_rx();send_rx();consume_rx(7);expected_rx(16'h0700,8'h48);
        ck(tx_result_valid&&tx_result_ticket==1,"RX while TX snapshot held");
        cpu(0,0,7,0,0,1);cpu(0,0,12,0,0,1);ck(irq,"PRX IRQ");
        // Rewrite TX source after the copy and verify immutable bytes.
        descriptor(16'h4000,16'd1514,1);
        for(i=0;i<757;i=i+1)begin
            cpu(1,1,16,16'h5aa5,0,0);expected_ram[2*i]=8'ha5;expected_ram[2*i+1]=8'h5a;
        end
        check_tx(1514);
        @(negedge clk);tx_complete_valid=1;tx_complete_ok=1;tx_complete_ticket=1;#1;
        ck(tx_complete_ready&&tx_complete_accepted&&!tx_result_valid,"matching TX completion");
        tick();@(negedge clk);tx_complete_valid=0;
        cpu(0,0,4,0,0,1);cpu(0,0,7,0,0,16'h43);cpu(1,0,7,1,0,0);ck(irq,"PTX still pending");
        cpu(1,0,7,2,0,0);ck(!irq,"independent W1C");verify_ram();
        cpu(1,0,0,16'h62,0,0);cpu(0,0,7,0,0,16'h48);cpu(1,0,0,16'h22,0,0);
        // RX arriving after TXP reservation is rejected, not written.
        submit_tx(1);start_rx();consume_rx(9);wait_tx(2,1514);
        cpu(1,0,0,16'h21,0,0);ck(!tx_result_valid&&!tx_result_ticket,"STOP revokes held TX");
        cpu(1,0,0,16'h22,0,0);
        // Held guest command response deliberately stalls the reserved
        // TX lease; RX claim expires without publishing a receive error.
        start_rx();submit_tx(0);send_rx();
        consume_rx(5);ck(cycles>=8192&&cycles<=8200,"bounded claim timeout at configured budget");ck(rsp_valid&&!rsp_error&&!req_ready&&!tx_result_valid,"claim timeout does not strand TX reservation");
        @(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        wait_tx(3,1514);cpu(0,0,12,0,0,1);cpu(0,0,7,0,0,16'h40);
        // Completion waits while the actual RX writer owns SRAM.
        start_rx();send_rx();
        cycles=0;
        while(!dut.frame_owned)begin tick();cycles=cycles+1;if(cycles>20)$fatal(1,"RX claim");end
        @(negedge clk);tx_complete_valid=1;tx_complete_ok=0;tx_complete_ticket=3;
        cycles=0;
        while(!tx_complete_ready)begin
            ck(!tx_complete_accepted&&tx_result_valid&&tx_result_ticket==3,"RX lease blocks TX status only");
            tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"completion starvation");
        end
        #1;ck(tx_complete_accepted&&!tx_result_valid,"completion releases snapshot on accepted edge");
        tick();@(negedge clk);tx_complete_valid=0;
        consume_rx(7);expected_rx(16'h0800,8'h49);
        cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,16'h49);
        cpu(1,0,7,8,0,0); // PRX remains
        cpu(0,0,7,0,0,16'h41);
        verify_ram();
        // Shared reset midcopy with staged RX cancels both transactions;
        // the SRAM is retained and guest-visible status resets.
        start_rx();submit_tx(1);send_rx();rst=1;tick();@(negedge clk);rst=0;#1;
        ck(start_ready&&!done_valid&&!tx_result_valid&&!tx_read_valid&&!irq,"coordinated reset");
        cpu(0,0,7,0,0,16'h80);configure(8'h40,60);
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        start_rx();send_rx();
        // Writer moves from staged result to CLAIM on the next edge.
        // On the following edge the real CPU TXP request wins the
        // simultaneous RX lease request, without losing the staged RX.
        tick();ck(dut.frame_begin_valid&&dut.frame_begin_ready,"RX claim is offered");
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;#1;
        ck(req_ready&&dut.frame_begin_valid&&!dut.frame_begin_ready,"CPU wins same-edge RX claim");
        tick();ck(rsp_valid&&!rsp_error&&!dut.frame_owned,"TX reservation won");
        @(negedge clk);req_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        consume_rx(7);wait_tx(1,60);
        expected_rx(16'h0600,8'h47);
        for(i=0;i<60;i=i+1)begin
            @(negedge clk);tx_read_req=1;tx_read_index=i;#1;ck(tx_read_ready,"restart snapshot read");
            tick();ck(tx_read_valid&&!tx_read_error&&tx_read_byte==expected_ram[i],"retained SRAM copied after reset");
            @(negedge clk);tx_read_req=0;tick();
        end
        verify_ram();
        $display("PASS combined actual RX/TX contention %0d checks",checks);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
