`timescale 1ns/1ps
// Shared real NIC: one session, RX and TX envelope fences, one packet SRAM.
module tb_ne2000_host_full_frontend;
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;
    logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;
    wire [15:0] rsp_rdata;
    logic quiesce=0,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0,msg_session=0,msg_ticket=0;
    wire active,open_ready,open_accepted,open_rejected,drained;
    wire [63:0] active_session;
    logic msg_valid=0,msg_ok=0,byte_ready=0;
    logic [1:0] msg_op=0;
    logic [15:0] msg_index=0;
    wire msg_ready,msg_accepted,msg_rejected,descriptor_valid,byte_valid,fault;
    wire [63:0] descriptor_session,descriptor_ticket,byte_session,byte_ticket;
    wire [15:0] descriptor_length,byte_index;
    wire [7:0] byte_data;
    logic host_abort_valid=0;
    logic [63:0] host_abort_ticket=0;
    wire host_pending,host_abort_ready,host_abort_accepted;
    wire [63:0] host_ticket;
    logic [63:0] rx_msg_session=0,rx_msg_sequence=0;
    logic rx_msg_valid=0,rx_msg_last=0;
    logic [2:0] rx_msg_op=0;
    logic [15:0] rx_msg_length=60,rx_msg_index=0;
    logic [7:0] rx_msg_data=0;
    wire rx_msg_ready,rx_msg_accepted,rx_msg_rejected,rx_result_valid;
    wire [63:0] rx_result_session,rx_result_sequence;
    wire [3:0] rx_result_code;
    wire [1:0] rx_result_transport;
    atlas_ne2000_host_full_frontend #(.SOURCE_IDLE_CYCLES(128)) dut(.transport_drained(1'b1),.*);
    always #5 clk=~clk;
    integer checks=0,i,j,cycles,frames=0;
    logic [7:0] expected_ram [0:16383],payload[0:59],packet[0:67],expected_frame[0:1513];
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

    task expected_rx(input integer offset,input [7:0] nxt);
        for(j=0;j<68;j=j+1)expected_ram[offset+j]=j==1?nxt:packet[j];
    endtask
    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
    endtask
    task open_link(input [63:0] key);
        @(negedge clk);open_valid=0;tick();@(negedge clk);open_valid=1;open_session=key;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh session accepted only after drain");
        tick();ck(active&&active_session==key,"actual session active");
        @(negedge clk);open_valid=0;msg_session=key;rx_msg_session=key;
    endtask
    task offer(input [1:0] op,input [15:0] idx,input bit ok,input integer verdict);
        @(negedge clk);msg_valid=1;msg_op=op;msg_index=idx;msg_ok=ok;#1;
        ck(msg_ready==(verdict!=0)&&msg_accepted==(verdict==1)&&msg_rejected==(verdict==2),
           $sformatf("host offer op=%d idx=%d verdict=%d",op,idx,verdict));
        tick();@(negedge clk);msg_valid=0;
    endtask
    task wait_frame(input [63:0] ticket,input integer length);
        cycles=0;
        while(!descriptor_valid)begin tick();ck(host_pending&&host_ticket==ticket&&!drained,"actual pending copy");cycles=cycles+1;if(cycles>3*length+32)$fatal(1,"descriptor timeout");end
        ck(descriptor_session==msg_session&&descriptor_ticket==ticket&&descriptor_length==length&&!fault,"actual keyed descriptor");
        msg_ticket=ticket;
    endtask
    task capture(input integer length);
        for(j=0;j<length;j=j+1)begin
            offer(0,j,0,1);cycles=0;
            while(!byte_valid)begin tick();cycles=cycles+1;if(cycles>5)$fatal(1,"byte timeout");end
            ck(byte_session==msg_session&&byte_ticket==msg_ticket&&byte_index==j&&byte_data==expected_frame[j],"actual immutable payload");
            if(j%17==0)repeat(3)begin tick();ck(byte_valid&&byte_index==j&&byte_data==expected_frame[j],"held byte stable");end
            @(negedge clk);byte_ready=1;tick();ck(!byte_valid,"one byte consumed");
            @(negedge clk);byte_ready=0;
        end
    endtask
    task receive_offer(input [2:0] op,input [63:0] seq,input [15:0] idx,input [7:0] data,input bit last,input bit accepted);
        @(negedge clk);rx_msg_valid=1;rx_msg_op=op;rx_msg_sequence=seq;rx_msg_index=idx;rx_msg_data=data;rx_msg_last=last;
        #1;ck(rx_msg_ready&&rx_msg_accepted==accepted&&rx_msg_rejected!=accepted,$sformatf("envelope op=%d sequence=%d idx=%d",op,seq,idx));
        tick();@(negedge clk);rx_msg_valid=0;
    endtask
    task begin_frame(input [63:0] seq);
        receive_offer(0,seq,0,0,0,1);
    endtask
    task bytes_frame(input [63:0] seq,input integer count);
        for(j=0;j<count;j=j+1)receive_offer(1,seq,j,payload[j],j==59,1);
    endtask
    task receive_result(input [63:0] seq,input [3:0] code,input [1:0] reason);
        cycles=0;
        while(!rx_result_valid)begin tick();cycles=cycles+1;if(cycles>9000)$fatal(1,"host result timeout");end
        ck(rx_result_session==rx_msg_session&&rx_result_sequence==seq&&rx_result_code==code&&rx_result_transport==reason,
            $sformatf("actual terminal code=%d reason=%d expected=%d/%d",rx_result_code,rx_result_transport,code,reason));
        repeat(3)begin tick();ck(rx_result_valid&&rx_result_sequence==seq&&rx_result_code==code,"result held");end
        receive_offer(4,seq+100,0,0,0,0);ck(rx_result_valid,"wrong ACK cannot release");
        receive_offer(4,seq,0,0,0,1);ck(!rx_result_valid,"correct ACK drains");
    endtask

    task submit_tx(input bit drain_response);
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;#1;
        ck(req_ready,"TXP admitted by actual guest port");tick();
        ck(rsp_valid&&!rsp_error&&!req_ready&&!descriptor_valid,"accepted TXP reserves SRAM");
        @(negedge clk);req_valid=0;
        if(drain_response)begin rsp_ready=1;tick();@(negedge clk);rsp_ready=0;end
    endtask
    task revoke;
        @(negedge clk);quiesce=1;#1;
        ck(!active&&!msg_ready&&!descriptor_valid&&!byte_valid&&!rx_msg_ready&&!rx_result_valid,"same-edge revoke masks both host directions");
        tick();@(negedge clk);quiesce=0;open_valid=0;
    endtask
    task admin_abort(input [63:0] ticket);
        @(negedge clk);host_abort_valid=1;host_abort_ticket=ticket;#1;
        ck(host_abort_ready&&host_abort_accepted,"actual local abort");
        tick();@(negedge clk);host_abort_valid=0;
    endtask
    task wait_drain;
        cycles=0;
        while(!drained)begin tick();ck(!descriptor_valid&&!byte_valid&&!rx_result_valid,"revoked outputs hidden");cycles=cycles+1;if(cycles>9000)$fatal(1,"combined drain timeout");end
    endtask
    initial begin
        $readmemh("packet.hex",packet);
        for(i=0;i<60;i=i+1)payload[i]=packet[i+4];
        tick();@(negedge clk);rst=0;
        configure(8'h40,1514);cpu(1,0,15,16'h0b,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[i*2+1],expected_ram[i*2]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h26,1,0);ck(drained&&!irq,"closed session rejects TXP");
        open_link(64'h100000001);
        // Existing RX descriptor can stage during the maximum TX copy.
        begin_frame(1);submit_tx(1);bytes_frame(1,60);receive_offer(2,1,0,0,0,1);
        ck(!drained&&host_pending,"both directions owned");
        receive_result(1,7,0);expected_rx(16'h0600,8'h47);
        wait_frame(1,1514);for(j=0;j<1514;j=j+1)expected_frame[j]=pattern(j);
        capture(1514);offer(1,0,0,1);ck(host_pending&&!drained&&!descriptor_valid,"released TX still pending");
        // New RX uses same packet RAM. Completion waits through actual RX lease.
        begin_frame(2);bytes_frame(2,60);receive_offer(2,2,0,0,0,1);
        cycles=0;while(!dut.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>20)$fatal(1,"RX claim");end
        @(negedge clk);msg_valid=1;msg_op=2;msg_ok=1;#1;
        cycles=0;while(!msg_ready)begin ck(!msg_accepted&&host_pending&&!drained,"RX lease blocks TX terminal");tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"completion starvation");end
        ck(msg_accepted,"actual terminal ready");tick();@(negedge clk);msg_valid=0;
        receive_result(2,7,0);expected_rx(16'h0700,8'h48);
        ck(drained,"both owners drained");cpu(0,0,7,0,0,3);ck(irq,"PRX and PTX");
        cpu(1,0,7,1,0,0);ck(irq,"PTX survives PRX W1C");cpu(1,0,7,2,0,0);ck(!irq,"PTX W1C");
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Revoke while an actual RX writer and released TX owner coexist.
        cpu(1,0,5,60,0,0);cpu(1,0,6,0,0,0);submit_tx(1);wait_frame(2,60);capture(60);offer(1,0,0,1);
        begin_frame(3);bytes_frame(3,60);receive_offer(2,3,0,0,0,1);
        cycles=0;while(!dut.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>20)$fatal(1,"RX claim");end
        revoke();ck(host_pending&&!drained&&!host_abort_ready,"both old owners still live");
        @(negedge clk);open_session=64'h200000001;open_valid=1;peer_reset_confirmed=1;
        repeat(5)begin #1;ck(!open_ready&&!active&&!rx_result_valid&&!descriptor_valid,"actual RX writer blocks new session");tick();end
        cycles=0;while(!host_abort_ready)begin tick();ck(!open_ready&&!active&&!rx_result_valid,"old writer drains privately");cycles=cycles+1;if(cycles>1000)$fatal(1,"writer drain");end
        ck(!drained&&!open_ready&&host_pending,"TX pending independently blocks reopen");
        @(negedge clk);peer_reset_confirmed=0;admin_abort(2);wait_drain();ck(!open_ready,"peer proof independently blocks reopen");
        expected_rx(16'h0800,8'h49);
        @(negedge clk);peer_reset_confirmed=1;#1;ck(open_ready&&open_accepted,"fresh open only after combined drain and peer proof");
        tick();@(negedge clk);open_valid=0;msg_session=64'h200000001;rx_msg_session=msg_session;
        cpu(0,0,7,0,0,9);ck(irq,"committed PRX survives local ABT/TXE");
        cpu(1,0,7,8,0,0);ck(irq,"PRX survives TXE W1C");cpu(1,0,7,1,0,0);ck(!irq,"PRX W1C");
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Stale identities in either direction cannot reach the shared NIC.
        rx_msg_session=64'h100000001;receive_offer(0,100,0,0,0,0);rx_msg_session=msg_session;
        begin_frame(1);bytes_frame(1,60);receive_offer(2,1,0,0,0,1);
        receive_result(1,7,0);expected_rx(16'h0900,8'h4a);
        submit_tx(1);wait_frame(3,60);msg_session=64'h100000001;offer(0,0,0,2);msg_session=64'h200000001;
        capture(60);offer(1,0,0,1);offer(2,0,0,1);
        cpu(0,0,7,0,0,9);cpu(1,0,7,9,0,0);ck(!irq&&drained,"both paths reusable");verify_ram();
        cpu(1,0,7,16'h7f,0,0);
        // RX drain must independently inhibit reopen: no TX owner exists.
        begin_frame(2);bytes_frame(2,60);receive_offer(2,2,0,0,0,1);
        cycles=0;while(!dut.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>20)$fatal(1,"RX claim");end
        revoke();ck(!host_pending&&!drained,"RX alone prevents combined drain");
        @(negedge clk);open_session=64'h300000001;open_valid=1;#1;
        ck(!open_ready&&!active,"RX alone prevents fresh session");
        cycles=0;while(!open_ready)begin tick();ck(!rx_result_valid&&!descriptor_valid&&!active,"revoked RX output hidden");cycles=cycles+1;if(cycles>1000)$fatal(1,"RX-only drain");end
        ck(open_accepted&&drained,"writer finished, fresh open allowed");
        tick();@(negedge clk);open_valid=0;msg_session=64'h300000001;rx_msg_session=msg_session;
        expected_rx(16'h0a00,8'h4b);cpu(0,0,7,0,0,1);cpu(1,0,7,1,0,0);
        // Held final byte is not committed; revoke before explicit COMMIT.
        begin_frame(1);bytes_frame(1,60);revoke();wait_drain();cpu(0,0,7,0,0,0);
        open_link(64'h400000001);
        // RX accepted before TXP, both old owners close while the guest
        // TXP response is held. RX stage must abort; TX reservation
        // cannot be mistaken for an idle interface or silently discarded.
        begin_frame(1);bytes_frame(1,6);submit_tx(0);revoke();
        @(negedge clk);open_session=64'h500000001;open_valid=1;host_abort_valid=1;host_abort_ticket=4;
        repeat(15)begin #1;ck(!open_ready&&!active&&!drained&&host_pending&&rsp_valid&&!descriptor_valid&&!rx_result_valid&&!host_abort_ready,"held guest TXP controls real old drain");tick();end
        @(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        cycles=0;while(!host_abort_accepted)begin tick();ck(!open_ready&&!active&&!descriptor_valid&&!rx_result_valid,"old TX copy hidden");cycles=cycles+1;if(cycles>220)$fatal(1,"reserved TX drain");end
        tick();@(negedge clk);host_abort_valid=0;
        cycles=0;while(!active)begin tick();cycles=cycles+1;if(cycles>15)$fatal(1,"fresh open");end
        @(negedge clk);open_valid=0;msg_session=64'h500000001;rx_msg_session=msg_session;
        cpu(0,0,7,0,0,8);cpu(1,0,7,8,0,0);verify_ram();
        cpu(1,0,7,16'h7f,0,0);
        // Both independently keyed host channels may handshake on one edge.
        // RX terminal ACK and TX completion must not arbitrate one another.
        submit_tx(1);wait_frame(5,60);capture(60);offer(1,0,0,1);
        begin_frame(1);bytes_frame(1,60);receive_offer(2,1,0,0,0,1);
        cycles=0;while(!rx_result_valid)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"RX result");end
        ck(rx_result_code==7&&rx_result_sequence==1&&host_pending&&!drained,"held RX result and released TX completion coexist");
        @(negedge clk);rx_msg_valid=1;rx_msg_op=4;rx_msg_sequence=1;rx_msg_session=64'h400000001;
        msg_valid=1;msg_op=2;msg_ok=1;#1;
        ck(rx_msg_ready&&rx_msg_rejected&&!rx_msg_accepted&&msg_ready&&msg_accepted,"stale RX cannot suppress valid TX completion");
        tick();@(negedge clk);rx_msg_valid=0;msg_valid=0;
        ck(rx_result_valid&&!host_pending&&!drained,"wrong RX ACK retains its owner independently");
        rx_msg_session=msg_session;receive_offer(4,1,0,0,0,1);
        ck(drained,"both owners independently retired");expected_rx(16'h0b00,8'h4c);
        cpu(0,0,7,0,0,3);cpu(1,0,7,3,0,0);verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Coordinated reset clears both fences, not packet SRAM.
        submit_tx(1);wait_frame(6,60);offer(0,0,0,1);tick();ck(byte_valid,"TX byte held");
        begin_frame(2);bytes_frame(2,60);
        @(negedge clk);rst=1;#1;ck(!active&&!byte_valid&&!rx_result_valid&&!drained,"reset masks both external paths");
        tick();@(negedge clk);rst=0;tick();ck(drained&&!active&&!irq,"both owners reset");
        configure(8'h40,60);verify_ram();cpu(1,0,7,16'h7f,0,0);
        open_link(64'h600000001);submit_tx(1);wait_frame(1,60);capture(60);offer(1,0,0,1);offer(2,0,1,1);
        cpu(0,0,7,0,0,2);ck(drained,"fresh session after coordinated reset");
        $display("PASS combined actual host session %0d checks, six full SRAM scans",checks);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
