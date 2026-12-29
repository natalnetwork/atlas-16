`timescale 1ns/1ps
module tb_ne2000_bulk_stage_cdc_frontend #(parameter H=5,D=7);
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;wire [15:0] rsp_rdata;
    logic ingress_fence=0,service_authorized=1,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0,boot_lifetime=64'h100000004,lease_token=64'h200000005,authorized_session=0;
    wire open_ready,open_accepted,open_rejected,active,drained;wire [63:0] active_session;
    logic launch_valid=0,terminal_ready=0;
    logic [63:0] launch_frame=0,launch_lifetime=64'h100000004,launch_lease=64'h200000005,launch_session=0;
    logic [10:0] launch_length=0;
    logic [63:0] terminal_lifetime=64'h100000004,terminal_lease=64'h200000005,terminal_session=0;
    wire launch_ready,launch_denied,terminal_valid,terminal_local_error,busy;
    wire [63:0] terminal_frame;wire [3:0] terminal_code;wire [1:0] terminal_transport;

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

    logic h_clk=0,hen=1,stop=1,transport_reset=0,external_control_drained=1;
    logic h_fence=0,h_authorized=1;
    logic [63:0] h_lifetime=64'h100000004,h_lease=64'h200000005,h_session=0;
    logic h_req_valid=0,h_rsp_ready=0;
    logic [2:0] h_req_op=0;
    logic [63:0] h_req_frame=0,h_req_lifetime=0,h_req_lease=0,h_req_session=0;
    logic [10:0] h_req_length=0;logic [8:0] h_req_index=0;logic [31:0] h_req_data=0;logic [3:0] h_req_be=15;
    logic [63:0] h_rsp_lifetime=0,h_rsp_lease=0,h_rsp_session=0;
    wire h_req_ready,h_req_denied,h_rsp_valid,h_drained,d_drained,h_quarantined,h_fault,stopped,nic_drained;
    wire [2:0] h_rsp_op;wire [63:0] h_rsp_frame;wire [8:0] h_rsp_index;wire [1:0] h_rsp_status;wire [31:0] h_rsp_data;
    atlas_ne2000_bulk_stage_cdc_frontend dut(.*);
    always #D clk=~clk;
    always #H if(hen)h_clk=~h_clk;
    integer checks=0,i,j,cycles,frames=0,ram_scans=0;
    logic [7:0] expected_ram [0:16383],packet[0:67],maximum[0:1521];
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


    task ht;@(posedge h_clk);#1;endtask
    task d_tags;
        launch_lifetime=boot_lifetime;launch_lease=lease_token;launch_session=authorized_session;
        terminal_lifetime=boot_lifetime;terminal_lease=lease_token;terminal_session=authorized_session;
        word_req_lifetime=boot_lifetime;word_req_lease=lease_token;word_req_session=authorized_session;
        word_rsp_lifetime=boot_lifetime;word_rsp_lease=lease_token;word_rsp_session=authorized_session;
    endtask
    task h_tags;
        h_req_lifetime=h_lifetime;h_req_lease=h_lease;h_req_session=h_session;
        h_rsp_lifetime=h_lifetime;h_rsp_lease=h_lease;h_rsp_session=h_session;
    endtask
    task set_session(input [63:0] key);
        @(negedge clk);authorized_session=key;open_session=key;d_tags();
        @(negedge h_clk);h_session=key;h_lifetime=boot_lifetime;h_lease=lease_token;h_tags();
    endtask
    task stopped_proof;
        cycles=0;while(!stopped)begin tick();cycles=cycles+1;if(cycles>300)$fatal(1,"stop proof timeout");end
        ck(h_drained&&d_drained,"round trip actual transport stop/drain");
    endtask
    task open_link(input [63:0] key);
        @(negedge clk);stop=1;open_valid=0;peer_reset_confirmed=0;
        set_session(key);stopped_proof();cycles=0;
        while(!nic_drained)begin tick();cycles=cycles+1;if(cycles>15000)$fatal(1,"actual owner drain");end
        @(negedge clk);peer_reset_confirmed=1;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"fresh proof opens actual NIC");
        tick();ck(active&&active_session==key,"actual NIC active");@(negedge clk);open_valid=0;
    endtask
    task start_upload;
        @(negedge clk);stop=0;
        cycles=0;while(!h_req_ready)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"run admission timeout");end
    endtask
    task offer(input [2:0] op,input [63:0] id,input [10:0] len,input [8:0] idx,input [31:0] data,input [3:0] be);
        @(negedge h_clk);h_req_valid=1;h_req_op=op;h_req_frame=id;h_req_length=len;h_req_index=idx;h_req_data=data;h_req_be=be;#1;
        cycles=0;while(!h_req_ready)begin ck(!h_req_denied,"upload authority");ht();cycles=cycles+1;if(cycles>200)$fatal(1,"stage admission timeout");end
        ht();@(negedge h_clk);h_req_valid=0;h_req_op=7;h_req_data=32'hdeadbeef;
    endtask
    task reply(input [2:0] op,input [63:0] id,input [8:0] index,input [1:0] status,input [31:0] data);
        cycles=0;while(!h_rsp_valid)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"stage reply timeout");end
        ck(h_rsp_op==op&&h_rsp_frame==id&&h_rsp_index==index&&h_rsp_status==status&&h_rsp_data==data,"real stage result across clocks");
        @(negedge h_clk);h_rsp_ready=1;ht();@(negedge h_clk);h_rsp_ready=0;
    endtask
    task upload(input [63:0] id,input integer n,input bit held_seal);
        integer k,l;reg [31:0] w;reg [3:0] be;
        start_upload();offer(0,id,n,0,0,15);reply(0,id,0,0,0);
        for(k=0;k<(n+3)/4;k=k+1)begin
            w=0;be=0;
            for(l=0;l<4;l=l+1)if(k*4+l<n)begin
                w[l*8+:8]=n==1514?maximum[k*4+l+4]:packet[k*4+l+4];be[l]=1;
            end
            offer(1,id,0,k,w,be);reply(1,id,k,0,0);
        end
        offer(2,id,0,0,0,15);
        if(!held_seal)reply(2,id,0,0,0);
    endtask
    task launch(input [63:0] id,input integer n);
        @(negedge clk);stop=1;stopped_proof();
        @(negedge clk);launch_valid=1;launch_frame=id;launch_length=n;#1;
        ck(launch_ready&&!launch_denied,"local launch after roundtrip proof");tick();@(negedge clk);launch_valid=0;ck(busy,"actual scheduler active");
    endtask
    task terminal(input [63:0] id,input [3:0] code);
        cycles=0;while(!terminal_valid)begin tick();cycles=cycles+1;if(cycles>20000)$fatal(1,"actual RX result timeout");end
        ck(terminal_frame==id&&terminal_code==code&&terminal_transport==0&&!terminal_local_error,"actual RX terminal");
        @(negedge clk);terminal_ready=1;tick();@(negedge clk);terminal_ready=0;
        cycles=0;while(busy)begin tick();cycles=cycles+1;if(cycles>40)$fatal(1,"local cleanup");end
    endtask
    integer source_bytes=0,commits=0,acks=0;
    always @(posedge clk)if(!rst&&dut.core.nic.msg_accepted)case(dut.core.nic.msg_op)
        1:source_bytes=source_bytes+1;
        2:commits=commits+1;
        4:acks=acks+1;
        default:begin end
    endcase
    initial begin
        $readmemh("packet.hex",packet);$readmemh("maximum.hex",maximum);
        peer_reset_confirmed=0;
        repeat(3)tick();repeat(3)ht();@(negedge clk);rst=0;
        open_link(64'h300000001);
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h21,0,0);cpu(1,0,1,16'h78,0,0);cpu(1,0,2,16'h80,0,0);cpu(1,0,3,16'h7e,0,0);
        cpu(1,0,0,16'h61,0,0);cpu(1,0,7,16'h7f,0,0);
        cpu(1,0,0,16'h22,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,15,16'h1f,0,0);
        upload(1,1514,1);
        cycles=0;while(!h_rsp_valid)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"held seal");end
        @(negedge h_clk);hen=0;
        @(negedge clk);stop=1;launch_valid=1;launch_frame=1;launch_length=1514;#1;
        repeat(20)begin ck(!stopped&&!launch_ready&&launch_denied&&!busy,"destination drain alone cannot launch held result");tick();end
        @(negedge clk);launch_valid=0;hen=1;
        repeat(5)ht();ck(!dut.run_sync[1]&&dut.ack&&!h_drained&&!stopped,"falling ack waits for actual held host reply");
        reply(2,1,0,0,0);
        launch(1,1514);terminal(1,7);ck(irq&&commits==1&&acks==1&&source_bytes==1514,"actual max RX committed");
        for(j=0;j<1522;j=j+1)expected_ram[j<256?16'h3f00+j:16'h3800+j-256]=maximum[j];
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        // A stopped source's coherent recorded grant must exactly
        // match the current destination grant before local launch.
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);cpu(1,0,7,16'h7f,0,0);
        upload(2,60,0);
        for(i=0;i<3;i=i+1)begin
            @(negedge h_clk);h_lifetime=boot_lifetime^(i==0?64'h100000000:0);h_lease=lease_token^(i==1?64'h100000000:0);h_session=authorized_session^(i==2?64'h100000000:0);h_tags();
            @(negedge clk);stop=1;stopped_proof();@(negedge clk);launch_valid=1;launch_frame=2;launch_length=60;#1;
            ck(!launch_ready&&launch_denied&&!busy,"different high host stop grant cannot launch");tick();
            @(negedge clk);launch_valid=0;
            @(negedge h_clk);h_lifetime=boot_lifetime;h_lease=lease_token;h_session=authorized_session;h_tags();
            @(negedge clk);launch_valid=1;#1;ck(!launch_ready&&launch_denied,"later host value cannot rewrite recorded stop proof");tick();
            @(negedge clk);launch_valid=0;start_upload();
        end
        @(negedge h_clk);h_fence=1;
        @(negedge clk);stop=1;stopped_proof();@(negedge clk);launch_valid=1;#1;
        ck(!launch_ready&&launch_denied&&!busy,"matching but unhealthy host stop grant cannot launch");tick();
        @(negedge clk);launch_valid=0;@(negedge h_clk);h_fence=0;start_upload();
        offer(5,2,0,0,0,15);
        cycles=0;while(!h_rsp_valid)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"held status before source loss");end
        @(negedge h_clk);h_fence=1;ht();@(negedge h_clk);h_fence=0;#1;
        ck(h_quarantined&&!h_rsp_valid,"old host grant remains quarantined");
        @(negedge clk);stop=1;stopped_proof();@(negedge clk);launch_valid=1;#1;
        ck(!launch_ready&&launch_denied&&!busy,"quarantined grant cannot launch even after source revived");tick();
        @(negedge clk);launch_valid=0;transport_reset=1;tick();repeat(3)ht();
        @(negedge clk);transport_reset=0;lease_token=lease_token+1;
        open_link(64'h350000001);ck(commits==1&&acks==1&&!irq,"mismatched sealed frame discarded without NIC effect");
        // Stop during START waits for the rising acknowledgment, never
        // uses the initial low ack even when source clock is stopped.
        @(negedge h_clk);hen=0;
        @(negedge clk);stop=0;tick();@(negedge clk);stop=1;
        repeat(15)begin tick();ck(!stopped&&!launch_ready,"stop during START cannot use stale low proof");end
        hen=1;stopped_proof();
        // Precommit transport loss discards private stage plus actual
        // partial RX source, without resetting guest ring/SRAM.
        upload(1,60,0);launch(1,60);
        cycles=0;while(source_bytes<1520)begin tick();cycles=cycles+1;if(cycles>100)$fatal(1,"partial actual byte");end
        @(negedge clk);transport_reset=1;#1;ck(!active&&!h_rsp_valid&&!terminal_valid,"transport loss masks both domains");
        tick();cycles=0;while(!nic_drained)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"precommit RX drain");end
        ck(!irq&&commits==1&&acks==1,"precommit loss no PRX");
        repeat(3)ht();@(negedge clk);transport_reset=0;lease_token=lease_token+1;
        // A held old high peer proof is not fresh evidence.
        set_session(64'h400000001);stopped_proof();@(negedge clk);open_valid=1;#1;
        ck(!open_ready&&!active,"stale peer proof cannot reopen");
        tick();@(negedge clk);open_valid=0;open_link(64'h400000001);
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Real TX snapshot already owns a ticket. RX is committed while
        // TX pending; ordinary transport reset may not reset either owner.
        cpu(1,0,0,16'h26,0,0);
        cycles=0;while(!word_descriptor_valid)begin tick();cycles=cycles+1;if(cycles>500)$fatal(1,"actual TX snapshot");end
        ck(host_pending&&host_ticket==1,"actual TX ticket retained");
        upload(1,60,0);launch(1,60);
        cycles=0;while(!dut.core.nic.full.nic.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual RX write owner");end
        @(negedge clk);transport_reset=1;#1;
        ck(!active&&!terminal_valid&&!word_descriptor_valid&&!h_rsp_valid&&host_pending&&!nic_drained,"both actual owners retained, outputs masked");
        tick();ck(host_pending&&!nic_drained&&!host_abort_ready,"writer cannot be canceled by transport reset");
        cycles=0;while(!host_abort_ready)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual RX writer drain");end
        ck(host_pending&&!nic_drained&&irq,"RX PRX preserved, TX pending separately");
        @(negedge clk);host_abort_valid=1;host_abort_ticket=1;#1;ck(host_abort_accepted,"actual supervisor abort old TX");tick();@(negedge clk);host_abort_valid=0;
        cycles=0;while(!nic_drained)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual combined drain");end
        ck(!terminal_valid&&commits==2&&acks==1,"accepted old commit not replayed");
        repeat(3)ht();@(negedge clk);transport_reset=0;lease_token=lease_token+1;
        open_link(64'h500000001);
        for(j=0;j<68;j=j+1)expected_ram[16'h0600+j]=packet[j];
        cpu(0,0,7,0,0,9);ck(irq,"actual PRX + admin TXE after transport loss");
        cpu(1,0,7,8,0,0);ck(irq,"PRX independent of TXE");cpu(1,0,7,1,0,0);
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        upload(1,60,0);launch(1,60);terminal(1,7);
        for(j=0;j<68;j=j+1)expected_ram[16'h0700+j]=j==1?8'h48:packet[j];
        verify_ram();
        ck(commits==3&&acks==2&&source_bytes==1640,"fresh RX no repeated old action");
        $display("PASS actual stage CDC frontend ratio %0d:%0d checks %0d SRAM scans %0d source bytes %0d actual commits %0d ACKs %0d",H,D,checks,ram_scans,source_bytes,commits,acks);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
