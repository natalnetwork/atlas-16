`timescale 1ns/1ps
// Real guest TXP, session, immutable capture, and terminal IRQ.
module tb_ne2000_host_tx_frontend;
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
    atlas_ne2000_host_tx_frontend dut(.*);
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
    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
    endtask


    task open_link(input [63:0] key);
        @(negedge clk);open_valid=0;tick();@(negedge clk);open_valid=1;open_session=key;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh session accepted only after drain");
        tick();ck(active&&active_session==key,"actual session active");
        @(negedge clk);open_valid=0;msg_session=key;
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
    task revoke;
        @(negedge clk);quiesce=1;#1;
        ck(!active&&!msg_ready&&!descriptor_valid&&!byte_valid,"same-edge revoke masks host");
        tick();@(negedge clk);quiesce=0;open_valid=0;
    endtask
    task wait_drain;
        cycles=0;
        while(!drained)begin tick();cycles=cycles+1;if(cycles>15)$fatal(1,"drain timeout");end
        ck(!host_pending&&!host_ticket&&!descriptor_valid&&!byte_valid,"true TX drain");
    endtask
    task admin_abort(input [63:0] ticket);
        @(negedge clk);host_abort_valid=1;host_abort_ticket=ticket;#1;
        ck(host_abort_ready&&host_abort_accepted,"actual local abort");
        tick();@(negedge clk);host_abort_valid=0;wait_drain();
        cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,8);ck(irq,"local ABT/TXE");
        cpu(1,0,7,8,0,0);ck(!irq,"local abort W1C");
    endtask
    task submit(input [63:0] ticket,input integer length);
        cpu(1,0,0,16'h26,0,0);
        wait_frame(ticket,length);
    endtask
    integer ticket_no=0;
    initial begin
        tick();@(negedge clk);rst=0;
        configure(8'h40,60);cpu(1,0,15,16'h0a,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[i*2+1],expected_ram[i*2]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h26,1,0);ck(drained&&!irq,"closed session rejects guest TXP");
        open_link(64'h100000001);
        for(frames=0;frames<6;frames=frames+1)begin
            case(frames) 0:n=60;1:n=61;2:n=255;3:n=256;4:n=1513;default:n=1514;endcase
            configure(8'h40,n);cpu(1,0,15,16'h0a,0,0);
            for(j=0;j<n;j=j+1)expected_frame[j]=expected_ram[j];
            ticket_no=ticket_no+1;submit(ticket_no,n);
            offer(1,0,0,2);offer(2,0,1,2);offer(3,0,0,2);
            msg_ticket=msg_ticket+64'h100000000;offer(0,0,0,2);msg_ticket=ticket_no;
            msg_session=1;offer(0,0,0,2);msg_session=64'h100000001;
            offer(0,16'h8000,0,2);offer(0,1,0,2);
            // Overwrite the complete original TX area through guest DMA.
            descriptor(16'h4000,16'((n+1)&~1),1);
            for(j=0;j<(n+1)/2;j=j+1)begin
                expected_ram[j*2]^=8'hff;expected_ram[j*2+1]^=8'h3c;
                cpu(1,1,16,{expected_ram[j*2+1],expected_ram[j*2]},0,0);
            end
            cpu(1,0,7,16'h7f,0,0);
            capture(n);offer(0,n,0,2);offer(2,0,1,2);
            offer(1,0,0,1);ck(!descriptor_valid&&!dut.result_valid&&host_pending&&!drained&&host_ticket==msg_ticket,"release is not completion");
            offer(1,0,0,2);
            cpu(0,0,0,0,0,16'h16);cpu(1,0,0,16'h26,1,0);
            // Real guest request owns its acceptance edge; hold host
            // terminal offer until the registered CPU response is frozen.
            @(negedge clk);req_valid=1;req_write=0;req_port=0;req_wdata=0;
            msg_valid=1;msg_op=2;msg_ok=frames%2;#1;
            ck(req_ready&&!msg_ready&&!msg_accepted,"guest request wins completion edge");
            tick();ck(rsp_valid&&rsp_rdata==16'h16&&!rsp_error,"guest response frozen pending");
            @(negedge clk);req_valid=0;#1;ck(msg_ready&&msg_accepted,"held exact completion now accepted");
            tick();ck(rsp_valid&&rsp_rdata==16'h16&&!rsp_error,"terminal does not alter frozen response");
            @(negedge clk);msg_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
            wait_drain();
            cpu(0,0,4,0,0,frames%2?1:8);cpu(0,0,7,0,0,frames%2?2:8);ck(irq,"real guest terminal IRQ");
            offer(2,0,1,2);cpu(1,0,7,frames%2?2:8,0,0);ck(!irq,"W1C");
            verify_ram();cpu(1,0,7,16'h7f,0,0);
        end
        // New ticket while active, guest STOP cancels held byte and
        // cannot let stale completion mutate state.
        configure(8'h40,60);cpu(1,0,15,16'h0a,0,0);ticket_no=ticket_no+1;submit(ticket_no,60);
        offer(0,0,0,1);tick();ck(byte_valid,"held byte before STOP");
        @(negedge clk);req_valid=1;req_write=1;req_port=0;req_wdata=16'h21;msg_valid=1;msg_op=2;msg_ok=1;#1;
        ck(req_ready&&!byte_valid&&!descriptor_valid&&!msg_accepted,"STOP masks old data and completion");
        tick();@(negedge clk);req_valid=0;msg_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        wait_drain();cpu(0,0,7,0,0,16'h80);cpu(0,0,4,0,0,0);
        cpu(1,0,0,16'h22,0,0);
        // Pre-copy revoke with frozen TXP guest response; actual old
        // reservation must finish, not be dropped. Hold fresh open offer
        // after rearming to prove true drain, plus peer reset evidence.
        @(negedge clk);req_valid=1;req_write=1;req_port=0;req_wdata=16'h26;#1;ck(req_ready,"TXP admitted");
        tick();ticket_no=ticket_no+1;ck(rsp_valid&&host_pending&&host_ticket==ticket_no&&!drained,"reserved before response");
        @(negedge clk);req_valid=0;quiesce=1;#1;ck(!active&&!descriptor_valid,"revoke reserved TX");
        tick();@(negedge clk);quiesce=0;host_abort_valid=1;host_abort_ticket=ticket_no;tick();
        @(negedge clk);open_valid=1;open_session=64'h200000001;peer_reset_confirmed=1;
        repeat(5)begin #1;ck(!open_ready&&!active,"actual drain independently blocks open");tick();end
        @(negedge clk);peer_reset_confirmed=0;
        repeat(10)begin #1;ck(!open_ready&&!host_abort_ready&&!drained&&rsp_valid&&!descriptor_valid,"held guest response blocks actual drain");tick();end
        @(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        cycles=0;while(!host_abort_accepted)begin tick();ck(!open_ready&&!descriptor_valid&&!byte_valid,"revoked copy cannot leak");cycles=cycles+1;if(cycles>220)$fatal(1,"precopy drain timeout");end
        tick();@(negedge clk);host_abort_valid=0;wait_drain();ck(!open_ready,"peer proof still missing");
        @(negedge clk);peer_reset_confirmed=1;#1;ck(open_ready&&open_accepted,"fresh open after true drain and proof");
        tick();@(negedge clk);open_valid=0;msg_session=64'h200000001;
        cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,8);cpu(1,0,7,8,0,0);
        // Revoke while byte held; actual snapshot can disappear, but
        // pending ticket remains until exact local abandonment.
        ticket_no=ticket_no+1;submit(ticket_no,60);
        offer(0,0,0,1);tick();ck(byte_valid,"pending host byte");
        revoke();ck(!drained&&host_pending&&!descriptor_valid&&!byte_valid,"hidden old snapshot not a drain");
        @(negedge clk);host_abort_valid=1;host_abort_ticket=64'h100000000+ticket_no;#1;
        ck(host_abort_ready&&!host_abort_accepted,"wrong administrative key rejected");tick();
        @(negedge clk);host_abort_valid=0;admin_abort(ticket_no);
        open_link(64'h300000001);ticket_no=ticket_no+1;submit(ticket_no,60);
        for(j=0;j<60;j=j+1)expected_frame[j]=expected_ram[j];capture(60);offer(1,0,0,1);
        revoke();ck(!drained&&host_pending,"released old ticket still pending");
        admin_abort(ticket_no);open_link(64'h400000001);
        ticket_no=ticket_no+1;submit(ticket_no,60);
        msg_session=64'h300000001;offer(0,0,0,2);msg_session=64'h400000001;
        capture(60);offer(1,0,0,1);
        msg_session=64'h300000001;offer(2,0,1,2);msg_session=64'h400000001;
        offer(2,0,1,1);wait_drain();cpu(0,0,7,0,0,2);cpu(1,0,7,2,0,0);
        // Quiesce and guest TXP on same edge: no new reservation.
        @(negedge clk);quiesce=1;req_valid=1;req_write=1;req_port=0;req_wdata=16'h26;#1;
        ck(!active&&req_ready,"close and guest request coincide");tick();
        ck(rsp_valid&&rsp_error&&!host_pending,"closed edge TXP rejected without new ticket");
        @(negedge clk);quiesce=0;req_valid=0;rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
        wait_drain();open_link(64'h480000001);
        // Shared reset mid-stage retains packet SRAM, clears session.
        ticket_no=ticket_no+1;submit(ticket_no,60);offer(0,0,0,1);tick();
        @(negedge clk);rst=1;#1;ck(!active&&!byte_valid&&!descriptor_valid&&!drained,"reset masks old identity");tick();
        @(negedge clk);rst=0;tick();ck(drained&&!active&&!irq,"coordinated reset");
        configure(8'h40,60);verify_ram();
        open_link(64'h500000001);submit(1,60);capture(60);offer(1,0,0,1);offer(2,0,0,1);wait_drain();
        cpu(0,0,4,0,0,8);
        $display("PASS actual host TX frontend %0d checks, seven full SRAM scans",checks);$finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
