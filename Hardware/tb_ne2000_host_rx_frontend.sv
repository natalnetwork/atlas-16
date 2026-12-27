`timescale 1ns/1ps
// Real host session, RX fence, packet writer, guest registers and SRAM.
module tb_ne2000_host_rx_frontend;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    logic quiesce=0,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0,msg_session=0,msg_sequence=0;
    wire open_ready,open_accepted,open_rejected,active,drained;
    wire [63:0] active_session;
    logic msg_valid=0,msg_last=0;
    logic [2:0] msg_op=0;
    logic [15:0] msg_length=60,msg_index=0;
    logic [7:0] msg_data=0;
    wire msg_ready,msg_accepted,msg_rejected,result_valid;
    wire [63:0] result_session,result_sequence;
    wire [3:0] result_code;
    wire [1:0] result_transport;
    atlas_ne2000_host_rx_frontend #(.SOURCE_IDLE_CYCLES(128),.CLAIM_WAIT_CYCLES(32)) dut(.*);
    always #5 clk=~clk;
    integer checks=0,i,j,cycles,frames=0,ram_scans=0;
    logic [7:0] expected_ram [0:16383],payload[0:59],packet[0:67],maximum[0:1521];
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

    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
        ram_scans=ram_scans+1;
    endtask

    task open_link(input [63:0] key);
        @(negedge clk);open_valid=0;tick();
        @(negedge clk);open_session=key;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh session accepted");
        tick();ck(active&&active_session==key,"actual session active");
        @(negedge clk);open_valid=0;msg_session=key;
    endtask
    task offer(input [2:0] op,input [63:0] seq,input [15:0] idx,input [7:0] data,input bit last,input bit accepted);
        @(negedge clk);msg_valid=1;msg_op=op;msg_sequence=seq;msg_index=idx;msg_data=data;msg_last=last;
        #1;ck(msg_ready&&msg_accepted==accepted&&msg_rejected!=accepted,$sformatf("envelope op=%d sequence=%d idx=%d",op,seq,idx));
        tick();@(negedge clk);msg_valid=0;
    endtask
    task begin_frame(input [63:0] seq);
        offer(0,seq,0,0,0,1);
    endtask
    task bytes_frame(input [63:0] seq,input integer count);
        for(j=0;j<count;j=j+1)offer(1,seq,j,payload[j],j==59,1);
    endtask
    task result(input [63:0] seq,input [3:0] code,input [1:0] reason);
        cycles=0;
        while(!result_valid)begin tick();cycles=cycles+1;if(cycles>9000)$fatal(1,"host result timeout");end
        ck(result_session==msg_session&&result_sequence==seq&&result_code==code&&result_transport==reason,
            $sformatf("actual terminal code=%d reason=%d expected=%d/%d",result_code,result_transport,code,reason));
        repeat(3)begin tick();ck(result_valid&&result_sequence==seq&&result_code==code,"result held");end
        offer(4,seq+100,0,0,0,0);ck(result_valid,"wrong ACK cannot release");
        offer(4,seq,0,0,0,1);ck(!result_valid&&drained,"correct ACK drains");
    endtask
    task clean_status(input [7:0] expected_curr,input [7:0] rsr,input [7:0] isr);
        cpu(0,0,12,0,0,rsr);cpu(0,0,7,0,0,isr);
        cpu(1,0,0,16'h62,0,0);cpu(0,0,7,0,0,expected_curr);cpu(1,0,0,16'h22,0,0);
    endtask
    task revoke;
        @(negedge clk);quiesce=1;#1;ck(!active&&!result_valid&&!msg_ready,"same-edge revoke masks host");
        tick();@(negedge clk);quiesce=0;open_valid=0;
    endtask
    task wait_drain;
        cycles=0;while(!drained)begin tick();ck(!result_valid,"revoked terminal hidden");cycles=cycles+1;if(cycles>9000)$fatal(1,"drain timeout");end
    endtask
    initial begin
        $readmemh("packet.hex",packet);$readmemh("maximum.hex",maximum);
        for(i=0;i<60;i=i+1)payload[i]=packet[i+4];
        tick();@(negedge clk);rst=0;
        open_link(64'h100000001);
        begin_frame(1); result(1,8,0); // stopped
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        descriptor(16'h4000,2,0);begin_frame(2);result(2,9,0);
        cpu(0,1,16,0,0,{expected_ram[1],expected_ram[0]});cpu(1,0,7,16'h7f,0,0);
        // Malformed matching index aborts source, no NIC RXE/PRX.
        begin_frame(3);bytes_frame(3,6);offer(1,3,7,8'hff,0,0);result(3,0,2);
        begin_frame(4);bytes_frame(4,6);offer(3,4,0,0,0,1);result(4,0,1);
        begin_frame(5);bytes_frame(5,60);result(5,10,0); // final held, source expires
        clean_status(8'h46,0,0);ck(!irq,"no false receive IRQ");verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Replay and wrong session cannot mutate an admitted packet.
        offer(0,5,0,0,0,0);
        begin_frame(6);bytes_frame(6,60);
        msg_session=1;offer(2,6,0,0,0,0);msg_session=64'h100000001;
        ck(!result_valid,"final byte still private");
        offer(2,6,0,0,0,1);result(6,7,0);
        for(j=0;j<68;j=j+1)expected_ram[16'h0600+j]=packet[j];
        clean_status(8'h47,1,1);ck(irq,"actual PRX");verify_ram();cpu(1,0,7,16'h7f,0,0);
        // A genuine NIC terminal wins over a simultaneous host COMMIT,
        // even though the envelope key is still live.
        begin_frame(7);bytes_frame(7,60);
        cycles=0;while(!dut.done_valid)begin tick();cycles=cycles+1;if(cycles>9000)$fatal(1,"real timeout");end
        @(negedge clk);msg_valid=1;msg_op=2;msg_sequence=7;#1;
        ck(!msg_ready&&!msg_accepted&&!msg_rejected,"real terminal wins concurrent COMMIT");
        tick();@(negedge clk);msg_valid=0;result(7,10,0);
        // Actual remote DMA may start after ingress begins; it blocks
        // the SRAM writer claim, not the private source stage.
        begin_frame(8);bytes_frame(8,6);descriptor(16'h4000,2,0);
        for(j=6;j<60;j=j+1)offer(1,8,j,payload[j],j==59,1);
        offer(2,8,0,0,0,1);result(8,5,0);
        cpu(0,1,16,0,0,{expected_ram[1],expected_ram[0]});cpu(1,0,7,16'h7f,0,0);
        // Actual filtering returns no packet publication or RX interrupt.
        payload[5]=2;
        begin_frame(9);bytes_frame(9,60);offer(2,9,0,0,0,1);result(9,1,0);
        payload[5]=1;clean_status(8'h47,1,0);ck(!irq,"filtered frame not published");
        // Current boundary leaves no usable ring pages. Actual overflow,
        // not host acceptance, publishes OVW while CURR/SRAM stay intact.
        cpu(1,0,3,16'h47,0,0);
        begin_frame(10);bytes_frame(10,60);offer(2,10,0,0,0,1);result(10,3,0);
        clean_status(8'h47,1,16'h10);ck(irq,"actual overflow IRQ");
        verify_ram();cpu(1,0,7,16'h7f,0,0);cpu(1,0,3,16'h4e,0,0);
        // Revocation before final commit must discard private bytes and drain.
        begin_frame(11);bytes_frame(11,60);revoke();
        @(negedge clk);open_valid=1;open_session=64'h200000001;#1;ck(!open_ready,"no reopen while draining");
        wait_drain();@(negedge clk);open_valid=0;open_link(64'h200000001);
        clean_status(8'h47,1,0);ck(!irq,"precommit revoke no IRQ");verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Already accepted commit belongs to the actual writer; revoke
        // does not retract SRAM writes or guest PRX, only host result.
        begin_frame(1);bytes_frame(1,60);offer(2,1,0,0,0,1);
        cycles=0;while(!dut.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>32)$fatal(1,"lease timeout");end
        revoke();tick(); // arm next administrative offer while writer owns RAM
        @(negedge clk);open_valid=1;open_session=64'h300000001;#1;
        ck(!drained&&!open_ready&&!active,"armed new session must await actual writer drain");
        // Even after the local writer drains, peer reset proof is required.
        peer_reset_confirmed=0;wait_drain();#1;
        ck(!open_ready&&!active,"peer evidence still missing");
        @(negedge clk);peer_reset_confirmed=1;#1;
        ck(open_ready&&open_accepted,"held fresh offer opens only after both proofs");
        tick();ck(active&&active_session==64'h300000001,"reopened after drain");
        @(negedge clk);open_valid=0;msg_session=64'h300000001;
        for(j=0;j<68;j=j+1)expected_ram[16'h0700+j]=j==1?8'h48:packet[j];
        clean_status(8'h48,1,1);ck(irq,"revoked host cannot roll back PRX");verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Revoke a held host result (no ACK) and prove stale ACK/new
        // same-sequence traffic cannot cross the new live session.
        begin_frame(1);bytes_frame(1,6);offer(3,1,0,0,0,1);
        cycles=0;while(!result_valid)begin tick();cycles=cycles+1;if(cycles>9000)$fatal(1,"abort result");end
        revoke();wait_drain();open_link(64'h400000001);
        msg_session=64'h300000001;offer(4,1,0,0,0,0);offer(0,2,0,0,0,0);msg_session=64'h400000001;
        // Shared reset mid-stage leaves packet SRAM intact, clears registers.
        begin_frame(1);bytes_frame(1,60);@(negedge clk);rst=1;tick();
        @(negedge clk);rst=0;#1;ck(drained&&!active&&!result_valid&&!irq,"coordinated reset");
        configure(8'h40,60);verify_ram();
        // Maximum-size broadcast, crossing the actual ring end and
        // returning to PSTART. Reset left SRAM retained; reprogram the
        // guest ring via ports before starting the new session.
        cpu(1,0,0,16'h21,0,0);cpu(1,0,1,16'h78,0,0);
        cpu(1,0,2,16'h80,0,0);cpu(1,0,3,16'h7e,0,0);
        cpu(1,0,0,16'h61,0,0);cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h22,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,15,16'h1f,0,0);
        open_link(64'h500000001);msg_length=1514;begin_frame(1);
        for(j=0;j<1514;j=j+1)begin
            if(j%17==0)repeat(5)tick();
            offer(1,1,j,maximum[j+4],j==1513,1);
        end
        offer(2,1,0,0,0,1);result(1,7,0);
        for(j=0;j<1522;j=j+1)expected_ram[j<256?16'h3f00+j:16'h3800+j-256]=maximum[j];
        clean_status(8'h7d,8'h21,1);ck(irq,"maximum broadcast IRQ");verify_ram();
        $display("PASS actual host RX frontend: %0d checks, %0d complete SRAM scans",checks,ram_scans);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
