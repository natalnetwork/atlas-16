`timescale 1ns/1ps
// Actual guest TXP -> dedicated NIC lease -> immutable snapshot. Offline.
module tb_ne2000_tx_frontend;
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
    atlas_ne2000_tx_frontend dut(.host_admit(1'b1),.host_abort_valid(1'b0),.host_abort_ticket(64'b0),.host_pending(),.host_cancel(),.host_drained(),.host_ticket(),.host_abort_ready(),.host_abort_accepted(),.*);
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
    task submit(input integer len);
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h26;
        frame_begin_valid=1;#1;ck(req_ready&&!frame_begin_ready,"CPU takes precedence");
        tick();expected_ticket=expected_ticket+1;
        ck(rsp_valid&&!rsp_error&&!result_valid&&!req_ready&&!result_ticket,"accepted command holds copy lease");
        @(negedge clk);req_valid=0;
        repeat(7)begin tick();ck(rsp_valid&&!result_valid&&!req_ready&&!frame_begin_ready,"held guest response");end
        @(negedge clk);rsp_ready=1;tick();ck(!rsp_valid,"guest response drains");
        @(negedge clk);rsp_ready=0;req_valid=1;req_write=0;req_port=0;req_wdata=0;
        complete_valid=1;complete_ticket=expected_ticket;complete_ok=1;
        // Hold consumer ready early in one case: no discard before exposure.
        result_ready=frames==0;
        cycles=0;
        while(!req_ready)begin
            ck(!frame_begin_ready&&!frame_owned&&!result_valid&&!read_ready&&!result_ticket&&!complete_ready,"copy exclusively owns packet SRAM");
            tick();cycles=cycles+1;
            if(cycles>3*len+16)$fatal(1,"copy timeout");
        end
        // Lease has released but result not armed, CPU wins next edge.
        ck(!result_valid&&!read_ready&&!result_ticket&&!complete_ready,"no premature success exposure");
        tick();ck(rsp_valid&&!rsp_error&&rsp_rdata==16'h26,"poll pending CR");
        @(negedge clk);#1;
        ck(complete_ready&&!complete_accepted&&!result_valid,"early matching completion rejected on report edge");
        tick();
        // Source holds valid until a handshake. Early rejected completion
        // was consumed, so withdraw before the next edge.
        @(negedge clk);complete_valid=0;result_ready=0;req_valid=0;frame_begin_valid=0;rsp_ready=1;
        #1;ck(result_valid&&result==1&&frame_len==len&&result_ticket==expected_ticket&&!frame_owned,"copy valid only after matching report");
        saved_ticket=result_ticket;
        tick();ck(!rsp_valid&&result_valid&&result_ticket==saved_ticket,"held result despite premature readiness");
        @(negedge clk);rsp_ready=0;
        complete(saved_ticket^64'h8000000000000000,1,0);
        complete(saved_ticket-1,0,0);
        ck(result_valid&&result_ticket==saved_ticket,"wrong completion no effect");
    endtask
    task verify_ram;
        descriptor(16'h4000,16'h4000,0);
        for(i=0;i<8192;i=i+1)cpu(0,1,16,0,0,{expected_ram[2*i+1],expected_ram[2*i]});
    endtask
    task cancel_result(input bit reset_port);
        // Rejected malformed command cannot hide valid result.
        cpu(1,0,0,16'h0121,1,0);
        ck(result_valid,"invalid STOP does not cancel");
        @(negedge clk);read_req=1;read_index=0;#1;ck(read_ready,"read before cancel");tick();
        ck(read_valid&&read_byte===expected_frame[0],"last read before cancel");
        // Valid STOP/reset has priority over simultaneous result/read consumption.
        @(negedge clk);req_valid=1;req_write=!reset_port;req_word=0;
        req_port=reset_port?31:0;req_wdata=16'h21;result_ready=reset_port;
        complete_valid=1;complete_ticket=saved_ticket;complete_ok=1;
        #1;ck(req_ready&&!complete_ready&&!result_valid&&!read_ready&&!read_valid&&!read_error&&read_byte==0&&frame_len==0&&!result_ticket,"accepted cancellation wins before edge");
        tick();ck(rsp_valid&&!rsp_error&&!result_valid&&!read_ready&&!read_valid,"canceled");
        @(negedge clk);req_valid=0;result_ready=0;read_req=0;rsp_ready=1;
        tick();@(negedge clk);rsp_ready=0;complete_valid=0;
        complete(saved_ticket,1,0);
        cpu(0,0,0,0,0,16'h21);cpu(0,0,4,0,0,0);
        cpu(0,0,7,0,0,16'h80);
    endtask
    initial begin
        tick();@(negedge clk);rst=0;
        configure(8'h40,60);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[i*2+1],expected_ram[i*2]},0,0);
        if($test$plusargs("fault"))begin
            // Runner injects a response error at the actual stage boundary.
            // No artificial success or payload can escape the composition.
            configure(8'h40,60);
            cpu(1,0,15,16'h0a,0,0);
            cpu(1,0,0,16'h26,0,0);
            @(negedge clk);complete_valid=1;complete_ok=1;complete_ticket=1;result_ready=1;read_req=1;
            cycles=0;
            while(!irq)begin
                #1;ck(!result_valid&&!read_ready&&!read_valid&&!result_ticket&&!complete_accepted,"failed copy cannot escape");
                tick();cycles=cycles+1;
                if(cycles>3*60+20)$fatal(1,"copy failure not published");
            end
            @(negedge clk);complete_valid=0;result_ready=0;read_req=0;
            cpu(0,0,0,0,0,16'h22);cpu(0,0,4,0,0,8);cpu(0,0,7,0,0,8);
            complete(1,1,0);cpu(0,0,4,0,0,8);verify_ram();
            cpu(1,0,7,16'h7f,0,0);ck(!irq,"failure acknowledgment");
            $display("PASS injected actual snapshot response fault %0d checks",checks);$finish;
        end
        configure(8'h45,257);cpu(1,0,0,16'h26,1,0);ck(!result_valid,"invalid packet");
        for(frames=0;frames<8;frames=frames+1)begin
            case(frames)
                0:n=60;1:n=61;2:n=255;3:n=256;4:n=257;5:n=1024;6:n=1513;default:n=1514;
            endcase
            configure(8'h40,n);
            for(j=0;j<n;j=j+1)expected_frame[j]=expected_ram[j];
            submit(n);
            cpu(0,0,0,0,0,16'h26);
            cpu(1,0,0,16'h26,1,0);
            // Actual guest DMA overwrites all original source words while
            // consumer holds result. Odd lengths include one adjacent byte.
            descriptor(16'h4000,16'((n+1)&~1),1);
            for(j=0;j<(n+1)/2;j=j+1)begin
                expected_ram[j*2]=expected_ram[j*2]^8'hff;
                expected_ram[j*2+1]=expected_ram[j*2+1]^8'h3c;
                cpu(1,1,16,{expected_ram[j*2+1],expected_ram[j*2]},0,0);
                ck(result_valid&&frame_len==n,"held immutable descriptor");
            end
            // RX can acquire while host is holding snapshot.
            @(negedge clk);frame_begin_valid=1;#1;ck(frame_begin_ready,"RX available after TX copy");tick();
            ck(frame_owned&&!req_ready&&result_valid,"RX and private result coexist");
            @(negedge clk);frame_begin_valid=0;frame_end_valid=1;tick();ck(!frame_owned,"RX release");
            @(negedge clk);frame_end_valid=0;
            for(j=0;j<n;j=j+1)read_snapshot(j,0,expected_frame[j]);
            read_snapshot(n,1,0);read_snapshot(16'h0800,1,0);read_snapshot(16'hffff,1,0);
            verify_ram();
            cpu(1,0,7,16'h7f,0,0); // clear RDC
            cpu(1,0,15,16'h0a,0,0);
            if(frames<4)cancel_result(frames[0]);
            else begin
                if(frames<6)begin
                    // Completion invalidates indexed read pulse and held result
                    // atomically, even without result-ready.
                    @(negedge clk);read_req=1;read_index=0;#1;ck(read_ready,"read before completion");tick();
                    ck(read_valid&&read_byte==expected_frame[0],"last byte before completion");
                    @(negedge clk);complete_valid=1;complete_ticket=saved_ticket;complete_ok=frames[0];
                    #1;ck(complete_ready&&complete_accepted&&!result_valid&&!read_valid&&!read_ready&&!result_ticket&&read_byte==0,"completion hides old result before edge");
                    tick();ck(!result_valid&&!read_ready&&!read_valid&&irq,"completion updates IRQ");
                    @(negedge clk);complete_valid=0;read_req=0;
                end else begin
                    @(negedge clk);result_ready=1;read_req=1;#1;ck(!read_ready,"release wins read");tick();
                    ck(!result_valid&&!read_valid&&!read_ready,"result released");
                    @(negedge clk);result_ready=0;read_req=0;
                    cpu(0,0,0,0,0,16'h0e); // copy release is not send completion
                    cpu(1,0,0,16'h26,1,0);
                    complete(saved_ticket,frames[0],1);
                    ck(irq,"completion after result release");
                end
                complete(saved_ticket,!frames[0],0);
                cpu(0,0,0,0,0,16'h0a);
                cpu(0,0,4,0,0,frames[0]?1:8);
                cpu(0,0,7,0,0,frames[0]?2:8);
                cpu(1,0,15,0,0,0);ck(!irq,"mask gates status");
                cpu(1,0,15,16'h0a,0,0);ck(irq,"unmask sticky");
                cpu(1,0,7,frames[0]?2:8,0,0);ck(!irq,"W1C");
                cpu(0,0,4,0,0,frames[0]?1:8);
            end
        end
        // A STOP already queued at copy release wins before report arms.
        configure(8'h40,60);cpu(1,0,0,16'h26,0,0);expected_ticket=expected_ticket+1;
        @(negedge clk);req_valid=1;req_write=1;req_word=0;req_port=0;req_wdata=16'h21;
        complete_valid=1;complete_ok=1;complete_ticket=expected_ticket;result_ready=1;
        cycles=0;
        while(!req_ready)begin
            ck(!result_valid&&!complete_ready,"queued STOP waits for copy drain");
            tick();cycles=cycles+1;if(cycles>3*60+20)$fatal(1,"queued STOP timeout");
        end
        ck(!result_valid&&!result_ticket&&!complete_ready,"STOP wins unarmed report");
        tick();ck(rsp_valid&&!rsp_error&&!result_valid&&!irq,"STOP cancels before exposure");
        @(negedge clk);req_valid=0;complete_valid=0;result_ready=0;rsp_ready=1;
        tick();@(negedge clk);rsp_ready=0;
        complete(expected_ticket,1,0);
        cpu(0,0,0,0,0,16'h21);cpu(0,0,4,0,0,0);cpu(0,0,7,0,0,16'h80);
        // Reset while still copying; no partial result, guest can restart.
        configure(8'h40,1514);cpu(1,0,0,16'h26,0,0);
        repeat(19)begin tick();ck(!result_valid&&!read_ready&&!req_ready,"partial copy inaccessible");end
        @(negedge clk);rst=1;tick();ck(!result_valid&&!read_valid&&!req_ready,"shared reset mid-copy");
        @(negedge clk);rst=0;expected_ticket=0;cpu(0,0,0,0,0,16'h21);
        verify_ram();
        configure(8'h40,60);submit(60);
        @(negedge clk);rst=1;tick();ck(!result_valid&&!read_ready&&!read_valid,"reset held snapshot");
        @(negedge clk);rst=0;expected_ticket=0;cpu(0,0,0,0,0,16'h21);
        configure(8'h40,60);submit(60);
        for(j=0;j<60;j=j+1)read_snapshot(j,0,expected_ram[j]);
        complete(saved_ticket,1,1);cpu(0,0,4,0,0,1);
        $display("PASS actual TX frontend %0d complete test frames %0d checks",frames+2,checks);
        $finish;
    end
    initial begin #20000000;$fatal(1,"watchdog");end
endmodule
