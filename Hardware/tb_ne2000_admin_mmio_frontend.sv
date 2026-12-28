`timescale 1ns/1ps
// Actual five-lane NIC under independent clocks, with stop/loss fencing.
module tb_ne2000_admin_mmio_frontend;
logic clk=0,h_clk=0,a_clk=0,rst=1,peer_reset_confirmed=0;
logic hps_reset_active=0,service_loss=0,ingress_fence=1;
logic [63:0] boot_lifetime=64'h1234567890abcdef,lease_lifetime=0,lease_generation=0;
logic service_authorized=0;
logic bus_req_valid=0,bus_req_write=0,bus_rsp_ready=0;
logic [5:0] bus_req_offset=0;
logic [31:0] bus_req_wdata=0;
logic [3:0] bus_req_byteenable=15;
wire bus_req_ready,bus_rsp_valid,bus_rsp_error;
wire [31:0] bus_rsp_rdata;
wire [63:0] trusted_lifetime,trusted_generation;
// These are read-only verification observations. Driver commands and
// decisions about admin key/result use the actual captured bus view.
wire loss=dut.retained.loss;
wire offer_valid=dut.offer_valid,offer_ready=dut.offer_ready;
wire [63:0] view_lifetime=dut.view_lifetime,view_generation=dut.view_generation,last_id=dut.last_id;
wire [2:0] view_state=dut.view_state;
wire [194:0] view_key=dut.view_key;
wire [396:0] view_response=dut.view_response;
wire view_response_valid=dut.view_response_valid,ingress_locked=dut.ingress_locked;
integer a_half=11;logic a_clock_on=1;
wire a_cmd_ready=offer_ready,a_rsp_valid=view_state==3&&!rst,a_drained=view_state==0&&!rst;
wire [63:0] a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_session,a_rsp_ticket;
logic [63:0] epoch_cache=0;
wire [2:0] a_rsp_op;
wire [1:0] a_rsp_result;
wire [7:0] a_rsp_status;
assign {a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_op,a_rsp_result,
        a_rsp_status,a_rsp_session,a_rsp_ticket}=view_response;
wire stop=dut.retained.nic.core.stop,transport_reset=dut.retained.nic.core.transport_reset;
integer admin_ops=0;

wire h_drained; wire stopped=dut.retained.nic.core.stopped,nic_drained=dut.retained.nic.core.nic_drained;
integer h_half=7;
logic h_clock_on=1;
wire active=dut.retained.nic.core.active,drained=dut.retained.nic.core.drained;
wire [63:0] active_session=dut.retained.nic.core.active_session;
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
wire host_pending=dut.retained.nic.core.host_pending,host_abort_ready=dut.retained.nic.core.host_abort_ready;
wire [63:0] host_ticket=dut.retained.nic.core.host_ticket;
logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
logic [4:0] req_port=0;
logic [15:0] req_wdata=0;
wire req_ready,rsp_valid,rsp_error,irq;
wire [15:0] rsp_rdata;
atlas_ne2000_admin_mmio_frontend #(.SOURCE_IDLE_CYCLES(2048)) dut(.*);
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
    if(dut.retained.nic.core.supervisor.open_accepted!==dut.retained.nic.core.nic.open_accepted ||
       dut.retained.nic.core.supervisor.host_abort_accepted!==dut.retained.nic.core.nic.host_abort_accepted ||
       dut.retained.nic.core.supervisor.drained!==dut.retained.nic.core.nic.drained ||
       dut.retained.nic.core.nic.peer_reset_confirmed!==dut.retained.nic.core.supervisor.peer_proof ||
       dut.retained.nic.core.nic.transport_reset!==dut.retained.nic.core.supervisor.transport_reset ||
       dut.retained.nic.core.nic.quiesce!==dut.retained.nic.core.supervisor.quiesce ||
       dut.retained.nic.core.nic.host_abort_ticket!==dut.retained.nic.core.supervisor.host_abort_ticket ||
       dut.retained.nic.core.supervisor.rst!==rst)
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
    if(dut.retained.command_valid&&dut.retained.command_ready)begin
        ck(dut.retained.command===expected_admin_req,"actual owner to CDC key correspondence");
        owner_wire_takes++;
    end
    if(dut.retained.response_valid&&dut.retained.response_ready)begin
        ck(expected_admin_rsp_valid&&dut.retained.response===expected_admin_rsp,"actual CDC to owner response correspondence");
        owner_wire_replies++;
    end
end
always @(posedge clk)if(!rst)begin
    if(dut.retained.nic.admin_valid&&dut.retained.nic.admin_ready)begin
        ck({dut.retained.nic.admin_epoch,dut.retained.nic.admin_id,dut.retained.nic.admin_arg,dut.retained.nic.admin_op}===expected_admin_req,"exact admin request bundle");
        destination_takes++;
    end
    if(dut.retained.nic.admin_rsp_valid&&dut.retained.nic.admin_rsp_ready)begin
        expected_admin_rsp={dut.retained.nic.admin_rsp_epoch,dut.retained.nic.admin_rsp_id,dut.retained.nic.admin_rsp_arg,dut.retained.nic.admin_rsp_next_epoch,
            dut.retained.nic.admin_rsp_op,dut.retained.nic.admin_rsp_result,dut.retained.nic.admin_rsp_status,dut.retained.nic.admin_rsp_session,dut.retained.nic.admin_rsp_ticket};
        expected_admin_rsp_valid=1;destination_replies++;
    end
end

integer bus_transactions=0,view_captures=0;
reg[31:0] got;
reg[863:0] driver_view;
reg[396:0] driver_response;
function automatic [863:0] observed_snapshot();
    return {19'b0,view_response,29'b0,view_key,27'b0,ingress_locked,view_response_valid,view_state,last_id,view_generation,view_lifetime};
endfunction
task current_access;
    lease_lifetime=trusted_lifetime;lease_generation=trusted_generation;
endtask
task bus_ack;
    @(negedge a_clk);bus_req_valid=0;bus_rsp_ready=1;atick();
    ck(!bus_rsp_valid,"one relative reply retired");@(negedge a_clk);bus_rsp_ready=0;
endtask
task bus_request(input bit wr,input[5:0] off,input[31:0] data,input bit err,input bit hold_reply=0);
    @(negedge a_clk);bus_req_valid=0;bus_rsp_ready=0;atick();
    @(negedge a_clk);bus_req_valid=1;bus_req_write=wr;bus_req_offset=off;bus_req_wdata=data;bus_req_byteenable=15;#1;
    ck(bus_req_ready,"authorized relative request ready");atick();
    ck(bus_rsp_valid&&bus_rsp_error==err,"relative bus expected result");
    got=bus_rsp_rdata;bus_transactions++;
    @(negedge a_clk);bus_req_valid=0;
    if(!hold_reply)bus_ack();
endtask
task wr(input[5:0] off,input[31:0] data,input bit err=0);bus_request(1,off,data,err);endtask
task capture_view;
    reg[863:0] exp;
    exp=observed_snapshot();wr(0,1);
    for(integer i=0;i<27;i++)begin
        bus_request(0,6'h20+i,0,0);
        driver_view[32*i+:32]=got;
        ck(got===exp[32*i+:32],"exact actual frozen reconciliation view");
    end
    view_captures++;
endtask
task stage_offer(input [63:0] e,arg,last,input [2:0] op,input bit fail,input bit hold_reply=0);
    reg[223:0] w;
    w={29'b0,op,last,arg,e};wr(0,2);
    for(integer i=6;i>=0;i--)wr(6'h10+i,w[i*32+:32]);
    bus_request(1,0,4,fail,hold_reply);
endtask
task admin_send(input [63:0] e,input [2:0] op,input [63:0] arg);
    current_access();capture_view();
    ck(driver_view[194:192]==0,"driver saw IDLE");
    expected_admin_req={e,driver_view[191:128]+64'd1,arg,op};expected_admin_rsp_valid=0;
    stage_offer(e,arg,driver_view[191:128],op,0,1);
    ck(view_state==1&&view_key===expected_admin_req,"actual staged submit allocated one immutable key");
endtask
task admin_receive(input [63:0] e,input [2:0] op,input [63:0] arg,input [1:0] result,input [63:0] next_e);
    int n;n=0;
    if(bus_rsp_valid)bus_ack();
    while(!view_response_valid||view_state!=3)begin atick();n++;if(n>300)$fatal(1,"check %0d: actual owner reply timeout",checks);end
    ck(expected_admin_rsp_valid&&view_response===expected_admin_rsp,"actual owner retained response");
    ck(!ingress_fence&&service_authorized,"protected service may observe");
    current_access();capture_view();driver_response=driver_view[844:448];
    ck(driver_response===expected_admin_rsp,"driver response exactly captured");
    ck(driver_response[396:333]==e&&driver_response[332:269]==expected_admin_req[130:67]&&driver_response[268:205]==arg&&
       driver_response[140:138]==op&&driver_response[137:136]==result&&driver_response[204:141]==next_e,
       "driver read verified actual keyed NIC verdict");
    epoch_cache=driver_response[204:141];admin_ops++;
endtask
task stage_retire(input [194:0] key,input bit fail);
    reg[223:0] w;
    w={29'b0,key};wr(0,3);
    for(integer i=0;i<7;i++)wr(6'h10+i,w[i*32+:32]);
    wr(0,4,fail);
endtask
task admin_retire;
    reg[396:0] held;
    current_access();capture_view();held=driver_view[844:448];
    ck(driver_view[194:192]==3&&held==view_response,"driver captured retained reply before retire");
    stage_retire(driver_view[418:224],0);
    ck(view_state==0&&view_response_valid&&view_response==held,"exact MMIO retirement retained actual history");
endtask
task admin_post(input [63:0] e,input [2:0] op,input [63:0] arg,input [1:0] result,input [63:0] next_e);
    admin_send(e,op,arg);admin_receive(e,op,arg,result,next_e);
endtask
task discover(input [63:0] expected);
    admin_post(0,0,0,2,expected);ck(driver_response[332:269]!=0,"nonzero ID through bus snapshot");admin_retire();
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
    ck(!active&&!h_req_ready&&!h_rsp_valid&&stop&&transport_reset&&!dut.retained.nic.admin_valid,"qualified hardware loss mask");
    repeat(4)tick();ck(dut.retained.nic.admin_live_epoch==e+1,"one epoch per hardware loss (test-only observation)");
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
    repeat(5)tick();@(negedge clk);rst=0;ingress_fence=0;service_authorized=1;configure(1514);
    descriptor(16'h4000,16'h4000,1);
    for(int i=0;i<16384;i++)ram_expected[i]=pattern(i);
    for(int i=0;i<8192;i++)cpu(1,1,16,{ram_expected[2*i+1],ram_expected[2*i]},0,0);
    cpu(1,0,7,16'h7f,0,0);
    current_access();discover(2);open_new(64'h100000001);
    // Independent protected-service withdrawal, without a raw HPS reset.
    // Accepted NIC session stays intact, but partial stage and old lease
    // are fenced before a replacement can write.
    begin : admin_service_replace
        reg[63:0] old_gen,old_id;
        current_access();old_gen=view_generation;old_id=last_id;
        wr(0,2);wr(6'h10,32'h87654321);
        @(negedge a_clk);service_authorized=0;#1;
        ck(!bus_req_ready&&!bus_rsp_valid&&dut.owner_fence,"trusted service stop immediately fences");
        repeat(3)atick();
        ck(view_generation==old_gen+1&&last_id==old_id&&active&&active_session==sid,
           "admin service replacement advances generation not packet session");
        @(negedge a_clk);service_authorized=1;repeat(2)atick();
        ck(!bus_req_ready&&!bus_rsp_valid,"old lease remains rejected");
        current_access();repeat(2)atick();
        bus_request(0,1,0,0);ck(got==0,"partial staging and snapshot cleared");
        wr(0,4,1);ck(last_id==old_id,"partial stage cannot replay");
    end
    // Actual RX and immutable full TX snapshot, no network external.
    receive_frame(SEQ);
    for(int i=0;i<68;i++)ram_expected[16'h600+i]=packet[i];
    cpu(0,0,7,0,0,1);cpu(1,0,7,1,0,0);
    cpu(1,0,0,16'h26,0,0);for(int i=0;i<4700;i++)tick();
    view(3,{16'b0,16'd1514,64'd1});
    descriptor(16'h4000,1514,1);
    for(int i=0;i<757;i++)begin cpu(1,1,16,16'h5aa5,0,0);ram_expected[2*i]=8'ha5;ram_expected[2*i+1]=8'h5a;end
    cpu(1,0,7,16'h40,0,0);
    for(int i=0;i<1514;i++)begin
        send(1,tx_payload(0,1,i,0),1);
        view(4,{8'b0,pattern(i),16'(i),64'd1});txbytes++;
    end
    send(1,tx_payload(1,1,0,0),1);ck(host_pending&&!nic_drained,"byte release distinct from TX completion");
    send(1,tx_payload(2,1,0,1),1);
    cpu(0,0,7,0,0,2);ck(irq&&nic_drained,"actual TX IRQ");cpu(1,0,7,2,0,0);
    descriptor(16'h4000,16'h4000,0);
    for(int i=0;i<8192;i++)cpu(0,1,16,0,0,{ram_expected[2*i+1],ram_expected[2*i]});scans++;
    // A held ordinary reply blocks a normal stop proof.
    post(7,sid,tok[0]+1,0,16'hcafe,0);await_reply(7,sid,tok[0]+1,0,16'hcafe,0,0,0);
    admin(1,0,0);repeat(12)begin tick();ck(!stopped&&!drained&&h_rsp_valid,"ordinary held reply blocks stop");end
    retire();wait_stopped();ck(drained,"complete stop");admin(6,0,0);wait_host_ready();
    // Pending actual second TX survives HPS reset and lost SUBMIT ack.
    cpu(1,0,5,60,0,0);cpu(1,0,6,0,0,0);cpu(1,0,0,16'h26,0,0);
    for(int i=0;i<250;i++)tick();
    view(3,{16'b0,16'd60,64'd2});send(1,tx_payload(0,2,0,0),1);
    view_begin(4);view_read(4,{8'b0,8'ha5,16'b0,64'd2});
    ck(host_pending&&host_ticket==2,"actual TX ticket retained");
    begin : lost_accept
        logic[63:0] old_epoch,old_id,old_gen;
        old_epoch=epoch_cache;old_id=last_id+1;old_gen=view_generation;
        admin_send(old_epoch,4,2);
        // No bus ack. Owner accepted, admin clock stops before CDC take.
        a_clock_on=0;ck(view_state==1&&last_id==old_id&&bus_rsp_valid,"unacknowledged accepted owner command");
        transport_loss();
        ck(view_state==1&&last_id==old_id&&view_generation==old_gen&&host_pending&&host_ticket==2,
           "queued command and real TX retained with halted admin clock");
        ck(!bus_rsp_valid&&!bus_req_ready&&bus_rsp_rdata==0,"fence masks unacknowledged bus result");
        a_clock_on=1;repeat(3)atick();
        ck(view_generation==old_gen+1&&!bus_req_ready&&!bus_rsp_valid,"old lease blocked after sampled fence");
        @(negedge a_clk);ingress_fence=0;repeat(2)atick();
        ck(!bus_req_ready&&!bus_rsp_valid,"old generation still blocked");
        current_access();repeat(2)atick();
        admin_receive(old_epoch,4,2,2,old_epoch+1);
        ck(host_pending&&host_ticket==2,"old epoch actual STALE abort does not retire ticket");
        admin_retire();
        // Historical expected-last replay cannot allocate new ID.
        stage_offer(old_epoch,2,old_id-1,4,1);
        ck(last_id==old_id&&view_state==0,"historical offer rejected");
    end
    // Actual fresh proof remains an independent external signal.
    admin(4,2,1);admin(5,64'h200000001,1);
    proof();admin(4,64'h100000002,1);
    begin : wait_abort
        int n;n=0;while(!host_abort_ready)begin tick();ck(!active&&!drained,"ticket fences open");n++;if(n>9000)$fatal(1,"check %0d: abort not ready",checks);end
    end
    admin(4,2,0);wait_drain();ck(!host_pending&&drained&&!active,"actual exact abort drains ticket");
    open_new(64'h200000001);
    // Packet service loss after a returned status is independent of admin
    // ingress; captured old response remains coherent for reconciliation.
    admin_post(epoch_cache,0,0,0,epoch_cache);
    begin : held_status
        reg[863:0] old_snapshot;
        old_snapshot=driver_view;
        @(negedge clk);service_loss=1;wait_loss(1);repeat(4)tick();
        for(integer i=0;i<27;i++)begin bus_request(0,6'h20+i,0,0);ck(got==old_snapshot[32*i+:32],"immutable old captured status during packet loss");end
        @(negedge clk);service_loss=0;wait_loss(0);wait_stopped();
        admin_retire();discover(epoch_cache+1);
    end
    ck(destination_takes==admin_ops&&destination_replies==admin_ops&&owner_allocations==admin_ops&&
       owner_wire_takes==admin_ops&&owner_wire_replies==admin_ops,"one exact actual wire command/result per MMIO accepted offer");
    $display("PASS protected admin MMIO actual retained NIC %0d checks, %0d ordinary ops, %0d admin ops, %0d bus transactions, %0d captured views, %0d TX bytes, %0d RX frame, %0d full SRAM scans",checks,ops,admin_ops,bus_transactions,view_captures,txbytes,rxframes,scans);
    $display("PASS %0d privileged wire correspondence samples; %0d owner allocations %0d takes %0d replies",wire_checks,owner_allocations,owner_wire_takes,owner_wire_replies);
    $finish;
end
initial begin #100000000;$fatal(1,"check %0d: watchdog",checks);end
endmodule
