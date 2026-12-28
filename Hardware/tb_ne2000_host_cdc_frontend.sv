`timescale 1ns/1ps
// Actual five-lane NIC under independent clocks, with stop/loss fencing.
module tb_ne2000_host_cdc_frontend;
logic clk=0,h_clk=0,rst=1,quiesce=0,peer_reset_confirmed=0,open_valid=0;
logic stop=1,transport_reset=0;
wire stopped,h_drained,nic_drained;
integer h_half=7;
logic h_clock_on=1;
logic [63:0] open_session=0;
wire active,open_ready,open_accepted,open_rejected,drained;
wire [63:0] active_session;
logic h_req_valid=0,h_rsp_ready=0;
wire h_req_ready,h_rsp_valid,h_rsp_accepted,host_fault;
logic [2:0] h_req_lane=0;
logic [63:0] h_req_session=0,h_req_token=0;
logic [3:0] h_req_op=0;
logic [15:0] h_req_index=0;
logic [31:0] h_req_data=0;
wire [2:0] h_rsp_lane;
wire [63:0] h_rsp_session,h_rsp_token;
wire [3:0] h_rsp_op;
wire [15:0] h_rsp_index;
wire [31:0] h_rsp_data;
wire [1:0] h_rsp_result;
logic host_abort_valid=0;
logic [63:0] host_abort_ticket=0;
wire host_pending,host_abort_ready,host_abort_accepted;
wire [63:0] host_ticket;
logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
logic [4:0] req_port=0;
logic [15:0] req_wdata=0;
wire req_ready,rsp_valid,rsp_error,irq;
wire [15:0] rsp_rdata;
atlas_ne2000_host_cdc_frontend #(.SOURCE_IDLE_CYCLES(2048)) dut(.*);
always #5 clk=~clk;
always begin #(h_half); if(h_clock_on)h_clk=~h_clk;end
integer checks=0,ops=0,txbytes=0,rxframes=0,queries=0,scans=0;
logic [63:0] sid,tok[0:4];
logic [7:0] packet[0:67],ram_expected[0:16383];
localparam [63:0] SEQ=64'h1234567800000001;
task ck(input logic good,input string msg);
    checks++;if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
endtask
task tick; @(posedge clk); #1; endtask
task htick; @(posedge h_clk); #1; endtask
task wait_stopped;
    int n;n=0;
    while(!stopped)begin tick();n++;if(n>500)$fatal(1,"check %0d: stop timeout",checks);end
endtask
task wait_host_ready;
    int n;n=0;
    while(!h_req_ready)begin htick();n++;if(n>100)$fatal(1,"check %0d: host ready timeout",checks);end
endtask
task transport_loss(input bit keep_open);
    // Must revoke the actual session; mailbox reset alone never resets NIC ticket.
    @(negedge clk);transport_reset=1;#1;
    ck(!active&&!h_req_ready&&!h_rsp_valid&&!open_ready,"loss mask");
    repeat(4)tick();
    @(negedge clk);transport_reset=0;quiesce=0;stop=1;if(!keep_open)open_valid=0;
    wait_stopped();
endtask
task cpu(input bit wr,word_mode,input [4:0] port,input [15:0] data,input bit err,input [15:0] expected);
    @(negedge clk);req_valid=1;req_write=wr;req_word=word_mode;req_port=port;req_wdata=data;rsp_ready=0;
    #1;ck(req_ready,"guest request ready");tick();
    while(!rsp_valid)tick();
    ck(rsp_error==err&&rsp_rdata==expected,$sformatf("guest port %0d expected %h actual %h",port,expected,rsp_rdata));
    @(negedge clk);req_valid=0;rsp_ready=1;tick();ck(!rsp_valid,"guest response retire");
    @(negedge clk);rsp_ready=0;
endtask
task configure(input [15:0] count);
    cpu(0,0,31,0,0,0);cpu(1,0,1,16'h46,0,0);cpu(1,0,2,16'h50,0,0);cpu(1,0,3,16'h4e,0,0);
    cpu(1,0,4,16'h40,0,0);cpu(1,0,5,{8'b0,count[7:0]},0,0);cpu(1,0,6,{8'b0,count[15:8]},0,0);
    cpu(1,0,12,16'h04,0,0);cpu(1,0,0,16'h61,0,0);
    cpu(1,0,1,2,0,0);cpu(1,0,2,8'h41,0,0);cpu(1,0,3,8'h54,0,0);
    cpu(1,0,4,8'h16,0,0);cpu(1,0,5,0,0,0);cpu(1,0,6,1,0,0);
    cpu(1,0,7,16'h46,0,0);cpu(1,0,0,16'h22,0,0);cpu(1,0,15,16'h0b,0,0);
endtask
task descriptor(input [15:0] addr,count,input bit wr);
    cpu(1,0,14,1,0,0);cpu(1,0,8,{8'b0,addr[7:0]},0,0);cpu(1,0,9,{8'b0,addr[15:8]},0,0);
    cpu(1,0,10,{8'b0,count[7:0]},0,0);cpu(1,0,11,{8'b0,count[15:8]},0,0);
    cpu(1,0,0,wr?16'h12:16'h0a,0,0);
endtask
function automatic [7:0] pattern(input int i); pattern=(i*73)^(i>>4)^8'ha7;endfunction
task open_new(input [63:0] e);
    stop=1;wait_stopped();
    @(negedge clk);open_valid=0;peer_reset_confirmed=0;tick();
    @(negedge clk);peer_reset_confirmed=1;open_valid=1;open_session=e;#1;ck(open_ready&&open_accepted&&!open_rejected,"actual fresh opening");
    tick();ck(active&&active_session==e&&drained&&!h_req_ready,"same accepted epoch installs envelope while host stopped");
    @(negedge clk);open_valid=0;sid=e;stop=0;wait_host_ready();
    for(int i=0;i<5;i++)tok[i]=64'h100000000*(i+1);
endtask
task post(input int lane,input [63:0] s,t,input [3:0] op,input [15:0] index,input [31:0] data);
    @(negedge h_clk);h_req_valid=1;h_req_lane=lane;h_req_session=s;h_req_token=t;
    h_req_op=op;h_req_index=index;h_req_data=data;#1;ck(h_req_ready,"shared envelope accepts");
    htick();@(negedge h_clk);h_req_valid=0;
    // Changing unaccepted input must not affect an already registered transaction.
    h_req_lane=7;h_req_index=16'hffff;h_req_session=~s;h_req_token=~t;h_req_data=~data;h_req_op=15;
endtask
task wait_reply_valid;
    int wait_count;wait_count=0;
    while(!h_rsp_valid)begin htick();wait_count++;
        if(wait_count>100)$fatal(1,"check %0d: envelope reply timeout",checks);
    end
endtask
task await_reply(input int lane,input [63:0] s,t,input [3:0] op,input [15:0] index,input bit ok,input [31:0] data,input [1:0] code);
    wait_reply_valid();
    ck(h_rsp_lane==lane&&h_rsp_session==s&&h_rsp_token==t&&h_rsp_op==op&&h_rsp_index==index&&
        h_rsp_accepted==ok&&h_rsp_data==data&&h_rsp_result==code&&!h_req_ready&&!h_drained&&!host_fault,
        $sformatf("full reply lane %0d op %0d idx %h accept %b data %h result %d actual %b %h %d",lane,op,index,ok,data,code,h_rsp_accepted,h_rsp_data,h_rsp_result));
    ops++;
endtask
task retire;
    @(negedge h_clk);h_rsp_ready=1;htick();ck(!h_rsp_valid&&h_drained,"one reply retires");
    @(negedge h_clk);h_rsp_ready=0;
endtask
task cmd(input int lane,input [63:0] s,t,input [3:0] op,input [15:0] idx,input [31:0] data,input bit ok,input [31:0] reply,input [1:0] code);
    post(lane,s,t,op,idx,data);await_reply(lane,s,t,op,idx,ok,reply,code);retire();
endtask
function automatic [127:0] rx_payload(input [2:0] op,input [63:0] seq,input [15:0] len,idx,input [7:0] data,input bit last);
    rx_payload={20'b0,op,last,data,idx,len,seq};
endfunction
function automatic [127:0] tx_payload(input [1:0] op,input [63:0] ticket,input [15:0] idx,input bit ok);
    tx_payload={45'b0,op,ok,idx,ticket};
endfunction
task send(input int lane,input [127:0] packed_payload,input [1:0] verdict);
    int n;
    tok[lane]++;
    cmd(lane,sid,tok[lane],0,0,0,1,0,0);
    for(int w=lane==0?3:2;w>=0;w--)cmd(lane,sid,tok[lane],1,w,packed_payload[w*32+:32],1,0,0);
    cmd(lane,sid,tok[lane],2,0,0,1,0,0);
    // Poll only through the public op8, not via internal result signals.
    n=0;
    begin : polling
        forever begin
            post(lane,sid,tok[lane],8,0,0);
            wait_reply_valid();
            if(h_rsp_accepted)begin
                await_reply(lane,sid,tok[lane],8,0,1,0,verdict);retire();queries++;
                disable polling;
            end
            await_reply(lane,sid,tok[lane],8,0,0,0,0);retire();
            n++;if(n>2000)$fatal(1,"check %0d: actual result not ready",checks);
        end
    end
    cmd(lane,sid,tok[lane]^64'h100000000,8,0,0,0,0,0);
    cmd(lane,sid,tok[lane],3,0,0,1,0,0);
    cmd(lane,sid,tok[lane],8,0,0,0,0,0);
endtask
task view_begin(input int lane);
    int n;
    tok[lane]++;n=0;
    begin : acquire_poll
        forever begin
            post(lane,sid,tok[lane],0,0,0);
            wait_reply_valid();
            if(h_rsp_accepted)begin
                await_reply(lane,sid,tok[lane],0,0,1,0,0);retire();
                disable acquire_poll;
            end
            await_reply(lane,sid,tok[lane],0,0,0,0,0);retire();
            n++;if(n>2000)$fatal(1,"check %0d: view %0d source timeout",checks,lane);
        end
    end
endtask
task view_read(input int lane,input [95:0] data);
    cmd(lane,sid,tok[lane],2,0,0,0,0,0); // incomplete release
    cmd(lane,sid,tok[lane],1,16'h8000,0,0,0,0);
    for(int i=2;i>=0;i--)cmd(lane,sid,tok[lane],1,i,0,1,data[i*32+:32],0);
endtask
task view(input int lane,input [95:0] data);
    view_begin(lane);view_read(lane,data);
    cmd(lane,sid,tok[lane],2,0,0,1,0,0);
endtask
task receive_frame(input [63:0] seq);
    send(0,rx_payload(0,seq,60,0,0,0),1);
    for(int i=0;i<60;i++)send(0,rx_payload(1,seq,60,i,packet[i+4],i==59),1);
    send(0,rx_payload(2,seq,60,0,0,0),1);
    // RTL true terminal may take longer than transport verdict; wait for
    // NIC write/IRQ independently, then observe through passive readout.
    for(int i=0;i<250;i++)tick();
    view(2,{26'b0,2'b0,4'd7,seq});
    ck(irq,"real RX interrupt");
    send(0,rx_payload(4,seq^64'h100000000,0,0,0,0),2);
    send(0,rx_payload(4,seq,0,0,0,0),1);rxframes++;
endtask
task revoke;
    @(negedge clk);quiesce=1;stop=1;#1;
    ck(!active&&!open_ready,"revoke masks NIC instantly");
    tick();@(negedge clk);quiesce=0;open_valid=0;
endtask
task wait_drain;
    int n;n=0;
    while(!nic_drained)begin tick();n++;if(n>9000)$fatal(1,"check %0d: drain timeout",checks);end
endtask
initial begin
    $readmemh("packet.hex",packet);
    tick();@(negedge clk);rst=0;configure(1514);
    descriptor(16'h4000,16'h4000,1);
    for(int i=0;i<16384;i++)ram_expected[i]=pattern(i);
    for(int i=0;i<8192;i++)cpu(1,1,16,{ram_expected[2*i+1],ram_expected[2*i]},0,0);
    cpu(1,0,7,16'h7f,0,0);
    open_new(64'h100000001);
    // Locally rejected response alone is a transport owner: no NIC or view owner.
    post(7,sid,tok[0]+1,0,16'hbeef,0);
    await_reply(7,sid,tok[0]+1,0,16'hbeef,0,0,0);
    // Stop is a NIC-domain command. A held host reply still prevents stopped,
    // although the NIC and destination mailbox have already drained.
    @(negedge clk);stop=1;
    repeat(20)begin tick();ck(!stopped&&!drained&&h_rsp_valid&&!h_req_ready&&nic_drained,"held host reject prevents stopped proof");end
    retire();wait_stopped();ck(drained&&!h_req_ready,"both clocks drained after host consumes");
    @(negedge clk);stop=0;wait_host_ready();
    // Loss of host clock immediately after posting cannot create false stopped proof.
    post(7,sid,tok[0]+2,0,16'ha5a5,32'hfeedface);
    h_clock_on=0;
    @(negedge clk);stop=1;
    repeat(30)begin tick();ck(!stopped&&!drained,"stopped host clock cannot acknowledge drain");end
    h_clock_on=1;
    await_reply(7,sid,tok[0]+2,0,16'ha5a5,0,0,0);retire();wait_stopped();
    ck(drained&&!h_req_ready,"stop completes after clock and host response resume");
    // Faster host clock also exercises completely independent edge phases.
    h_half=3;@(negedge clk);stop=0;wait_host_ready();
    cmd(0,sid^64'h100000000,tok[0]+1,0,0,0,0,0,0);
    send(0,rx_payload(0,SEQ-1,16'h803c,0,0,0),2);
    receive_frame(SEQ);
    for(int i=0;i<68;i++)ram_expected[16'h600+i]=packet[i];
    cpu(0,0,7,0,0,1);cpu(1,0,7,1,0,0);
    // Actual TX descriptor and immutable snapshot after guest SRAM overwrite.
    cpu(1,0,0,16'h26,0,0);for(int i=0;i<4700;i++)tick();
    view(3,{16'b0,16'd1514,64'd1});
    ck(host_pending,"passive descriptor has not released TX");
    descriptor(16'h4000,1514,1);
    for(int i=0;i<757;i++)begin cpu(1,1,16,16'h5aa5,0,0);ram_expected[2*i]=8'ha5;ram_expected[2*i+1]=8'h5a;end
    cpu(1,0,7,16'h40,0,0); // clear remote-DMA-complete, not TX interrupt
    send(1,tx_payload(0,64'h100000001,0,0),2);
    send(1,tx_payload(0,1,16'h8000,0),2);
    for(int i=0;i<1514;i++)begin
        send(1,tx_payload(0,1,i,0),1);
        view(4,{8'b0,pattern(i),16'(i),64'd1});txbytes++;
    end
    send(1,tx_payload(1,1,0,0),1);
    ck(host_pending&&!nic_drained,"actual release distinct from completion");
    send(1,tx_payload(2,1,0,1),1);
    cpu(0,0,7,0,0,2);ck(irq&&nic_drained,"TX completion IRQ and all owners drained");cpu(1,0,7,2,0,0);
    descriptor(16'h4000,16'h4000,0);
    for(int i=0;i<8192;i++)cpu(0,1,16,0,0,{ram_expected[2*i+1],ram_expected[2*i]});scans++;
    // Guest STOP beats the byte-release peer edge, after request capture.
    cpu(1,0,5,60,0,0);cpu(1,0,6,0,0,0);cpu(1,0,0,16'h26,0,0);
    for(int i=0;i<250;i++)tick();
    view(3,{16'b0,16'd60,64'd2});send(1,tx_payload(0,2,0,0),1);
    view_begin(4);view_read(4,{8'b0,8'ha5,16'b0,64'd2});
    cpu(1,0,0,16'h21,0,0); // guest STOP before release
    cmd(4,sid,tok[4],2,0,0,0,0,0);
    cmd(4,sid,tok[4],3,0,0,1,0,0);wait_drain();
    // Hold local rejected verdict; revoke and prove stale request rejected.
    post(7,sid,tok[0],0,0,0);await_reply(7,sid,tok[0],0,0,0,0,0);
    revoke();
    @(negedge clk);peer_reset_confirmed=0;tick();
    @(negedge clk);peer_reset_confirmed=1;open_valid=1;open_session=64'h200000001;
    repeat(20)begin tick();ck(!open_ready&&!active&&!stopped,"held old reply fences reopen despite NIC drain");end
    transport_loss(1);wait_drain();
    repeat(20)begin tick();ck(!active&&!open_accepted&&!open_ready,"held old open cannot rearm across loss");end
    @(negedge clk);open_valid=0;tick();
    @(negedge clk);open_valid=1;
    repeat(10)begin tick();ck(!active&&!open_accepted&&!open_ready,"stale high peer proof cannot admit new epoch after loss");end
    transport_loss(1);
    @(negedge clk);peer_reset_confirmed=0;tick();
    @(negedge clk);peer_reset_confirmed=1;
    repeat(10)begin tick();ck(!active&&!open_accepted&&!open_ready,"fresh peer proof does not rearm a held open offer");end
    open_new(64'h200000001);
    cmd(0,64'h100000001,tok[0],0,0,0,0,0,0);
    // Actual accepted view release then lose the response. No retry of
    // an ambiguous old response; new session must wait for trusted abort.
    cpu(1,0,0,16'h22,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,0,16'h26,0,0);
    for(int i=0;i<250;i++)tick();
    view(3,{16'b0,16'd60,64'd3});send(1,tx_payload(0,3,0,0),1);
    view_begin(4);view_read(4,{8'b0,8'ha5,16'b0,64'd3});
    post(4,sid,tok[4],2,0,0);await_reply(4,sid,tok[4],2,0,1,0,0);
    ck(host_pending,"real byte consumption accepted, packet still owned");
    revoke();transport_loss(0);
    // A discarded snapshot is not a definitive external TX result.
    // The real NIC retains its pending ticket until a trusted abort.
    @(negedge clk);open_valid=1;open_session=64'h300000001;
    peer_reset_confirmed=0;
    begin : wait_abort
        int n;n=0;
        while(!host_abort_ready)begin tick();ck(!active&&!open_ready&&!drained,"old ticket prevents reopen");
            n++;if(n>9000)$fatal(1,"check %0d: trusted abort readiness timeout",checks);
        end
    end
    ck(host_pending&&host_ticket==3&&!drained&&!open_ready,"old ticket retained after lost reply");
    @(negedge clk);host_abort_valid=1;host_abort_ticket=3;#1;
    ck(host_abort_accepted,"exact trusted abort");tick();
    @(negedge clk);host_abort_valid=0;wait_drain();
    ck(!open_ready,"fresh peer reset proof still required");
    @(negedge clk);open_valid=0;peer_reset_confirmed=1;
    open_new(64'h300000001);
    cmd(4,64'h200000001,tok[4],2,0,0,0,0,0);
    ck(nic_drained,"old release not replayed");
    // Capture a BEGIN, revoke before it can reach the actual word lane.
    post(0,sid,tok[0]+1,0,0,0);
    transport_loss(0);wait_drain();
    open_new(64'h400000001);
    cmd(0,sid,tok[0]+1,0,0,0,1,0,0);
    cmd(0,sid,tok[0]+1,4,0,0,1,0,0);
    ck(nic_drained,"fresh stage clean after dropped offer");
    // A brief stop/start before the host sees run must traverse both acknowledgements.
    @(negedge clk);stop=1;wait_stopped();
    h_clock_on=0;
    @(negedge clk);stop=0;tick();@(negedge clk);stop=1;
    repeat(12)begin tick();ck(!stopped,"run already launched must await acknowledgement even when clock halted");end
    h_clock_on=1;wait_stopped();ck(drained,"rapid start-stop completes safely");
    // Reset while a reply is held, including real peer state.
    @(negedge clk);stop=0;wait_host_ready();
    post(1,sid,tok[1]+1,0,0,0);await_reply(1,sid,tok[1]+1,0,0,1,0,0);
    @(negedge clk);rst=1;stop=1;#1;ck(!active&&!h_rsp_valid&&!h_req_ready&&!drained,"coordinated reset hides held result");
    repeat(4)tick();@(negedge clk);rst=0;wait_stopped();
    ck(!active&&drained,"reset drains real slot and lane");
    $display("PASS actual dual-clock envelope %0d checks, %0d operations, %0d keyed verdicts, %0d TX bytes, %0d RX frame, %0d full SRAM scans",checks,ops,queries,txbytes,rxframes,scans);
    $finish;
end
initial begin #100000000;$fatal(1,"check %0d: watchdog",checks);end
endmodule
