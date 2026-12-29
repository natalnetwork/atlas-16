`timescale 1ns/1ps
module tb_ne2000_bulk_tx_word #(parameter integer FAULT_CASE=0);
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;wire [15:0] rsp_rdata;
    logic ingress_fence=0,service_authorized=1,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0,boot_lifetime=64'h100000004,lease_token=64'h200000005,authorized_session=0;
    wire open_ready,open_accepted,open_rejected,active,drained;wire [63:0] active_session;
    logic stage_req_valid=0,stage_rsp_ready=0;
    logic [2:0] stage_req_op=0;
    logic [63:0] stage_req_frame=0,stage_req_lifetime=64'h100000004,stage_req_lease=64'h200000005,stage_req_session=0;
    logic [63:0] stage_rsp_lifetime=64'h100000004,stage_rsp_lease=64'h200000005,stage_rsp_session=0;
    logic [10:0] stage_req_length=0;logic [8:0] stage_req_index=0;
    logic [31:0] stage_req_wdata=0;logic [3:0] stage_req_be=15;
    wire stage_req_ready,stage_req_denied,stage_rsp_valid,stage_rsp_error;wire [31:0] stage_rsp_data;
    logic launch_valid=0,terminal_ready=0;
    logic [63:0] launch_frame=0,launch_lifetime=64'h100000004,launch_lease=64'h200000005,launch_session=0;
    logic [10:0] launch_length=0;
    logic [63:0] terminal_lifetime=64'h100000004,terminal_lease=64'h200000005,terminal_session=0;
    wire launch_ready,launch_denied,terminal_valid,terminal_local_error,busy;
    wire [63:0] terminal_frame;wire [3:0] terminal_code;wire [1:0] terminal_transport;

    wire tx_req_accepted,tx_descriptor_valid,tx_byte_valid,tx_byte_ready;
    wire [1:0] tx_req_op;
    logic host_abort_valid=0;logic [63:0] host_abort_ticket=0;
    wire host_pending,host_abort_ready,host_abort_accepted;wire [63:0] host_ticket;

    logic word_req_valid=0,word_req_ok=0,word_ready=0;
    logic [1:0] word_req_op=0;
    logic [8:0] word_req_index=0;
    logic [63:0] word_req_lifetime=0,word_req_lease=0,word_req_session=0,word_req_ticket=0;
    logic [63:0] word_rsp_lifetime=0,word_rsp_lease=0,word_rsp_session=0;
    wire word_req_ready,word_req_accepted,word_req_rejected,word_req_denied;
    wire word_descriptor_valid,word_valid,word_fault,word_release_ready,word_complete_ready;
    wire [63:0] word_descriptor_ticket,word_ticket;
    wire [10:0] word_descriptor_length;
    wire [8:0] word_index;
    wire [31:0] word_data;
    wire [3:0] word_be;
    wire word_last,word_drained;
    atlas_ne2000_bulk_duplex_word_frontend dut(.*);
    assign tx_req_accepted=dut.tx_req_accepted;
    assign tx_req_op=dut.tx_req_op;
    assign tx_descriptor_valid=dut.tx_descriptor_valid;
    assign tx_byte_valid=dut.tx_byte_valid;
    assign tx_byte_ready=dut.tx_byte_ready;
    always #5 clk=~clk;
    integer checks=0,i,j,cycles,frames=0,ram_scans=0;
    logic [7:0] expected_ram [0:16383],packet[0:67];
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
        @(negedge clk);authorized_session=key;open_valid=0;tick();
        @(negedge clk);authorized_session=key;open_session=key;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh session accepted");
        tick();ck(active&&active_session==key,"actual session active");
        @(negedge clk);open_valid=0;authorized_session=key;
    endtask


    task tags;
        word_req_lifetime=boot_lifetime;word_rsp_lifetime=boot_lifetime;
        word_req_lease=lease_token;word_rsp_lease=lease_token;
        word_req_session=authorized_session;word_rsp_session=authorized_session;
        stage_req_lifetime=boot_lifetime;stage_req_lease=lease_token;stage_req_session=authorized_session;
        stage_rsp_lifetime=boot_lifetime;stage_rsp_lease=lease_token;stage_rsp_session=authorized_session;
        launch_lifetime=boot_lifetime;launch_lease=lease_token;launch_session=authorized_session;
        terminal_lifetime=boot_lifetime;terminal_lease=lease_token;terminal_session=authorized_session;
    endtask
    task offer(input [1:0] op,input [8:0] index,input bit ok,input bit accepted);
        @(negedge clk);word_req_valid=1;word_req_op=op;word_req_index=index;word_req_ok=ok;#1;
        ck(word_req_ready&&!word_req_denied&&word_req_accepted==accepted&&word_req_rejected!=accepted,"exact word offer");
        tick();@(negedge clk);word_req_valid=0;
    endtask
    task wait_descriptor(input [63:0] ticket,input integer length);
        cycles=0;
        while(!word_descriptor_valid)begin tick();ck(host_pending&&host_ticket==ticket,"actual TX owner");cycles=cycles+1;if(cycles>3*length+40)$fatal(1,"descriptor timeout");end
        ck(word_descriptor_ticket==ticket&&word_descriptor_length==length&&!word_fault&&!word_drained,"exact actual TX descriptor");
        word_req_ticket=ticket;
    endtask
    task send_tx(input integer n);
        cpu(1,0,5,n&255,0,0);cpu(1,0,6,n>>8,0,0);
        cpu(1,0,0,16'h26,0,0);
    endtask
    integer total_words=0,total_bytes=0,max_word_clocks=0,word_clocks,actual_bytes=0,releases=0,completions=0;
    always @(posedge clk)begin
        if(!rst&&tx_req_accepted)case(tx_req_op)
            0:actual_bytes=actual_bytes+1;
            1:releases=releases+1;
            2:completions=completions+1;
            default:ck(0,"unexpected actual guard offer");
        endcase
    end
    task check_word(input integer index,n,input bit changed,input bit test_tags);
        reg [31:0] want;reg [3:0] be;integer k;
        want=0;be=0;
        for(k=0;k<4;k=k+1)if(index*4+k<n)begin
            want[k*8+:8]=changed?((k&1)?8'h5a:8'ha5):pattern(index*4+k);
            be[k]=1;
        end
        offer(0,index,0,1);word_clocks=0;
        while(!word_valid)begin tick();word_clocks=word_clocks+1;if(word_clocks>40)$fatal(1,"word timeout");end
        if(word_clocks>max_word_clocks)max_word_clocks=word_clocks;
        ck(word_index==index&&word_ticket==word_req_ticket&&word_data==want&&word_be==be&&word_last==(index==(n-1)/4),"exact packed little endian bytes and final mask");
        if(test_tags)begin
            // Old reader cannot see the data, consume the word or re-open a new request.
            @(negedge clk);word_rsp_lifetime=boot_lifetime^64'h100000000;word_ready=1;#1;
            ck(!word_valid&&word_data==0&&word_ticket==0&&word_be==0&&!word_last&&!word_descriptor_valid,"stale lifetime hidden");tick();
            @(negedge clk);word_rsp_lifetime=boot_lifetime;word_rsp_lease=lease_token^64'h100000000;#1;
            ck(!word_valid&&word_data==0&&!word_descriptor_valid,"stale lease hidden");tick();
            @(negedge clk);word_rsp_lease=lease_token;word_rsp_session=authorized_session^64'h100000000;#1;
            ck(!word_valid&&word_data==0&&!word_descriptor_valid,"stale session hidden");tick();
            @(negedge clk);word_ready=0;tags();#1;
            ck(word_valid&&word_data==want&&word_be==be&&word_index==index,"wrong readers did not consume");
            word_req_valid=1;word_req_op=0;word_req_index=index+1;#1;
            ck(!word_req_ready&&!word_req_accepted,"held word blocks next request");tick();@(negedge clk);word_req_valid=0;
        end
        @(negedge clk);word_ready=1;tick();ck(!word_valid,"word consumed exactly once");
        @(negedge clk);word_ready=0;total_words=total_words+1;
        for(k=0;k<4;k=k+1)if(be[k])total_bytes=total_bytes+1;
    endtask
    task capture(input integer n,input bit changed,input bit test_tags);
        integer k;
        if(test_tags)begin
            for(k=0;k<3;k=k+1)begin
                @(negedge clk);word_req_lifetime=boot_lifetime^(k==0?64'h100000000:0);
                word_req_lease=lease_token^(k==1?64'h100000000:0);
                word_req_session=authorized_session^(k==2?64'h100000000:0);
                word_req_valid=1;word_req_op=0;word_req_index=0;#1;
                ck(!word_req_ready&&!word_req_accepted&&!word_req_rejected&&word_req_denied,"stale exact word request");tick();
                @(negedge clk);word_req_valid=0;
            end
            tags();word_req_ticket=word_req_ticket^64'h100000000;offer(0,0,0,0);word_req_ticket=word_req_ticket^64'h100000000;
            offer(0,1,0,0);offer(1,0,0,0);offer(2,0,1,0);
        end
        for(k=0;k<(n+3)/4;k=k+1)check_word(k,n,changed,test_tags&&k==0);
        ck(word_release_ready&&!word_complete_ready&&host_pending,"last word consumed, release not yet done");
        offer(0,0,0,0);offer(2,0,1,0);
        offer(1,0,0,1);ck(word_complete_ready&&!word_release_ready&&host_pending&&!tx_descriptor_valid&&!word_descriptor_valid,"real snapshot release, TX retained");
        offer(1,0,0,0);offer(2,0,1,1);ck(word_drained&&!host_pending&&drained,"actual completion accepted once");
        cpu(0,0,7,0,0,2);ck(irq,"actual PTX");
        cpu(1,0,7,2,0,0);ck(!irq,"PTX W1C");
    endtask
    task stage_op(input [2:0] op,input [10:0] len,input [8:0] index,input [31:0] data);
        @(negedge clk);stage_req_valid=1;stage_req_op=op;stage_req_frame=1;stage_req_length=len;
        stage_req_index=index;stage_req_wdata=data;stage_req_be=15;#1;
        ck(stage_req_ready&&!stage_req_denied,"RX upload ready");tick();
        @(negedge clk);stage_req_valid=0;stage_rsp_ready=1;#1;
        ck(stage_rsp_valid&&!stage_rsp_error,"RX upload response");tick();@(negedge clk);stage_rsp_ready=0;
    endtask
    task concurrent_rx;
        integer k;
        stage_op(0,60,0,0);
        for(k=0;k<15;k=k+1)stage_op(1,0,k,{packet[4*k+7],packet[4*k+6],packet[4*k+5],packet[4*k+4]});
        stage_op(2,0,0,0);
        @(negedge clk);launch_valid=1;launch_frame=1;launch_length=60;#1;
        ck(launch_ready&&!launch_denied,"RX launch");tick();@(negedge clk);launch_valid=0;
        cycles=0;while(!dut.nic.full.nic.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"RX writer claim");end
    endtask
    integer completion_wait=0;
    task overlap_complete;
        integer k;
        send_tx(60);wait_descriptor(7,60);
        for(k=0;k<15;k=k+1)check_word(k,60,1,0);
        offer(1,0,0,1);ck(word_complete_ready&&host_pending,"released TX awaiting actual completion");
        concurrent_rx();
        @(negedge clk);word_req_valid=1;word_req_op=2;word_req_index=0;word_req_ok=1;#1;
        cycles=0;while(!word_req_ready)begin
            ck(!word_req_accepted&&!word_req_rejected&&host_pending&&word_complete_ready,"actual writer backpressures completion, no fake terminal");tick();cycles=cycles+1;
            if(cycles>1000)$fatal(1,"TX completion starvation");
        end
        completion_wait=cycles;ck(word_req_accepted&&cycles>0,"real TX completion only after RX writer");tick();@(negedge clk);word_req_valid=0;
        cycles=0;while(!terminal_valid)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"RX terminal");end
        ck(terminal_frame==1&&terminal_code==7&&!terminal_local_error,"actual RX result");
        @(negedge clk);terminal_ready=1;tick();@(negedge clk);terminal_ready=0;
        cycles=0;while(!drained)begin tick();cycles=cycles+1;if(cycles>40)$fatal(1,"both terminals drain");end
        ck(word_drained&&!host_pending&&!terminal_valid,"both actual owners retired");
        for(j=0;j<68;j=j+1)expected_ram[16'h0600+j]=packet[j];
        cpu(0,0,7,0,0,3);ck(irq,"independent TX/RX guest status");
        cpu(1,0,7,1,0,0);ck(irq,"PTX after PRX W1C");cpu(1,0,7,2,0,0);
    endtask
    initial begin
        $readmemh("packet.hex",packet);
        tick();@(negedge clk);rst=0;
        open_link(64'h300000001);tags();
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        send_tx(60);wait_descriptor(1,60);
        if(FAULT_CASE)begin
            offer(0,0,0,1);
            cycles=0;while(!word_fault)begin tick();cycles=cycles+1;if(cycles>40)$fatal(1,"bad metadata not faulted");end
            ck(tx_byte_valid&&!tx_byte_ready&&!word_valid&&word_data==0&&actual_bytes==1&&host_pending,"malformed actual byte held, no false word");
            @(negedge clk);word_req_valid=1;word_req_op=2;word_req_ok=1;#1;
            ck(!word_req_ready&&!word_req_accepted&&completions==0,"fault cannot fabricate completion");tick();
            @(negedge clk);word_req_valid=0;lease_token=lease_token+1;#1;
            ck(!word_fault&&!word_valid&&!active&&host_pending,"revoked fault hidden");tick();ck(word_drained,"private fault state cleared");
            cycles=0;while(!host_abort_ready)begin tick();cycles=cycles+1;if(cycles>200)$fatal(1,"fault drain");end
            @(negedge clk);host_abort_valid=1;host_abort_ticket=1;#1;
            ck(host_abort_accepted,"actual admin cancel after malformed metadata");tick();@(negedge clk);host_abort_valid=0;
            cycles=0;while(!drained)begin tick();cycles=cycles+1;if(cycles>200)$fatal(1,"actual fault owner drain");end
            ck(releases==0&&completions==0,"no implicit terminal or replay");
            cpu(0,0,7,0,0,8);verify_ram();
            $display("PASS actual malformed TX byte binding: %0d checks, %0d scans",checks,ram_scans);$finish;
        end
        capture(60,0,1);
        send_tx(61);wait_descriptor(2,61);capture(61,0,0);
        send_tx(63);wait_descriptor(3,63);capture(63,0,0);
        send_tx(1514);wait_descriptor(4,1514);
        descriptor(16'h4000,1514,1);
        for(i=0;i<757;i=i+1)begin cpu(1,1,16,16'h5aa5,0,0);expected_ram[i*2]=8'ha5;expected_ram[i*2+1]=8'h5a;end
        cpu(1,0,7,16'h40,0,0);
        capture(1514,0,1);
        ck(total_words==426&&total_bytes==1698&&actual_bytes==1698&&releases==4&&completions==4,"exact word/byte and terminal counts");
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Fenced held word: actual TX owner remains pending and cannot
        // become a fake completion when old reader keeps ready asserted.
        send_tx(60);wait_descriptor(5,60);offer(0,0,0,1);
        cycles=0;while(!word_valid)begin tick();cycles=cycles+1;if(cycles>40)$fatal(1,"word before revoke");end
        ck(word_data==32'h5aa55aa5&&host_pending,"fresh real snapshot");
        @(negedge clk);word_ready=1;lease_token=lease_token+1;#1;
        ck(!active&&!word_valid&&word_data==0&&!word_descriptor_valid&&!word_req_ready&&host_pending,"same-edge revoke masks held word");tick();
        ck(word_drained&&host_pending&&!drained&&releases==4&&completions==4,"actual old pending not silently completed");
        @(negedge clk);word_ready=0;authorized_session=64'h400000001;open_session=authorized_session;open_valid=0;tick();
        @(negedge clk);open_valid=1;peer_reset_confirmed=0;#1;ck(!open_ready&&!active,"both proofs needed");
        cycles=0;while(!host_abort_ready)begin tick();ck(!open_ready,"old TX drains snapshot");cycles=cycles+1;if(cycles>200)$fatal(1,"admin drain");end
        @(negedge clk);host_abort_valid=1;host_abort_ticket=5;#1;ck(host_abort_accepted,"explicit local cancellation");tick();
        @(negedge clk);host_abort_valid=0;cycles=0;while(!drained)begin tick();cycles=cycles+1;if(cycles>200)$fatal(1,"old TX drain");end
        #1;ck(!open_ready&&!active,"peer evidence still missing");
        @(negedge clk);peer_reset_confirmed=1;#1;ck(open_ready&&open_accepted,"new actual session after proof");tick();@(negedge clk);open_valid=0;tags();
        cpu(0,0,7,0,0,8);cpu(1,0,7,8,0,0);
        send_tx(60);wait_descriptor(6,60);capture(60,1,0);
        verify_ram();
        ck(total_words==441&&total_bytes==1758&&actual_bytes==1762&&releases==5&&completions==5,"post-revoke no replay exact totals");
        cpu(1,0,7,16'h7f,0,0);
        overlap_complete();
        // Consumer's actual reported failure must reach the NIC as TXE,
        // never be converted into a successful transmit (no wire claim).
        send_tx(60);wait_descriptor(8,60);
        for(j=0;j<15;j=j+1)check_word(j,60,1,0);
        offer(1,0,0,1);offer(2,0,0,1);
        cpu(0,0,7,0,0,8);ck(irq&&word_drained&&!host_pending,"actual failed completion TXE");
        cpu(1,0,7,8,0,0);
        // Guest STOP cancels actual TX with a held word. The same live
        // lease may accept a different fresh actual ticket after drain.
        send_tx(60);wait_descriptor(9,60);offer(0,0,0,1);
        cycles=0;while(!word_valid)begin tick();cycles=cycles+1;if(cycles>40)$fatal(1,"held word before STOP");end
        cpu(1,0,0,16'h21,0,0);
        ck(!word_valid&&!word_descriptor_valid&&!host_pending&&word_drained,"real guest STOP invalidates local word");
        cpu(1,0,0,16'h22,0,0);cpu(1,0,7,16'h7f,0,0);
        send_tx(60);wait_descriptor(10,60);capture(60,1,0);
        verify_ram();
        ck(total_words==486&&total_bytes==1938&&actual_bytes==1946&&releases==8&&completions==8,"exact totals including canceled snapshots");
        $display("PASS actual TX word packer %0d checks, %0d SRAM scans, words %0d bytes %0d actual byte requests %0d max local word clocks %0d releases/completions %0d/%0d TX completion wait %0d",checks,ram_scans,total_words,total_bytes,actual_bytes,max_word_clocks,releases,completions,completion_wait);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
