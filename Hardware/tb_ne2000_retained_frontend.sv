`timescale 1ns/1ps
// Actual five-lane NIC under independent clocks, with stop/loss fencing.
module tb_ne2000_retained_frontend;
logic clk=0,h_clk=0,a_clk=0,rst=1,peer_reset_confirmed=0;
logic hps_reset_active=0,service_loss=0,ingress_fence=1;
logic [63:0] boot_lifetime=64'h1234567890abcdef,access_lifetime=0,access_generation=0;
wire loss=dut.loss;
logic offer_valid=0,retire_valid=0;
logic [63:0] offer_epoch=0,offer_arg=0,offer_expected_last=0;
logic [2:0] offer_op=0;
logic [194:0] retire_key=0;
wire offer_ready,retire_ready;
wire [63:0] view_lifetime,view_generation,last_id;
wire [2:0] view_state;
wire [194:0] view_key;
wire [396:0] view_response;
wire view_response_valid,ingress_locked;
integer a_half=11;logic a_clock_on=1;
wire a_cmd_ready=offer_ready,a_rsp_valid=view_state==3&&!rst,a_drained=view_state==0&&!rst;
wire [63:0] a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_session,a_rsp_ticket;
logic [63:0] epoch_cache=0;
wire [2:0] a_rsp_op;
wire [1:0] a_rsp_result;
wire [7:0] a_rsp_status;
assign {a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_op,a_rsp_result,
        a_rsp_status,a_rsp_session,a_rsp_ticket}=view_response;
wire stop=dut.nic.core.stop,transport_reset=dut.nic.core.transport_reset;
integer admin_ops=0;

wire h_drained; wire stopped=dut.nic.core.stopped,nic_drained=dut.nic.core.nic_drained;
integer h_half=7;
logic h_clock_on=1;
wire active=dut.nic.core.active,drained=dut.nic.core.drained;
wire [63:0] active_session=dut.nic.core.active_session;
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
wire host_pending=dut.nic.core.host_pending,host_abort_ready=dut.nic.core.host_abort_ready;
wire [63:0] host_ticket=dut.nic.core.host_ticket;
logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
logic [4:0] req_port=0;
logic [15:0] req_wdata=0;
wire req_ready,rsp_valid,rsp_error,irq;
wire [15:0] rsp_rdata;
atlas_ne2000_retained_frontend #(.SOURCE_IDLE_CYCLES(2048)) dut(.*);
always #5 clk=~clk;
always begin #(h_half); if(h_clock_on)h_clk=~h_clk;end
always begin #(a_half); if(a_clock_on)a_clk=~a_clk;end
integer checks=0,ops=0,txbytes=0,rxframes=0,queries=0,scans=0;
logic [63:0] sid,tok[0:4];
logic [7:0] packet[0:67],ram_expected[0:16383];
localparam [63:0] SEQ=64'h1234567800000001;
task ck(input logic good,input string msg);
    checks++;if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
endtask
// Structural binding assertions: *actual* NIC status and qualified controls,
// not predicted acceptance, directly enter the supervisor. These checks
// are counted separately from the behavioral packet fixture.
integer wire_checks=0;
always @(negedge clk) if(!rst)begin
    #1;
    wire_checks++;
    if(dut.nic.core.supervisor.open_accepted!==dut.nic.core.nic.open_accepted ||
       dut.nic.core.supervisor.host_abort_accepted!==dut.nic.core.nic.host_abort_accepted ||
       dut.nic.core.supervisor.drained!==dut.nic.core.nic.drained ||
       dut.nic.core.nic.peer_reset_confirmed!==dut.nic.core.supervisor.peer_proof ||
       dut.nic.core.nic.transport_reset!==dut.nic.core.supervisor.transport_reset ||
       dut.nic.core.nic.quiesce!==dut.nic.core.supervisor.quiesce ||
       dut.nic.core.nic.host_abort_ticket!==dut.nic.core.supervisor.host_abort_ticket ||
       dut.nic.core.supervisor.rst!==rst)
       $fatal(1,"check %0d: administrative binding mismatch",checks);
end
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
// The driver learns epoch only via an actual keyed response (never a
// sampled NIC-side live bus). A retained command ID spans ordinary loss.
task atick; @(posedge a_clk); #1; endtask
logic [194:0] expected_admin_req;
logic [396:0] expected_admin_rsp;
logic expected_admin_rsp_valid=0;
integer destination_takes=0,destination_replies=0;
integer owner_allocations=0,owner_wire_takes=0,owner_wire_replies=0;
always @(posedge a_clk)if(!rst)begin
    if(offer_valid&&offer_ready)owner_allocations++;
    if(dut.command_valid&&dut.command_ready)begin
        ck(dut.command===expected_admin_req,"actual owner to CDC key correspondence");
        owner_wire_takes++;
    end
    if(dut.response_valid&&dut.response_ready)begin
        ck(expected_admin_rsp_valid&&dut.response===expected_admin_rsp,"actual CDC to owner response correspondence");
        owner_wire_replies++;
    end
end
always @(posedge clk)if(!rst)begin
    if(dut.nic.admin_valid&&dut.nic.admin_ready)begin
        ck({dut.nic.admin_epoch,dut.nic.admin_id,dut.nic.admin_arg,dut.nic.admin_op}===expected_admin_req,"exact admin request bundle");
        destination_takes++;
    end
    if(dut.nic.admin_rsp_valid&&dut.nic.admin_rsp_ready)begin
        expected_admin_rsp={dut.nic.admin_rsp_epoch,dut.nic.admin_rsp_id,dut.nic.admin_rsp_arg,dut.nic.admin_rsp_next_epoch,
            dut.nic.admin_rsp_op,dut.nic.admin_rsp_result,dut.nic.admin_rsp_status,dut.nic.admin_rsp_session,dut.nic.admin_rsp_ticket};
        expected_admin_rsp_valid=1;destination_replies++;
    end
end
task current_access;
    access_lifetime=view_lifetime;access_generation=view_generation;
endtask
task admin_send(input [63:0] e,input [2:0] op,input [63:0] arg);
    int n;n=0;
    @(negedge a_clk);
    current_access();offer_epoch=e;offer_arg=arg;offer_op=op;offer_expected_last=last_id;
    expected_admin_req={e,last_id+64'd1,arg,op};expected_admin_rsp_valid=0;
    offer_valid=1;#1;
    while(!offer_ready)begin @(negedge a_clk);n++;if(n>300)$fatal(1,"check %0d: owner offer timeout",checks);end
    atick();ck(view_state==1&&view_key===expected_admin_req&&!offer_ready,"owner allocates exact immutable request");
    @(negedge a_clk);offer_valid=0;offer_epoch=~e;offer_arg=~arg;offer_op=~op;offer_expected_last=~last_id;
endtask
task admin_receive(input [63:0] e,input [2:0] op,input [63:0] arg,input [1:0] result,input [63:0] next_e);
    int n;n=0;
    while(!a_rsp_valid)begin atick();n++;if(n>300)$fatal(1,"check %0d: owner reply timeout",checks);end
    ck(expected_admin_rsp_valid&&view_response===expected_admin_rsp&&view_response_valid,"exact 397-bit owner reply");
    ck(a_rsp_epoch==e&&a_rsp_id==expected_admin_req[130:67]&&a_rsp_arg==arg&&a_rsp_op==op&&
       a_rsp_result==result&&a_rsp_next_epoch==next_e&&!offer_ready&&!a_drained,
       $sformatf("admin op %d expected %d got %d epoch %h",op,result,a_rsp_result,a_rsp_next_epoch));
    epoch_cache=a_rsp_next_epoch;admin_ops++;
endtask
task admin_post(input [63:0] e,input [2:0] op,input [63:0] arg,input [1:0] result,input [63:0] next_e);
    admin_send(e,op,arg);admin_receive(e,op,arg,result,next_e);
endtask
task admin_retire;
    logic [396:0] held;
    held=view_response;
    @(negedge a_clk);current_access();retire_key=view_key;retire_valid=1;#1;
    ck(retire_ready,"exact owner retired key");
    atick();ck(!a_rsp_valid&&a_drained&&view_response_valid&&view_response===held,"owner retains last retired snapshot");
    @(negedge a_clk);retire_valid=0;
endtask
task discover(input [63:0] expected);
    admin_post(0,0,0,2,expected);ck(a_rsp_id!=0,"discovery has retained owner ID");admin_retire();
endtask
task admin(input [2:0] op,input [63:0] arg,input [1:0] res);
    logic [63:0] e,n;
    e=epoch_cache;n=e+((res==0&&(op==2||op==3))?64'd1:64'd0);
    admin_post(e,op,arg,res,n);admin_retire();
endtask
task proof;
    @(negedge clk);peer_reset_confirmed=0;tick();
    @(negedge clk);peer_reset_confirmed=1;repeat(3)tick();
endtask
task wait_loss(input logic value);
    int n;n=0;
    while(loss!==value)begin tick();n++;if(n>20)$fatal(1,"check %0d: registered loss timeout",checks);end
endtask
task transport_loss;
    logic [63:0] e;
    e=epoch_cache;
    // Source ingress fence is independently held even with a_clk halted.
    @(negedge clk);ingress_fence=1;#1;hps_reset_active=1;#2;hps_reset_active=0;
    wait_loss(1);#1;
    ck(!active&&!h_req_ready&&!h_rsp_valid&&stop&&transport_reset&&!dut.nic.admin_valid,"qualified hardware loss mask");
    repeat(4)tick();ck(dut.nic.admin_live_epoch==e+1,"one epoch per hardware loss (test-only observation)");
    wait_loss(0);wait_stopped();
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
    wait_stopped();proof();admin(5,e,0);
    ck(active&&active_session==e&&drained&&!h_req_ready,"actual session installed under stop");
    sid=e;admin(6,0,0);wait_host_ready();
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
task wait_drain;
    int n;n=0;
    while(!nic_drained)begin tick();n++;if(n>9000)$fatal(1,"check %0d: drain timeout",checks);end
endtask
initial begin
    $readmemh("packet.hex",packet);
    repeat(5)tick();@(negedge clk);rst=0;ingress_fence=0;configure(1514);
    descriptor(16'h4000,16'h4000,1);
    for(int i=0;i<16384;i++)ram_expected[i]=pattern(i);
    for(int i=0;i<8192;i++)cpu(1,1,16,{ram_expected[2*i+1],ram_expected[2*i]},0,0);
    cpu(1,0,7,16'h7f,0,0);
    discover(2);open_new(64'h100000001);
    // Locally rejected response alone is a transport owner: no NIC or view owner.
    post(7,sid,tok[0]+1,0,16'hbeef,0);
    await_reply(7,sid,tok[0]+1,0,16'hbeef,0,0,0);
    // Stop is a NIC-domain command. A held host reply still prevents stopped,
    // although the NIC and destination mailbox have already drained.
    admin(1,0,0);
    repeat(20)begin tick();ck(!stopped&&!drained&&h_rsp_valid&&!h_req_ready&&nic_drained,"held host reject prevents stopped proof");end
    retire();wait_stopped();ck(drained&&!h_req_ready,"both clocks drained after host consumes");
    admin(6,0,0);wait_host_ready();
    // Loss of host clock immediately after posting cannot create false stopped proof.
    post(7,sid,tok[0]+2,0,16'ha5a5,32'hfeedface);
    h_clock_on=0;
    admin(1,0,0);
    repeat(30)begin tick();ck(!stopped&&!drained,"stopped host clock cannot acknowledge drain");end
    h_clock_on=1;
    await_reply(7,sid,tok[0]+2,0,16'ha5a5,0,0,0);retire();wait_stopped();
    ck(drained&&!h_req_ready,"stop completes after clock and host response resume");
    // Faster host clock also exercises completely independent edge phases.
    h_half=3;a_half=4;admin(6,0,0);wait_host_ready();
    // Hold admin snapshot and pause the admin clock: ordinary packet
    // path still works, and no shared response ownership is inferred.
    admin_post(epoch_cache,0,0,0,epoch_cache);
    begin : independent_traffic
        logic [396:0] snapshot;
        snapshot={a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_op,a_rsp_result,
                  a_rsp_status,a_rsp_session,a_rsp_ticket};
        a_clock_on=0;
        cmd(7,sid,tok[0]+3,0,16'h8123,32'h12345678,0,0,0);
        ck(a_rsp_valid&&!a_cmd_ready&&{a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,
           a_rsp_op,a_rsp_result,a_rsp_status,a_rsp_session,a_rsp_ticket}===snapshot,
           "ordinary transaction independent of halted admin reply");
        a_clock_on=1;admin_retire();
    end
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
    // Normal revoke refused until held ordinary verdict delivered.
    post(7,sid,tok[0],0,0,0);await_reply(7,sid,tok[0],0,0,0,0,0);
    admin(1,0,0);admin(2,0,1);
    repeat(12)begin tick();ck(active&&!stopped&&!drained&&h_rsp_valid,"normal revoke cannot discard held ordinary reply");end
    retire();wait_stopped();ck(drained,"normal halt fully drained");
    admin(2,0,0);ck(!active&&stop,"successful normal revoke");
    admin(5,64'h200000001,1); // stale high proof
    proof();admin(5,64'h100000001,1); // actual session high-water, not admin epoch
    open_new(64'h200000001);
    cmd(0,64'h100000001,tok[0],0,0,0,0,0,0);
    // Actual accepted byte-view release, then lose ordinary response.
    cpu(1,0,0,16'h22,0,0);cpu(1,0,7,16'h7f,0,0);cpu(1,0,0,16'h26,0,0);
    for(int i=0;i<250;i++)tick();
    view(3,{16'b0,16'd60,64'd3});send(1,tx_payload(0,3,0,0),1);
    view_begin(4);view_read(4,{8'b0,8'ha5,16'b0,64'd3});
    post(4,sid,tok[4],2,0,0);await_reply(4,sid,tok[4],2,0,1,0,0);
    ck(host_pending,"real byte consumed, still pending");
    // Hold contemporaneous administrative status across ordinary reset.
    admin_post(epoch_cache,0,0,0,epoch_cache);
    ck(a_rsp_status[0]&&a_rsp_status[1]&&a_rsp_ticket==3&&a_rsp_session==sid,"status references actual retained ticket");
    begin : held_status
        logic [63:0] old_epoch,old_id,old_session,old_ticket;
        logic [7:0] old_status;
        old_epoch=a_rsp_epoch;old_id=a_rsp_id;old_session=a_rsp_session;old_ticket=a_rsp_ticket;old_status=a_rsp_status;
        a_clock_on=0;transport_loss();
        repeat(20)begin tick();ck(a_rsp_valid&&!a_cmd_ready&&a_rsp_epoch==old_epoch&&a_rsp_id==old_id&&
            a_rsp_next_epoch==old_epoch&&a_rsp_status==old_status&&a_rsp_session==old_session&&a_rsp_ticket==old_ticket,
            "ordinary loss cannot erase or relabel admin verdict");end
        ck(host_pending&&host_ticket==3&&!active&&!drained,"actual retained ticket after loss");
        a_clock_on=1;
        // New service may observe only after it has sampled held fence.
        repeat(3)atick();
        ck(view_generation==access_generation+1&&last_id==old_id&&view_response_valid,"held HPS fence advances source generation without resetting owner");
        @(negedge a_clk);ingress_fence=0;repeat(2)atick();
        @(negedge a_clk);retire_key=view_key;retire_valid=1;#1;
        ck(!retire_ready,"old service cannot retire actual held reply");
        atick();ck(a_rsp_valid&&a_rsp_id==old_id,"stale retirement leaves real result");
        @(negedge a_clk);retire_valid=0;current_access();atick();
        admin_retire();
        // Replaying earlier observed last-ID cannot create new wire ID.
        @(negedge a_clk);offer_expected_last=old_id-1;offer_epoch=old_epoch;offer_arg=0;offer_op=0;offer_valid=1;#1;
        ck(!offer_ready,"replayed old offer refused after acknowledged result");
        atick();ck(last_id==old_id&&a_drained,"no new command allocated by replay");
        @(negedge a_clk);offer_valid=0;atick();
        discover(old_epoch+1);
        // Unconsumed old-epoch command is rejected even with a higher ID.
        admin_post(old_epoch,4,3,2,epoch_cache);admin_retire();
        ck(host_pending,"stale admin has no abort effect");
    end
    // HPS reset after owner allocation but before admin CDC take.
    // The retained owner must send the old command (never silently
    // resubmit with a fresh epoch/ID); it receives real STALE.
    begin : owner_queued_hps_loss
        logic [63:0] old_e,old_id,old_gen;
        old_e=epoch_cache;old_id=last_id+1;old_gen=view_generation;
        admin_send(old_e,4,3);a_clock_on=0;
        ck(view_state==1&&view_key==expected_admin_req,"owner-only queued ABORT retained before CDC");
        transport_loss();
        ck(view_state==1&&last_id==old_id&&view_generation==old_gen&&host_pending&&host_ticket==3,
           "HPS reset cannot erase owner-only queued command");
        a_clock_on=1;
        admin_receive(old_e,4,3,2,old_e+1);
        ck(view_generation==old_gen+1&&last_id==old_id&&host_pending&&host_ticket==3&&!offer_ready,
           "actual stale reply and exact ticket survive held ingress fence");
        @(negedge a_clk);ingress_fence=0;repeat(2)atick();
        admin_retire();
    end
    // Queue an actual ABORT while local loss is held. The source can
    // launch, but the NIC-domain offer must stay held and cross a low-valid
    // rearm edge before the real supervisor returns STALE.
    begin : queued_admin_loss
        logic [63:0] old_e;
        old_e=epoch_cache;
        @(negedge clk);service_loss=1;wait_loss(1);
        admin_send(old_e,4,3);
        repeat(12)tick();
        ck(dut.nic.admin_transport.d_valid&&!dut.nic.admin_valid&&!a_rsp_valid&&host_pending&&host_ticket==3,
           "queued stale abort held during loss");
        @(negedge clk);service_loss=0;wait_loss(0);
        admin_receive(old_e,4,3,2,old_e+1);admin_retire();
        ck(host_pending&&host_ticket==3,"queued stale abort did not retire actual ticket");
    end
    // Lose ordinary path after a fresh STATUS accepted by real supervisor,
    // before it can cross back. The actual response retains old epoch.
    begin : accepted_admin_loss
        logic [63:0] old_e;
        old_e=epoch_cache;
        admin_send(old_e,0,0);
        begin : wait_owner_wire_take
            int n;n=0;
            while(view_state!=2)begin atick();n++;if(n>100)$fatal(1,"check %0d: owner wire take timeout",checks);end
        end
        a_clock_on=0;
        begin : wait_actual_accept
            int n;n=0;
            while(!dut.nic.admin_rsp_valid)begin tick();n++;if(n>100)$fatal(1,"check %0d: actual supervisor reply timeout",checks);end
        end
        @(negedge clk);service_loss=1;wait_loss(1);repeat(4)tick();
        @(negedge clk);service_loss=0;wait_loss(0);
        a_clock_on=1;
        admin_receive(old_e,0,0,0,old_e);admin_retire();
        discover(old_e+1);
        ck(host_pending&&host_ticket==3&&!active,"accepted status not erased by loss");
    end
    admin(4,3,1); // stale high proof
    admin(5,64'h300000001,1);
    proof();admin(4,64'h100000003,1);
    ck(host_pending&&host_ticket==3,"wrong full-width ticket not consumed");
    begin : wait_abort
        int n;n=0;
        while(!host_abort_ready)begin tick();ck(!active&&!drained,"ticket fences open");n++;if(n>9000)$fatal(1,"check %0d: abort not ready",checks);end
    end
    admin(4,3,0);wait_drain();ck(!host_pending&&drained&&!active,"exact actual abort drains ticket");
    admin(4,3,1); // no repeat
    open_new(64'h300000001);
    cmd(4,64'h200000001,tok[4],2,0,0,0,0,0);
    ck(nic_drained,"old release not replayed");
    // Mid-request explicit reset loses ordinary traffic only and rotates epoch.
    post(0,sid,tok[0]+1,0,0,0);
    admin(3,0,0);wait_stopped();wait_drain();
    ck(!active&&!h_req_ready&&!h_rsp_valid,"registered RESET revokes actual frontend");
    admin(5,64'h400000001,1);
    open_new(64'h400000001);
    cmd(0,sid,tok[0]+1,0,0,0,1,0,0);
    cmd(0,sid,tok[0]+1,4,0,0,1,0,0);
    ck(nic_drained,"fresh stage clean after dropped offer");
    // A rapid start/stop must wait for acknowledgment even if host clock absent.
    admin(1,0,0);wait_stopped();h_clock_on=0;admin(6,0,0);admin(1,0,0);
    repeat(12)begin tick();ck(!stopped,"rapid restart must await host clock");end
    h_clock_on=1;wait_stopped();ck(drained,"full start-stop handshake");
    admin(6,0,0);wait_host_ready();
    // STOP preserves in-progress logical multipart transaction; RUN resumes.
    cmd(0,sid,tok[0]+2,0,0,0,1,0,0);
    admin(1,0,0);wait_stopped();
    ck(active&&!drained,"logical owner still pending after transport stop");
    admin(2,0,1);
    admin(6,0,0);wait_host_ready();
    cmd(0,sid,tok[0]+2,4,0,0,1,0,0);wait_drain();
    // Coordinated system reset must hide both independent response slots.
    post(1,sid,tok[1]+1,0,0,0);await_reply(1,sid,tok[1]+1,0,0,1,0,0);
    admin_post(epoch_cache,0,0,0,epoch_cache);
    @(negedge clk);rst=1;ingress_fence=1;boot_lifetime=64'hfedcba9876543210;#1;ck(!active&&!h_rsp_valid&&!h_req_ready&&!a_rsp_valid&&!a_cmd_ready&&!drained,"system reset hides both slots");
    repeat(4)tick();@(negedge clk);rst=0;ingress_fence=0;wait_stopped();wait_loss(0);
    ck(view_lifetime==boot_lifetime&&last_id==0&&view_generation==1&&!view_response_valid,"coordinated reset new source lifetime");
    // Old access lifetime may not use new owner's ID sequence.
    @(negedge a_clk);offer_valid=1;offer_expected_last=0;offer_epoch=0;offer_arg=0;offer_op=0;#1;ck(!offer_ready,"old full lifetime rejected");
    @(negedge a_clk);offer_valid=0;atick();
    discover(2);ck(!active&&drained&&epoch_cache==2&&last_id==1,"new coordinated lifetime startup fenced and discovered");
    ck(destination_takes==admin_ops&&destination_replies==admin_ops&&owner_allocations==admin_ops&&
       owner_wire_takes==admin_ops&&owner_wire_replies==admin_ops,
       "one actual allocation, owner wire take/reply and NIC take/reply per observed admin operation");
    $display("PASS retained-owner actual NIC %0d checks, %0d ordinary ops, %0d admin ops, %0d keyed verdicts, %0d TX bytes, %0d RX frame, %0d full SRAM scans",checks,ops,admin_ops,queries,txbytes,rxframes,scans);
    $display("PASS %0d privileged wire correspondence samples",wire_checks);
    $display("PASS %0d admin destination takes, %0d replies; %0d owner allocations, %0d wire takes, %0d wire replies",
             destination_takes,destination_replies,owner_allocations,owner_wire_takes,owner_wire_replies);
    $finish;
end
initial begin #100000000;$fatal(1,"check %0d: watchdog",checks);end
endmodule
