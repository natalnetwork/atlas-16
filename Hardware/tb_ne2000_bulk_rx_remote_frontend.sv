`timescale 1ns/1ps
module tb_ne2000_bulk_rx_remote_frontend #(parameter H=5,D=7);
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;wire [15:0] rsp_rdata;
    logic ingress_fence=0,service_authorized=1,peer_reset_confirmed=1,open_valid=0;
    logic [63:0] open_session=0,boot_lifetime=64'h100000004,lease_token=64'h200000005,authorized_session=0;
    wire open_ready,open_accepted,open_rejected,active,drained,busy;wire [63:0] active_session;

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

    logic h_clk=0,hen=1,stop=1,transport_reset=0;
    logic h_fence=0,h_authorized=1;
    logic [63:0] h_lifetime=64'h100000004,h_lease=64'h200000005,h_session=0;
    logic h_req_valid=0,h_rsp_ready=0;
    logic [2:0] h_req_op=0;
    logic [63:0] h_req_frame=0,h_req_lifetime=0,h_req_lease=0,h_req_session=0;
    logic [10:0] h_req_length=0;logic [8:0] h_req_index=0;logic [31:0] h_req_data=0;logic [3:0] h_req_be=15;
    logic [63:0] h_rsp_lifetime=0,h_rsp_lease=0,h_rsp_session=0;
    wire h_req_ready,h_req_denied,h_rsp_valid,h_drained,d_drained,h_quarantined,h_fault,stopped,nic_drained;
    wire [2:0] h_rsp_op;wire [63:0] h_rsp_frame;wire [8:0] h_rsp_index;wire [1:0] h_rsp_status;wire [31:0] h_rsp_data;


    logic control_stop=1;
    logic c_req_valid=0,c_rsp_ready=0;
    logic [63:0] c_req_frame=0,c_req_lifetime=0,c_req_lease=0,c_req_session=0;
    logic [10:0] c_req_length=0;
    logic [63:0] c_rsp_lifetime=0,c_rsp_lease=0,c_rsp_session=0;
    wire c_req_ready,c_req_denied,c_rsp_valid,c_drained,cd_drained,c_quarantined,c_fault,cd_fault,control_stopped;
    wire [63:0] c_rsp_frame;wire [10:0] c_rsp_length;
    wire [1:0] c_rsp_status,c_rsp_transport;wire c_rsp_local_error;wire [3:0] c_rsp_code;
    atlas_ne2000_bulk_rx_remote_frontend dut(.external_tx_drained(1'b0),.*);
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
        word_req_lifetime=boot_lifetime;word_req_lease=lease_token;word_req_session=authorized_session;
        word_rsp_lifetime=boot_lifetime;word_rsp_lease=lease_token;word_rsp_session=authorized_session;
    endtask
    task h_tags;
        h_req_lifetime=h_lifetime;h_req_lease=h_lease;h_req_session=h_session;
        h_rsp_lifetime=h_lifetime;h_rsp_lease=h_lease;h_rsp_session=h_session;
    endtask
    task set_session(input [63:0] key);
        @(negedge clk);authorized_session=key;open_session=key;d_tags();
        @(negedge h_clk);h_session=key;h_lifetime=boot_lifetime;h_lease=lease_token;h_tags();c_tags();
    endtask
    task stopped_proof;
        cycles=0;while(!stopped)begin tick();cycles=cycles+1;if(cycles>300)$fatal(1,"stop proof timeout");end
        ck(h_drained&&d_drained,"round trip actual transport stop/drain");
    endtask
    task open_link(input [63:0] key);
        @(negedge clk);stop=1;open_valid=0;peer_reset_confirmed=0;
        set_session(key);stopped_proof();cycles=0;
        while(!drained)begin tick();cycles=cycles+1;if(cycles>15000)$fatal(1,"actual owner and both lanes drain");end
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

    task c_tags;
        c_req_lifetime=h_lifetime;c_req_lease=h_lease;c_req_session=h_session;
        c_rsp_lifetime=h_lifetime;c_rsp_lease=h_lease;c_rsp_session=h_session;
    endtask
    task c_drain;
        cycles=0;while(!c_drained||!cd_drained)begin ht();cycles=cycles+1;if(cycles>400)$fatal(1,"control drain timeout");end
    endtask
    task c_offer(input [63:0] id,input [10:0] len);
        @(negedge h_clk);c_req_valid=1;c_req_frame=id;c_req_length=len;#1;
        cycles=0;while(!c_req_ready)begin ck(!c_req_denied,"authorized control offer");ht();cycles=cycles+1;if(cycles>200)$fatal(1,"control offer timeout");end
        ck(!c_req_denied,"actual source offer");ht();@(negedge h_clk);c_req_valid=0;c_req_frame=64'hdeadbeef;c_req_length=0;
    endtask
    task c_reply(input [63:0] id,input [10:0] len,input [1:0] status,input bit localerr,input [3:0] code,input bit reader_test);
        cycles=0;while(!c_rsp_valid)begin ht();cycles=cycles+1;if(cycles>100000)$fatal(1,"control terminal timeout");end
        ck(c_rsp_frame==id&&c_rsp_length==len&&c_rsp_status==status&&c_rsp_local_error==localerr&&c_rsp_code==code&&c_rsp_transport==0,
           $sformatf("exact control response actual=%d/%b/%d intended=%d/%b/%d",c_rsp_status,c_rsp_local_error,c_rsp_code,status,localerr,code));
        if(reader_test)begin
            @(negedge h_clk);c_rsp_ready=1;c_rsp_lifetime=h_lifetime^64'h100000000;#1;
            ck(!c_rsp_valid&&c_rsp_frame==0&&c_rsp_code==0,"wrong lifetime reader hidden");ht();
            @(negedge h_clk);c_rsp_lifetime=h_lifetime;c_rsp_lease=h_lease^64'h100000000;#1;
            ck(!c_rsp_valid&&c_rsp_code==0,"wrong lease reader hidden");ht();
            @(negedge h_clk);c_rsp_lease=h_lease;c_rsp_session=h_session^64'h100000000;#1;
            ck(!c_rsp_valid&&c_rsp_code==0,"wrong session reader hidden");ht();
            @(negedge h_clk);c_rsp_session=h_session;c_rsp_ready=0;#1;
            ck(c_rsp_valid&&c_rsp_frame==id&&c_rsp_code==code,"old readers did not consume");
            c_req_valid=1;#1;ck(!c_req_ready,"held reply blocks another launch");ht();@(negedge h_clk);c_req_valid=0;
        end
        @(negedge h_clk);c_rsp_ready=1;ht();@(negedge h_clk);c_rsp_ready=0;c_drain();
    endtask

    integer source_bytes=0,commits=0,acks=0,launches=0,control_replies=0;
    always @(posedge clk)if(!rst)begin
        if(control_stopped)ck(c_drained&&cd_drained,"control stop proof reflects true local drains");
        if(open_accepted)ck(control_stopped&&stopped&&nic_drained,"accepted open requires both drains");
        if(dut.launch_valid&&dut.launch_ready)launches=launches+1;
        if(dut.staged.core.nic.msg_accepted)case(dut.staged.core.nic.msg_op)
            1:source_bytes=source_bytes+1;
            2:commits=commits+1;
            4:acks=acks+1;
            default:begin end
        endcase
    end
    always @(posedge h_clk)if(!rst&&c_rsp_valid&&c_rsp_ready)control_replies=control_replies+1;
    task new_stop;
        @(negedge clk);stop=1;stopped_proof();
    endtask
    task control_run;
        @(negedge clk);control_stop=0;
        cycles=0;while(!c_req_ready)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"control run proof timeout");end
    endtask
    task ctrl_stopped_proof;
        cycles=0;while(!control_stopped)begin tick();cycles=cycles+1;if(cycles>500)$fatal(1,"control stop timeout");end
        ck(c_drained&&cd_drained,"both actual operation drains");
    endtask
    task configure_max;
        cpu(1,0,0,16'h21,0,0);cpu(1,0,1,16'h78,0,0);cpu(1,0,2,16'h80,0,0);cpu(1,0,3,16'h7e,0,0);
        cpu(1,0,0,16'h61,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,0,16'h22,0,0);
        cpu(1,0,7,16'h7f,0,0);cpu(1,0,15,16'h1f,0,0);
    endtask
    task prepare_new_local(input [63:0] key);
        @(negedge clk);ingress_fence=0;lease_token=lease_token+1;authorized_session=key;open_session=key;d_tags();
        peer_reset_confirmed=0;open_valid=0;repeat(3)tick();
        @(negedge clk);peer_reset_confirmed=1;open_valid=1;#1;
    endtask
    task finish_new_open;
        cycles=0;while(!open_ready&&!active)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"fresh open proof timeout");end
        if(!active)begin ck(open_accepted&&!open_rejected&&control_stopped&&stopped&&nic_drained,"fresh session needs both drained lanes and real NIC proof");tick();end
        ck(active&&active_session==authorized_session,"fresh actual session active");
        @(negedge clk);open_valid=0;
        @(negedge h_clk);h_session=authorized_session;h_lease=lease_token;h_lifetime=boot_lifetime;h_tags();c_tags();
    endtask
    initial begin
        $readmemh("packet.hex",packet);$readmemh("maximum.hex",maximum);
        peer_reset_confirmed=0;
        repeat(3)tick();repeat(3)ht();@(negedge clk);rst=0;
        open_link(64'h300000001);c_tags();ctrl_stopped_proof();
        // Stop operation lane during START, without stopping stage or NIC.
        @(negedge h_clk);hen=0;
        @(negedge clk);control_stop=0;tick();@(negedge clk);control_stop=1;
        repeat(15)begin tick();ck(!control_stopped&&active,"operation START must wait rising ack even with host halted");end
        hen=1;ctrl_stopped_proof();ck(active,"normal control stop not revoke");
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);configure_max();
        // Stage lane runs independently even while control lane stopped.
        upload(1,1514,1);
        @(negedge h_clk);c_req_valid=1;#1;ck(!c_req_ready&&!c_req_denied,"stopped operation admission while stage runs");ht();
        @(negedge h_clk);c_req_valid=0;control_run();
        c_offer(1,1514);c_reply(1,1514,2,0,0,1);ck(launches==0,"separate operation lane still requires stage stop proof");
        reply(2,1,0,0,0);new_stop();c_offer(1,1514);
        cycles=0;while(!c_rsp_valid)begin ht();cycles=cycles+1;if(cycles>100000)$fatal(1,"held actual terminal");end
        ck(c_rsp_status==0&&c_rsp_code==7&&launches==1&&commits==1&&acks==1&&irq,"actual max RX result held at source");
        // Normal operation stop cannot drop a held terminal or revoke
        // the actual session. A distinct actual TX ticket is also live.
        cpu(1,0,0,16'h26,0,0);
        cycles=0;while(!word_descriptor_valid)begin tick();cycles=cycles+1;if(cycles>500)$fatal(1,"actual TX owner");end
        ck(host_pending&&host_ticket==1,"independent actual TX owner while control reply held");
        @(negedge clk);control_stop=1;repeat(10)ht();
        ck(!dut.c_run_sync[1]&&dut.c_ack&&!control_stopped&&c_rsp_valid&&active,"normal control stop preserves held actual reply");
        // Source clock halted with unread terminal; exact local admin
        // cancellation retires TX but the operation lane alone remains.
        @(negedge h_clk);hen=0;
        @(negedge clk);ingress_fence=1;#1;ck(!active&&!word_descriptor_valid&&host_pending,"old TX remains owned");tick();
        cycles=0;while(!host_abort_ready)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"old TX drain");end
        ck(!nic_drained&&!control_stopped,"real TX independently blocks open");
        @(negedge clk);host_abort_valid=1;host_abort_ticket=1;#1;ck(host_abort_accepted,"actual local admin TX cancel");tick();@(negedge clk);host_abort_valid=0;
        cycles=0;while(!nic_drained)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"real NIC cleanup");end
        ck(stopped&&nic_drained&&!control_stopped&&!drained,"old reply alone blocks aggregate drain");
        // Keep prior high peer proof: draining the control lane must
        // not masquerade as an actual peer proof withdrawal.
        @(negedge clk);ingress_fence=0;lease_token=lease_token+1;authorized_session=64'h400000001;open_session=authorized_session;d_tags();
        open_valid=0;repeat(3)tick();@(negedge clk);open_valid=1;#1;
        repeat(20)begin ck(!open_ready&&!active&&!control_stopped&&nic_drained,"fresh session blocked by old held operation reply");tick();end
        hen=1;repeat(8)ht();ck(!control_stopped&&c_rsp_valid&&c_rsp_code==7,"historic actual result still readable in old source grant");
        c_reply(1,1514,0,0,7,1);
        ctrl_stopped_proof();repeat(3)tick();ck(!open_ready&&!active,"drain cannot synthesize fresh peer proof");
        @(negedge clk);peer_reset_confirmed=0;tick();@(negedge clk);peer_reset_confirmed=1;#1;
        finish_new_open();
        for(j=0;j<1522;j=j+1)expected_ram[j<256?16'h3f00+j:16'h3800+j-256]=maximum[j];
        cpu(0,0,7,0,0,9);ck(irq,"PRX and independent old TXE survive");
        cpu(1,0,7,8,0,0);ck(irq,"PRX survives TXE W1C");cpu(1,0,7,1,0,0);
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);cpu(1,0,7,16'h7f,0,0);
        // Destination fence after accepted actual write, no actual ACK.
        upload(1,60,0);new_stop();control_run();c_offer(1,60);
        cycles=0;while(!dut.staged.core.nic.full.nic.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"writer before revoke");end
        @(negedge clk);ingress_fence=1;tick();cycles=0;
        while(!c_rsp_valid)begin ht();cycles=cycles+1;if(cycles>3000)$fatal(1,"actual accepted loss result");end
        ck(c_rsp_status==3&&c_rsp_code==0&&control_replies==2,"accepted loss before actual terminal");
        cycles=0;while(!nic_drained)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual RX drain");end
        ck(irq&&!control_stopped&&commits==2&&acks==1,"actual PRX retained, operation reply still blocks");
        prepare_new_local(64'h500000001);
        repeat(10)begin ck(!open_ready&&!active,"pending old status3 blocks new session");tick();end
        c_reply(1,60,3,0,0,0);ck(c_quarantined,"old lost grant quarantined");
        finish_new_open();
        for(j=0;j<68;j=j+1)expected_ram[16'h0600+j]=packet[j];
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        // Coordinated transport loss resets both lane mailboxes but not
        // the actual NIC writer. Host clock still halted prevents proof.
        upload(1,60,0);new_stop();control_run();c_offer(1,60);
        cycles=0;while(!dut.staged.core.nic.full.nic.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual owner before reset");end
        @(negedge h_clk);hen=0;@(negedge clk);transport_reset=1;#1;ck(!active&&!c_rsp_valid&&!h_rsp_valid,"coordinated lane reset mask");
        tick();cycles=0;while(!nic_drained)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual owner survives reset");end
        ck(irq&&commits==3&&acks==1,"actual PRX preserved, no fake ACK");
        @(negedge clk);transport_reset=0;prepare_new_local(64'h600000001);
        repeat(20)begin tick();ck(!active&&!open_ready&&!control_stopped,"host reset-release proof missing");end
        hen=1;finish_new_open();
        for(j=0;j<68;j=j+1)expected_ram[16'h0700+j]=j==1?8'h48:packet[j];
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        upload(1,60,0);new_stop();control_run();c_offer(1,60);
        c_reply(1,60,0,0,7,0);ck(irq,"fresh actual result");
        for(j=0;j<68;j=j+1)expected_ram[16'h0800+j]=j==1?8'h49:packet[j];
        verify_ram();ck(launches==4&&commits==4&&acks==2&&source_bytes==1694&&control_replies==4,"no lost launch replay");
        $display("PASS actual remote RX frontend ratio %0d:%0d checks %0d SRAM scans %0d accepted bytes %0d launches %0d commits %0d ACKs %0d visible replies %0d",H,D,checks,ram_scans,source_bytes,launches,commits,acks,control_replies);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
