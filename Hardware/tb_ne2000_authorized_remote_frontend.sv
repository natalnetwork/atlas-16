`timescale 1ns/1ps
module tb_ne2000_authorized_remote_frontend #(parameter H=5,D=7);
    logic clk=0,rst=1,req_valid=0,req_write=0,req_word=0,rsp_ready=0;
    logic [4:0] req_port=0;logic [15:0] req_wdata=0;
    wire req_ready,rsp_valid,rsp_error,irq;wire [15:0] rsp_rdata;
    logic d_local_fence=0,peer_reset_confirmed=1,d_grant_peer_confirmed=1,open_valid=0;
    logic h_external_fence=0,h_current_session_valid=1,h_grant_valid=0;
    logic [63:0] h_provisioned_lifetime=64'h100000004,d_provisioned_lifetime=64'h100000004,h_current_session=64'h300000001,h_grant_lifetime=64'h100000004,h_grant_expected_lease=0,h_grant_session=64'h300000001;
    wire h_grant_ready,h_authority_fault,h_lease_exhausted,h_request_authorized,h_reader_authorized,d_authorized,h_grant_drained,d_grant_drained,h_grant_rejected;
    wire [63:0] h_last_lease,h_last_attempt,d_last_seen;
    logic [63:0] open_session=0;
    wire [63:0] boot_lifetime,lease_token,authorized_session;
    wire open_ready,open_accepted,open_rejected,active,drained,busy;wire [63:0] active_session;

    logic host_abort_valid=0;logic [63:0] host_abort_ticket=0;
    wire host_pending,host_abort_ready,host_abort_accepted;wire [63:0] host_ticket;

    logic tx_stop=1,t_req_valid=0,t_req_ok=0,t_rsp_ready=0;
    logic [1:0] t_req_op=0;
    logic [8:0] t_req_index=0;
    logic [63:0] t_req_lifetime=0,t_req_lease=0,t_req_session=0,t_req_ticket=0;
    logic [63:0] t_rsp_lifetime=0,t_rsp_lease=0,t_rsp_session=0;
    wire t_req_ready,t_req_denied,t_rsp_valid,t_drained,td_drained,t_quarantined,t_fault,td_fault,tx_stopped;
    wire [1:0] t_rsp_op,t_rsp_status;
    wire [63:0] t_rsp_ticket,t_descriptor_ticket;
    wire [8:0] t_rsp_index;
    wire t_rsp_ok,t_descriptor_valid,t_word_fault,t_release_ready,t_complete_ready,t_word_last,word_drained;
    wire [10:0] t_descriptor_length;
    wire [31:0] t_word_data;
    wire [3:0] t_word_be;

    logic h_clk=0,hen=1,stop=1,transport_reset=0;
    wire [63:0] h_lifetime,h_lease,h_session;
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
    atlas_ne2000_authorized_remote_frontend dut(.*);
    always #D clk=~clk;
    always #H if(hen)h_clk=~h_clk;
    integer checks=0,i,cycles,frames=0;
    logic [7:0] packet[0:67],maximum[0:1521];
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



    task ht;@(posedge h_clk);#1;endtask
    task t_tags;
        t_req_lifetime=h_lifetime;t_req_lease=h_lease;t_req_session=h_session;
        t_rsp_lifetime=h_lifetime;t_rsp_lease=h_lease;t_rsp_session=h_session;
    endtask
    task h_tags;
        h_req_lifetime=h_lifetime;h_req_lease=h_lease;h_req_session=h_session;
        h_rsp_lifetime=h_lifetime;h_rsp_lease=h_lease;h_rsp_session=h_session;
    endtask
    task stopped_proof;
        cycles=0;while(!stopped)begin tick();cycles=cycles+1;if(cycles>300)$fatal(1,"stop proof timeout");end
        ck(h_drained&&d_drained,"round trip actual transport stop/drain");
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
        if(tx_stopped)ck(t_drained&&td_drained,"TX stop reflects actual two drains");
        if(control_stopped)ck(c_drained&&cd_drained,"control stop proof reflects true local drains");
        if(open_accepted)ck(control_stopped&&stopped&&nic_drained&&tx_stopped,"accepted open requires both drains");
        if(dut.core.rx.launch_valid&&dut.core.rx.launch_ready)launches=launches+1;
        if(dut.core.rx.staged.core.nic.msg_accepted)case(dut.core.rx.staged.core.nic.msg_op)
            1:source_bytes=source_bytes+1;
            2:commits=commits+1;
            4:acks=acks+1;
            default:begin end
        endcase
    end
    always @(posedge h_clk)if(!rst&&c_rsp_valid&&c_rsp_ready)control_replies=control_replies+1;
    task t_offer(input [1:0] op,input [63:0] ticket,input [8:0] idx,input bit ok);
        integer t;
        @(negedge h_clk);t_req_valid=1;t_req_op=op;t_req_ticket=ticket;t_req_index=idx;t_req_ok=ok;#1;
        t=0;while(!t_req_ready)begin ht();t=t+1;if(t>1000)$fatal(1,"host ready timeout");end
        ck(!t_req_denied,$sformatf("authorized local request op=%d ticket=%h hq=%b hf=%b gr=%h req=%h hr=%b denied=%b",op,ticket,t_quarantined,t_fault,h_session,t_req_session,t_req_ready,t_req_denied));ht();@(negedge h_clk);t_req_valid=0;
    endtask
    task t_wait_reply(input [1:0] status);
        integer t;
        t=0;while(!t_rsp_valid)begin ht();t=t+1;if(t>20000)$fatal(1,"host reply timeout op=%d ticket=%h idx=%d",t_req_op,t_req_ticket,t_req_index);end
        ck(t_rsp_status==status&&t_rsp_op==t_req_op&&t_rsp_ticket==t_req_ticket&&t_rsp_index==t_req_index&&t_rsp_ok==t_req_ok,"exact typed echoed transaction");
        if(status!=0)ck(!t_descriptor_valid&&t_descriptor_ticket==0&&t_descriptor_length==0&&!t_word_fault&&!t_release_ready&&!t_complete_ready&&t_word_data==0&&t_word_be==0&&!t_word_last,"failed response masks payload");
    endtask
    task t_consume;
        @(negedge h_clk);t_rsp_ready=1;ht();ck(!t_rsp_valid,"reply consumed once");@(negedge h_clk);t_rsp_ready=0;
    endtask
    task t_operation(input [1:0] op,input [63:0] ticket,input [8:0] idx,input bit ok,input [1:0] status);
        t_offer(op,ticket,idx,ok);t_wait_reply(status);t_consume();
    endtask
    task send_tx(input integer n);
        cpu(1,0,5,n&255,0,0);cpu(1,0,6,n>>8,0,0);cpu(1,0,0,16'h26,0,0);
    endtask
    task t_query_descriptor(input [63:0] ticket,input integer n);
        integer t;
        t=0;
        begin : wait_loop
            forever begin
                t_offer(3,0,0,0);t_wait_reply(0);
                if(t_descriptor_valid)begin
                    ck(t_descriptor_ticket==ticket&&t_descriptor_length==n&&!t_word_fault&&!t_release_ready&&!t_complete_ready,"actual immutable descriptor");t_consume();disable wait_loop;
                end
                t_consume();t=t+1;if(t>1000)$fatal(1,"descriptor timeout");
            end
        end
    endtask
    integer total_words=0,total_bytes=0,actual_bytes=0,releases=0,completions=0,word_takes=0,overlap_ticks=0,completion_wait=0;
    always @(posedge h_clk)if(!rst&&!h_drained&&!t_drained)overlap_ticks=overlap_ticks+1;
    always @(posedge clk)begin
        if(!rst&&dut.core.rx.staged.core.tx_req_accepted)case(dut.core.rx.staged.core.tx_req_op)
            0:actual_bytes=actual_bytes+1;
            1:releases=releases+1;
            2:completions=completions+1;
            default:ck(0,"unexpected actual TX request");
        endcase
        if(dut.core.word_ready&&dut.core.word_valid)word_takes=word_takes+1;
        if(dut.core.word_req_valid&&dut.core.word_req_op==2&&!dut.core.word_req_ready)completion_wait=completion_wait+1;
    end
    task tx_run;
        @(negedge clk);tx_stop=0;
        cycles=0;while(!t_req_ready)begin ht();cycles=cycles+1;if(cycles>500)$fatal(1,"TX run proof");end
    endtask
    task capture_words(input [63:0] ticket,input integer n);
        integer k,b;reg [31:0] want;reg [3:0] be;
        t_query_descriptor(ticket,n);
        t_operation(0,ticket^64'h100000000,0,0,1);
        for(k=0;k<(n+3)/4;k=k+1)begin
            t_offer(0,ticket,k,0);t_wait_reply(0);
            want=0;be=0;
            for(b=0;b<4;b=b+1)if(k*4+b<n)begin want[b*8+:8]=pattern(k*4+b);be[b]=1;total_bytes=total_bytes+1;end
            ck(t_word_data==want&&t_word_be==be&&t_word_last==(k==(n-1)/4),"actual remote TX word and residue");
            if(k==0)begin
                @(negedge h_clk);t_rsp_ready=1;t_rsp_session=h_session^64'h100000000;#1;
                ck(!t_rsp_valid&&t_word_data==0,"wrong remote reader masked");ht();
                @(negedge h_clk);t_rsp_ready=0;t_tags();#1;ck(t_rsp_valid&&t_word_data==want,"wrong reader did not consume");
            end
            t_consume();total_words=total_words+1;
        end
        t_operation(1,ticket,0,0,0);
    endtask
    task new_stop;
        @(negedge clk);stop=1;stopped_proof();
    endtask
    task control_run;
        @(negedge clk);control_stop=0;
        cycles=0;while(!c_req_ready)begin ht();cycles=cycles+1;if(cycles>200)$fatal(1,"control run proof timeout");end
    endtask

    // Explicitly observe internal actual request signals, not just the
    // external READY mask. A rogue launch on any lane is a defect even
    // if another downstream gate happens to decline it in this fixture.
    always @(posedge clk)if(!rst)begin
        ck(dut.core.peer_reset_confirmed===peer_reset_confirmed,"raw NIC peer proof unchanged");
        ck(dut.grant.d_peer_confirmed===d_grant_peer_confirmed,"independent grant peer proof unchanged");
    end
    always @(posedge h_clk)if(!rst)begin
        ck(dut.core.h_req_valid==(h_req_valid&&h_request_authorized),"stage actual ingress gate");
        ck(dut.core.c_req_valid==(c_req_valid&&h_request_authorized),"control actual ingress gate");
        ck(dut.core.t_req_valid==(t_req_valid&&h_request_authorized),"TX actual ingress gate");
    end
    task all_denied;
        @(negedge h_clk);h_req_valid=1;c_req_valid=1;t_req_valid=1;#1;
        ck(!h_req_ready&&!c_req_ready&&!t_req_ready&&h_req_denied&&c_req_denied&&t_req_denied,"all ordinary requests denied without committed admission");
        ht();@(negedge h_clk);h_req_valid=0;c_req_valid=0;t_req_valid=0;
    endtask
    task allocate(input [63:0] key,input [63:0] previous);
        @(negedge h_clk);h_external_fence=0;h_current_session=key;h_grant_session=key;h_grant_expected_lease=previous;
        repeat(5)ht();ck(h_grant_ready,"trusted allocator accepts exact previous lease");
        @(negedge h_clk);h_grant_valid=1;ht();@(negedge h_clk);h_grant_valid=0;
        repeat(4)ht();ck(h_last_lease==previous+1&&!h_authority_fault,"real monotonic allocator");
    endtask
    task source_revoke;
        @(negedge h_clk);h_external_fence=1;#1;ck(!h_reader_authorized&&!h_request_authorized,"source revoke masks reader immediately");
        repeat(5)ht();
    endtask
    task grant_open(input [63:0] key,input [63:0] lease);
        // Only genuine grant proof can complete handoff.
        @(negedge clk);d_grant_peer_confirmed=0;repeat(3)tick();
        @(negedge clk);d_grant_peer_confirmed=1;
        cycles=0;while(!h_request_authorized)begin ht();cycles=cycles+1;if(cycles>1000)$fatal(1,"grant admission timeout");end
        ck(d_authorized&&h_reader_authorized&&h_lease==lease&&lease_token==lease&&h_session==key&&authorized_session==key,"coherent grant given to actual NIC");
        @(negedge h_clk);h_tags();c_tags();t_tags();
        @(negedge clk);open_session=key;open_valid=0;repeat(3)tick();@(negedge clk);open_valid=1;
        repeat(10)begin #1;ck(!open_ready&&!active,"grant peer proof not interchangeable with NIC peer proof");tick();end
        @(negedge clk);open_valid=0;peer_reset_confirmed=0;repeat(2)tick();
        @(negedge clk);peer_reset_confirmed=1;open_valid=1;#1;
        ck(open_ready&&open_accepted&&!open_rejected,"true NIC peer proof and owner drain allow open");
        tick();ck(active&&active_session==key,"one actual NIC open");
        @(negedge clk);open_valid=0;
    endtask
    task wait_drain;
        cycles=0;while(!drained)begin tick();cycles=cycles+1;if(cycles>10000)$fatal(1,"aggregate drain timeout");end
        ck(nic_drained&&stopped&&control_stopped&&tx_stopped,"aggregate owner/lane drain");
    endtask
    initial begin
        $readmemh("packet.hex",packet);$readmemh("maximum.hex",maximum);
        repeat(5)tick();repeat(5)ht();@(negedge clk);rst=0;
        wait_drain();all_denied();allocate(64'h300000001,0);
        repeat(25)begin tick();ck(!d_authorized&&!h_request_authorized,"high grant peer at startup not fresh");end
        all_denied();grant_open(64'h300000001,1);
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,60,1);
        for(i=0;i<30;i=i+1)cpu(1,1,16,{pattern(2*i+1),pattern(2*i)},0,0);
        tx_run();send_tx(60);
        fork
            capture_words(1,60);
            upload(1,60,0);
        join
        ck(overlap_ticks>0,"real TX and stage traffic overlap");
        new_stop();control_run();c_offer(1,60);
        cycles=0;while(!c_rsp_valid)begin ht();cycles=cycles+1;if(cycles>10000)$fatal(1,"actual RX completion");end
        ck(c_rsp_status==0&&c_rsp_code==7&&host_pending&&host_ticket==1&&commits==1&&acks==1,"actual RX result and held TX ticket");
        t_offer(3,0,0,0);t_wait_reply(0);
        ck(t_rsp_valid&&c_rsp_valid,"two actual historical terminals held");
        @(negedge clk);d_local_fence=1;#1;ck(!d_authorized&&!active&&host_pending,"destination immediately fences but retains real TX owner");
        repeat(15)ht();ck(!h_request_authorized&&h_reader_authorized&&c_rsp_valid&&c_rsp_frame==1,"old reader persists without new admission");
        all_denied();ck(t_rsp_valid&&t_rsp_op==3,"old TX reader survives destination fence");
        c_reply(1,60,0,0,7,1);t_consume();
        ck(host_pending&&!nic_drained,"true owner independently blocks new grant");
        source_revoke();
        @(negedge clk);d_local_fence=0;stop=1;control_stop=1;tx_stop=1;
        allocate(64'h400000001,1);
        @(negedge clk);d_grant_peer_confirmed=0;repeat(3)tick();@(negedge clk);d_grant_peer_confirmed=1;
        repeat(30)begin tick();ck(!d_authorized&&!h_request_authorized&&!drained&&host_pending,"new grant waits for real old owner");end
        all_denied();
        @(negedge clk);host_abort_valid=1;host_abort_ticket=1;#1;ck(host_abort_accepted,"trusted explicit old TX cancel");tick();@(negedge clk);host_abort_valid=0;
        // Previous grant peer is fresh, but the independent NIC peer must still withdraw.
        grant_open(64'h400000001,2);
        cpu(0,0,7,0,0,16'h49);cpu(1,0,7,16'h49,0,0);
        // Shared transport reset with actual owner and host halted. No replay.
        tx_run();send_tx(60);t_query_descriptor(2,60);
        upload(1,60,0);new_stop();control_run();c_offer(1,60);
        cycles=0;while(!dut.core.rx.staged.core.nic.full.nic.nic.frame_owned)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual RX writer before transport reset");end
        @(negedge h_clk);hen=0;@(negedge clk);transport_reset=1;#1;
        ck(!active&&!d_authorized&&!h_reader_authorized&&host_pending,"transport reset preserves actual TX owner");
        repeat(5)tick();@(negedge clk);transport_reset=0;
        repeat(25)begin tick();ck(!d_authorized&&!active&&host_pending&&!drained,"stopped source cannot prove reset/drain");end
        cycles=0;while(!host_abort_ready)begin tick();cycles=cycles+1;if(cycles>10000)$fatal(1,"actual RX owner drain");end
        ck(irq&&commits==2&&acks==1,"retained actual RX write committed without fabricated ACK");
        hen=1;repeat(20)ht();ck(!h_request_authorized&&!h_reader_authorized&&h_last_lease==2&&h_last_attempt==2&&d_last_seen==2,"reset does not replay source grant");
        all_denied();source_revoke();
        @(negedge clk);host_abort_valid=1;host_abort_ticket=2;#1;ck(host_abort_accepted,"cancel retained owner after transport reset");tick();@(negedge clk);host_abort_valid=0;
        wait_drain();allocate(64'h500000001,2);
        repeat(20)begin tick();ck(!d_authorized&&!active,"reset requires new peer proof");end
        grant_open(64'h500000001,3);
        // Stale old request tuples cannot admit any of the three lanes.
        @(negedge clk);stop=0;control_stop=0;tx_stop=0;repeat(20)ht();
        @(negedge h_clk);h_req_lease=2;c_req_lease=2;t_req_lease=2;all_denied();
        @(negedge h_clk);h_tags();c_tags();t_tags();#1;
        ck(h_req_ready&&c_req_ready&&t_req_ready,"fresh tuple opens all three lanes");
        ck(!h_fault&&!c_fault&&!t_fault&&!h_authority_fault,"no transport fault");
        @(negedge clk);transport_reset=1;repeat(5)ht();
        ck(h_last_lease==3&&h_last_attempt==3&&d_last_seen==3,"live-clock transport reset preserves allocator and handoff floors");
        @(negedge clk);transport_reset=0;
        $display("PASS actual authorized remote NIC ratio %0d:%0d checks %0d commits %0d ACKs %0d actual TX bytes %0d overlap %0d allocated lease %0d",H,D,checks,commits,acks,actual_bytes,overlap_ticks,h_last_lease);$finish;
    end
    initial begin #10000000;$fatal(1,"timeout");end
endmodule
