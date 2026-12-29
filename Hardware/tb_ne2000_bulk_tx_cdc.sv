`timescale 1ns/1ps
module tb_ne2000_bulk_tx_cdc #(parameter integer H=5,D=7,FAULT_CASE=0);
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

    wire word_req_valid,word_req_ok,word_ready;
    wire [1:0] word_req_op;
    wire [8:0] word_req_index;
    wire [63:0] word_req_lifetime,word_req_lease,word_req_session,word_req_ticket;
    wire [63:0] word_rsp_lifetime,word_rsp_lease,word_rsp_session;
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
    always #D clk=~clk;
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



    logic h_clk=0,h_running=1,reset=1,h_stop=0,h_fence=0,h_authorized=1;
    logic [63:0] d_bad_life=0,d_bad_lease=0,d_bad_session=0;
    always #H if(h_running) h_clk=~h_clk;
    logic [63:0] h_lifetime=64'h100000004,h_lease=64'h200000005,h_session=64'h300000001;
    logic h_req_valid=0,h_req_ok=0,h_rsp_ready=0;
    logic [1:0] h_req_op=0;
    logic [8:0] h_req_index=0;
    logic [63:0] h_req_lifetime=64'h100000004,h_req_lease=64'h200000005,h_req_session=64'h300000001,h_req_ticket=0;
    logic [63:0] h_rsp_lifetime=64'h100000004,h_rsp_lease=64'h200000005,h_rsp_session=64'h300000001;
    wire h_req_ready,h_req_denied,h_rsp_valid,h_drained,d_drained,h_quarantined,h_fault,d_fault;
    wire [1:0] h_rsp_status,h_rsp_op;
    wire [63:0] h_rsp_ticket,h_descriptor_ticket;
    wire [8:0] h_rsp_index;
    wire h_rsp_ok,h_descriptor_valid,h_word_fault,h_release_ready,h_complete_ready,h_word_last;
    wire [10:0] h_descriptor_length;
    wire [31:0] h_word_data;
    wire [3:0] h_word_be;
    atlas_ne2000_bulk_tx_cdc bridge(
        .h_clk(h_clk),.d_clk(clk),.reset(reset),.h_stop(h_stop),
        .h_fence(h_fence),.h_authorized(h_authorized),.d_fence(ingress_fence||!active),.d_authorized(service_authorized),
        .h_lifetime(h_lifetime),.h_lease(h_lease),.h_session(h_session),
        .d_lifetime(boot_lifetime^d_bad_life),.d_lease(lease_token^d_bad_lease),.d_session(authorized_session^d_bad_session),
        .h_req_valid(h_req_valid),.h_req_op(h_req_op),.h_req_ticket(h_req_ticket),.h_req_index(h_req_index),.h_req_ok(h_req_ok),
        .h_req_lifetime(h_req_lifetime),.h_req_lease(h_req_lease),.h_req_session(h_req_session),
        .h_req_ready(h_req_ready),.h_req_denied(h_req_denied),.h_rsp_ready(h_rsp_ready),
        .h_rsp_lifetime(h_rsp_lifetime),.h_rsp_lease(h_rsp_lease),.h_rsp_session(h_rsp_session),
        .h_rsp_valid(h_rsp_valid),.h_rsp_status(h_rsp_status),.h_rsp_op(h_rsp_op),.h_rsp_ticket(h_rsp_ticket),
        .h_rsp_index(h_rsp_index),.h_rsp_ok(h_rsp_ok),.h_descriptor_valid(h_descriptor_valid),
        .h_descriptor_ticket(h_descriptor_ticket),.h_descriptor_length(h_descriptor_length),
        .h_word_fault(h_word_fault),.h_release_ready(h_release_ready),.h_complete_ready(h_complete_ready),
        .h_word_data(h_word_data),.h_word_be(h_word_be),.h_word_last(h_word_last),
        .h_drained(h_drained),.d_drained(d_drained),.h_quarantined(h_quarantined),.h_fault(h_fault),.d_fault(d_fault),
        .host_pending(host_pending),.host_ticket(host_ticket),
        .word_req_valid(word_req_valid),.word_req_op(word_req_op),.word_req_ok(word_req_ok),
        .word_req_index(word_req_index),.word_req_ticket(word_req_ticket),
        .word_req_lifetime(word_req_lifetime),.word_req_lease(word_req_lease),.word_req_session(word_req_session),
        .word_rsp_lifetime(word_rsp_lifetime),.word_rsp_lease(word_rsp_lease),.word_rsp_session(word_rsp_session),
        .word_req_ready(word_req_ready),.word_req_accepted(word_req_accepted),.word_req_rejected(word_req_rejected),
        .word_req_denied(word_req_denied),.word_ready(word_ready),.word_descriptor_valid(word_descriptor_valid),
        .word_descriptor_ticket(word_descriptor_ticket),.word_descriptor_length(word_descriptor_length),
        .word_valid(word_valid),.word_ticket(word_ticket),.word_index(word_index^(FAULT_CASE==1?9'h100:9'b0)),.word_data(word_data),.word_be(word_be),
        .word_last(word_last),.word_fault(word_fault),.word_release_ready(word_release_ready),.word_complete_ready(word_complete_ready)
    );
    integer total_words=0,total_bytes=0,actual_bytes=0,releases=0,completions=0,word_takes=0;
    always @(posedge clk)begin
        if(!rst&&tx_req_accepted)case(tx_req_op)
            0:actual_bytes=actual_bytes+1;
            1:releases=releases+1;
            2:completions=completions+1;
            default:ck(0,"unexpected actual guard offer");
        endcase
        if(word_ready&&word_valid)word_takes=word_takes+1;
    end
    task ht; @(posedge h_clk);#1;endtask
    task tags;
        h_req_lifetime=h_lifetime;h_rsp_lifetime=h_lifetime;
        h_req_lease=h_lease;h_rsp_lease=h_lease;
        h_req_session=h_session;h_rsp_session=h_session;
        stage_req_lifetime=boot_lifetime;stage_req_lease=lease_token;stage_req_session=authorized_session;
        stage_rsp_lifetime=boot_lifetime;stage_rsp_lease=lease_token;stage_rsp_session=authorized_session;
        launch_lifetime=boot_lifetime;launch_lease=lease_token;launch_session=authorized_session;
        terminal_lifetime=boot_lifetime;terminal_lease=lease_token;terminal_session=authorized_session;
    endtask
    task issue(input [1:0] op,input [63:0] ticket,input [8:0] idx,input bit ok);
        integer t;
        @(negedge h_clk);h_req_valid=1;h_req_op=op;h_req_ticket=ticket;h_req_index=idx;h_req_ok=ok;#1;
        t=0;while(!h_req_ready)begin ht();t=t+1;if(t>1000)$fatal(1,"host ready timeout");end
        ck(!h_req_denied,$sformatf("authorized local request op=%d ticket=%h hq=%b hf=%b gr=%h req=%h hr=%b denied=%b",op,ticket,h_quarantined,h_fault,h_session,h_req_session,h_req_ready,h_req_denied));ht();@(negedge h_clk);h_req_valid=0;
    endtask
    task wait_reply(input [1:0] status);
        integer t;
        t=0;while(!h_rsp_valid)begin ht();t=t+1;if(t>20000)$fatal(1,"host reply timeout op=%d ticket=%h idx=%d",h_req_op,h_req_ticket,h_req_index);end
        ck(h_rsp_status==status&&h_rsp_op==h_req_op&&h_rsp_ticket==h_req_ticket&&h_rsp_index==h_req_index&&h_rsp_ok==h_req_ok,"exact typed echoed transaction");
        if(status!=0)ck(!h_descriptor_valid&&h_descriptor_ticket==0&&h_descriptor_length==0&&!h_word_fault&&!h_release_ready&&!h_complete_ready&&h_word_data==0&&h_word_be==0&&!h_word_last,"failed response masks payload");
    endtask
    task consume;
        @(negedge h_clk);h_rsp_ready=1;ht();ck(!h_rsp_valid,"reply consumed once");@(negedge h_clk);h_rsp_ready=0;
    endtask
    task operation(input [1:0] op,input [63:0] ticket,input [8:0] idx,input bit ok,input [1:0] status);
        issue(op,ticket,idx,ok);wait_reply(status);consume();
    endtask
    task send_tx(input integer n);
        cpu(1,0,5,n&255,0,0);cpu(1,0,6,n>>8,0,0);cpu(1,0,0,16'h26,0,0);
    endtask
    task query_descriptor(input [63:0] ticket,input integer n);
        integer t;
        t=0;
        begin : wait_loop
            forever begin
                issue(3,0,0,0);wait_reply(0);
                if(h_descriptor_valid)begin
                    ck(h_descriptor_ticket==ticket&&h_descriptor_length==n&&!h_word_fault&&!h_release_ready&&!h_complete_ready,"actual immutable descriptor");consume();disable wait_loop;
                end
                consume();t=t+1;if(t>1000)$fatal(1,"descriptor timeout");
            end
        end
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
    always @(posedge clk) if(word_req_valid&&word_req_op==2&&!word_req_ready)completion_wait=completion_wait+1;
    task capture(input [63:0] ticket,input integer n,input bit success);
        integer k,b;reg [31:0] want;reg [3:0] be;
        query_descriptor(ticket,n);
        operation(0,ticket^64'h100000000,0,0,1);
        operation(0,ticket,1,0,1);
        operation(2,ticket,0,1,1);
        operation(3,1,0,0,1);
        for(k=0;k<(n+3)/4;k=k+1)begin
            issue(0,ticket,k,0);wait_reply(0);
            want=0;be=0;
            for(b=0;b<4;b=b+1)if(k*4+b<n)begin want[b*8+:8]=pattern(k*4+b);be[b]=1;total_bytes=total_bytes+1;end
            ck(h_word_data==want&&h_word_be==be&&h_word_last==(k==(n-1)/4),"exact actual immutable packed word");
            if(k==0)begin
                for(b=0;b<3;b=b+1)begin
                    @(negedge h_clk);h_rsp_ready=1;
                    h_rsp_lifetime=h_lifetime^(b==0?64'h100000000:0);h_rsp_lease=h_lease^(b==1?64'h100000000:0);h_rsp_session=h_session^(b==2?64'h100000000:0);
                    #1;ck(!h_rsp_valid&&h_word_data==0&&h_word_be==0&&h_rsp_ticket==0,"wrong remote reader cannot consume");ht();
                end
                @(negedge h_clk);h_rsp_ready=0;tags();#1;
                ck(h_rsp_valid&&h_word_data==want,"held reply preserved");
            end
            consume();total_words=total_words+1;
        end
        issue(3,0,0,0);wait_reply(0);ck(h_release_ready&&!h_complete_ready&&h_descriptor_valid,"actual release readiness");consume();
        if(ticket==12)begin
            issue(1,ticket,0,0);
            cycles=0;while(releases!=7)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"real release edge");end
            @(negedge clk);ingress_fence=1;
            wait_reply(0);consume();both_drained();ck(host_pending&&completions==6,"historical release result is real but not completion");
            revoke_cancel(ticket);fresh_grant(64'h300000007);
        end else begin
        operation(1,ticket,0,0,0);
        issue(3,0,0,0);wait_reply(0);ck(!h_release_ready&&h_complete_ready&&!h_descriptor_valid&&host_pending,"actual completion readiness");consume();
        if(ticket==11)concurrent_rx();
        if(ticket==13)begin
            issue(2,ticket,0,success);
            cycles=0;while(completions!=7)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"real complete edge");end
            @(negedge clk);ingress_fence=1;
            wait_reply(0);
            @(negedge h_clk);h_running=0;
            repeat(20)tick();ck(h_rsp_valid&&!h_drained&&d_drained&&!host_pending,"stopped host retains genuine historical completion reply");
            h_running=1;consume();both_drained();
        end else operation(2,ticket,0,success,0);
        ck(!host_pending&&word_drained,"real owner completed");
        if(ticket==11)begin
            cycles=0;while(!terminal_valid)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"RX terminal");end
            ck(terminal_frame==1&&terminal_code==7&&!terminal_local_error&&completion_wait>0,"actual RX writer delayed true TX completion");
            @(negedge clk);terminal_ready=1;tick();@(negedge clk);terminal_ready=0;
            for(j=0;j<68;j=j+1)expected_ram[16'h0600+j]=packet[j];
            cpu(0,0,7,0,0,3);ck(irq,"independent actual RX and TX guest status");
            cpu(1,0,7,1,0,0);ck(irq,"PTX after PRX W1C");cpu(1,0,7,2,0,0);
        end else begin
            cpu(0,0,7,0,0,success?2:8);ck(irq,"actual completion status");cpu(1,0,7,success?2:8,0,0);
        end
        end
    endtask
    task revoke_cancel(input [63:0] ticket);
        @(negedge clk);ingress_fence=1;tick();
        ck(host_pending&&host_ticket==ticket,"actual ticket survives fence");
        cycles=0;while(!host_abort_ready)begin tick();cycles=cycles+1;if(cycles>200)$fatal(1,"admin drain");end
        @(negedge clk);host_abort_valid=1;host_abort_ticket=ticket;#1;ck(host_abort_accepted,"actual admin cancel");tick();
        @(negedge clk);host_abort_valid=0;cycles=0;while(!drained)begin tick();cycles=cycles+1;if(cycles>200)$fatal(1,"old drain");end
        cpu(0,0,7,0,0,8);cpu(1,0,7,8,0,0);
    endtask
    task fresh_grant(input [63:0] key);
        @(negedge clk);peer_reset_confirmed=0;lease_token=lease_token+1;ingress_fence=0;tick();
        @(negedge clk);peer_reset_confirmed=1;
        open_link(key);
        @(negedge h_clk);h_session=key;h_lease=lease_token;h_fence=0;tags();ht();ht();
        ck(!h_quarantined,"fresh independent grant releases old quarantine");
    endtask
    task both_drained;
        integer t;
        t=0;while(!h_drained||!d_drained)begin ht();t=t+1;if(t>1000)$fatal(1,"transport drain timeout");end
    endtask
    initial begin
        $readmemh("packet.hex",packet);
        repeat(4)ht();repeat(4)tick();@(negedge clk);rst=0;reset=0;
        open_link(h_session);tags();
        configure(8'h40,60);cpu(1,0,15,16'h1f,0,0);
        descriptor(16'h4000,16'h4000,1);
        for(i=0;i<16384;i=i+1)expected_ram[i]=pattern(i);
        for(i=0;i<8192;i=i+1)cpu(1,1,16,{expected_ram[2*i+1],expected_ram[2*i]},0,0);
        cpu(1,0,7,16'h7f,0,0);
        // No descriptor is an observation, not an accepted TX command.
        issue(3,0,0,0);wait_reply(0);ck(!h_descriptor_valid&&h_word_be==0,"empty descriptor");consume();
        send_tx(60);
        if(FAULT_CASE)begin
            query_descriptor(1,60);issue(0,1,0,0);
            if(FAULT_CASE==1)begin
                wait_reply(3);ck(d_fault&&word_valid&&!word_ready&&word_takes==0&&actual_bytes==4,"malformed actual word retained untouched");
                consume();both_drained();ck(h_quarantined,"bad word causes quarantine");
            end else begin
                cycles=0;while(!h_fault)begin ht();ck(!h_rsp_valid&&h_word_data==0,"bad echo never visible");cycles=cycles+1;if(cycles>1000)$fatal(1,"bad echo did not fault");end
                both_drained();ck(word_takes==1&&host_pending,"only actual historical word consumed");
                @(negedge h_clk);h_req_valid=1;#1;ck(h_req_denied&&!h_req_ready,"sticky bad echo blocks source");ht();@(negedge h_clk);h_req_valid=0;
            end
            ck(host_pending&&releases==0&&completions==0,"protocol fault did not retire actual ticket");
            revoke_cancel(1);verify_ram();
            $display("PASS malformed actual TX CDC fixture %0d: %0d checks, %0d SRAM scans",FAULT_CASE,checks,ram_scans);$finish;
        end
        capture(1,60,1);
        send_tx(61);capture(2,61,1);
        send_tx(63);capture(3,63,0);
        send_tx(1514);capture(4,1514,1);
        ck(total_words==426&&total_bytes==1698&&actual_bytes==1698&&word_takes==426&&releases==4&&completions==4,"exact real word and terminal event totals");
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        send_tx(60);query_descriptor(5,60);
        // Stale high bits in every independent source field.
        for(j=0;j<3;j=j+1)begin
            @(negedge h_clk);h_req_lifetime=h_lifetime^(j==0?64'h100000000:0);
            h_req_lease=h_lease^(j==1?64'h100000000:0);h_req_session=h_session^(j==2?64'h100000000:0);
            h_req_valid=1;#1;ck(h_req_denied&&!h_req_ready,"stale source denied");ht();
            @(negedge h_clk);h_req_valid=0;tags();
        end
        for(j=0;j<3;j=j+1)begin
            @(negedge clk);d_bad_life=j==0?64'h100000000:0;d_bad_lease=j==1?64'h100000000:0;d_bad_session=j==2?64'h100000000:0;
            operation(0,5,0,0,2);
            ck(host_pending&&actual_bytes==1698,"destination mismatched tag had no actual effect");
        end
        @(negedge clk);d_bad_life=0;d_bad_lease=0;d_bad_session=0;
        // Destination stale grant yields no accept.
        @(negedge clk);ingress_fence=1;
        operation(0,5,0,0,2);
        @(negedge clk);ingress_fence=0;
        ck(host_pending&&completions==4,"revocation did not complete old owner");
        revoke_cancel(5);fresh_grant(64'h300000002);
        // Actual word is accepted, then destination revokes before take.
        send_tx(60);query_descriptor(6,60);issue(0,6,0,0);
        cycles=0;while(!word_valid)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"actual word not held");end
        @(negedge clk);ingress_fence=1;#1;ck(!word_ready&&!word_valid&&host_pending,"revoked held word not consumed");
        wait_reply(3);consume();both_drained();ck(h_quarantined,"accepted request uncertainty quarantines old grant");
        ck(word_takes==426&&actual_bytes==1702,"no take of revoked word");
        revoke_cancel(6);fresh_grant(64'h300000003);
        // Loss after actual take but before the bundled response launch.
        send_tx(60);query_descriptor(7,60);issue(0,7,0,0);
        cycles=0;while(word_takes!=427)begin tick();cycles=cycles+1;if(cycles>1000)$fatal(1,"word take timeout");end
        @(negedge clk);ingress_fence=1;
        wait_reply(3);consume();both_drained();ck(h_quarantined,"lost staged data masked and quarantined");
        revoke_cancel(7);fresh_grant(64'h300000004);
        // Source loses authority while actual word reply is held;
        // it must never replay even after same source grant reappears.
        send_tx(60);query_descriptor(8,60);issue(0,8,0,0);wait_reply(0);
        @(negedge h_clk);h_fence=1;h_rsp_ready=1;#1;ck(!h_rsp_valid&&h_word_data==0,"source loss masks held word");
        ht();@(negedge h_clk);h_fence=0;h_rsp_ready=0;both_drained();
        ck(h_quarantined&&!h_rsp_valid&&host_pending&&word_takes==428,"source loss no replay no implicit complete");
        @(negedge h_clk);h_req_valid=1;#1;ck(h_req_denied&&!h_req_ready,"same old grant cannot read");ht();@(negedge h_clk);h_req_valid=0;
        revoke_cancel(8);fresh_grant(64'h300000005);
        // STOP transport and board-side common reset do not complete
        // actual TX. Fence actual owner explicitly before reset release.
        send_tx(60);query_descriptor(9,60);
        @(negedge h_clk);h_stop=1;h_req_valid=1;#1;ck(!h_req_ready,"stop blocks request");ht();@(negedge h_clk);h_req_valid=0;h_stop=0;
        issue(0,9,0,0);wait_reply(0);
        @(negedge h_clk);reset=1;#1;ck(!h_rsp_valid&&!h_req_ready&&host_pending,"common transport reset is not actual TX reset");
        repeat(5)tick();revoke_cancel(9);
        @(negedge h_clk);reset=0;fresh_grant(64'h300000006);
        send_tx(60);capture(10,60,1);
        ck(actual_bytes==1774&&word_takes==444&&releases==5&&completions==5,"exact post-cancel actual counters");
        verify_ram();cpu(1,0,7,16'h7f,0,0);
        send_tx(60);capture(11,60,1);
        verify_ram();
        ck(actual_bytes==1834&&word_takes==459&&releases==6&&completions==6,"concurrent real final counts");
        cpu(1,0,7,16'h7f,0,0);
        send_tx(60);capture(12,60,1);
        send_tx(60);capture(13,60,1);
        ck(actual_bytes==1954&&word_takes==489&&releases==8&&completions==7,"historic release/completion counts");
        verify_ram();
        $display("PASS actual TX CDC %0d checks, %0d SRAM scans, %0d words, %0d bytes, %0d releases/%0d completions; actual RX writer wait %0d",checks,ram_scans,total_words,total_bytes,releases,completions,completion_wait);$finish;
    end
    initial begin #200000000;$fatal(1,"timeout");end
endmodule
