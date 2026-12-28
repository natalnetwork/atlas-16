`timescale 1ns/1ps
// Actual five-lane NIC under independent clocks, with stop/loss fencing.
module tb_ne2000_mmio_frontend;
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
wire loss=dut.admin.retained.loss;
wire offer_valid=dut.admin.offer_valid,offer_ready=dut.admin.offer_ready;
wire [63:0] view_lifetime=dut.admin.view_lifetime,view_generation=dut.admin.view_generation,last_id=dut.admin.last_id;
wire [2:0] view_state=dut.admin.view_state;
wire [194:0] view_key=dut.admin.view_key;
wire [396:0] view_response=dut.admin.view_response;
wire view_response_valid=dut.admin.view_response_valid,ingress_locked=dut.admin.ingress_locked;
integer a_half=11;logic a_clock_on=1;
wire a_cmd_ready=offer_ready,a_rsp_valid=view_state==3&&!rst,a_drained=view_state==0&&!rst;
wire [63:0] a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_session,a_rsp_ticket;
logic [63:0] epoch_cache=0;
wire [2:0] a_rsp_op;
wire [1:0] a_rsp_result;
wire [7:0] a_rsp_status;
assign {a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_op,a_rsp_result,
        a_rsp_status,a_rsp_session,a_rsp_ticket}=view_response;
wire stop=dut.admin.retained.nic.core.stop,transport_reset=dut.admin.retained.nic.core.transport_reset;
integer admin_ops=0;

wire h_drained; wire stopped=dut.admin.retained.nic.core.stopped,nic_drained=dut.admin.retained.nic.core.nic_drained;
integer h_half=7;
logic h_clock_on=1;
wire active=dut.admin.retained.nic.core.active,drained=dut.admin.retained.nic.core.drained;
wire [63:0] active_session=dut.admin.retained.nic.core.active_session;
logic h_ingress_fence=1,h_service_authorized=0;
logic [63:0] h_lease_token=64'h1111222233334444,h_authorized_session=0;
logic h_bus_req_valid=0,h_bus_req_write=0,h_bus_rsp_ready=0;
logic [5:0] h_bus_req_offset=0;
logic [31:0] h_bus_req_wdata=0;
logic [3:0] h_bus_req_byteenable=15;
wire h_bus_req_ready,h_bus_rsp_valid,h_bus_rsp_error;
wire [31:0] h_bus_rsp_rdata;
wire h_req_ready=dut.h_req_ready,h_rsp_valid=dut.h_rsp_valid;
wire host_fault;
reg [185:0] observed_host_reply;
wire [2:0] h_rsp_lane=observed_host_reply[185:183];
wire [63:0] h_rsp_session=observed_host_reply[182:119],h_rsp_token=observed_host_reply[118:55];
wire [3:0] h_rsp_op=observed_host_reply[54:51];
wire [15:0] h_rsp_index=observed_host_reply[50:35];
wire h_rsp_accepted=observed_host_reply[34];
wire [31:0] h_rsp_data=observed_host_reply[33:2];
wire [1:0] h_rsp_result=observed_host_reply[1:0];
wire host_pending=dut.admin.retained.nic.core.host_pending,host_abort_ready=dut.admin.retained.nic.core.host_abort_ready;
wire [63:0] host_ticket=dut.admin.retained.nic.core.host_ticket;
logic req_valid=0,req_write=0,req_word=0,rsp_ready=0;
logic [4:0] req_port=0;
logic [15:0] req_wdata=0;
wire req_ready,rsp_valid,rsp_error,irq;
wire [15:0] rsp_rdata;
atlas_ne2000_mmio_frontend #(.SOURCE_IDLE_CYCLES(16384)) dut(
    .a_ingress_fence(ingress_fence),.a_service_authorized(service_authorized),
    .a_lease_lifetime(lease_lifetime),.a_lease_generation(lease_generation),
    .a_bus_req_valid(bus_req_valid),.a_bus_req_write(bus_req_write),.a_bus_req_offset(bus_req_offset),
    .a_bus_req_wdata(bus_req_wdata),.a_bus_req_byteenable(bus_req_byteenable),.a_bus_req_ready(bus_req_ready),
    .a_bus_rsp_valid(bus_rsp_valid),.a_bus_rsp_error(bus_rsp_error),.a_bus_rsp_rdata(bus_rsp_rdata),.a_bus_rsp_ready(bus_rsp_ready),.*);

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
    if(dut.admin.retained.nic.core.supervisor.open_accepted!==dut.admin.retained.nic.core.nic.open_accepted ||
       dut.admin.retained.nic.core.supervisor.host_abort_accepted!==dut.admin.retained.nic.core.nic.host_abort_accepted ||
       dut.admin.retained.nic.core.supervisor.drained!==dut.admin.retained.nic.core.nic.drained ||
       dut.admin.retained.nic.core.nic.peer_reset_confirmed!==dut.admin.retained.nic.core.supervisor.peer_proof ||
       dut.admin.retained.nic.core.nic.transport_reset!==dut.admin.retained.nic.core.supervisor.transport_reset ||
       dut.admin.retained.nic.core.nic.quiesce!==dut.admin.retained.nic.core.supervisor.quiesce ||
       dut.admin.retained.nic.core.nic.host_abort_ticket!==dut.admin.retained.nic.core.supervisor.host_abort_ticket ||
       dut.admin.retained.nic.core.supervisor.rst!==rst)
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
    if(dut.admin.retained.command_valid&&dut.admin.retained.command_ready)begin
        ck(dut.admin.retained.command===expected_admin_req,"actual owner to CDC key correspondence");
        owner_wire_takes++;
    end
    if(dut.admin.retained.response_valid&&dut.admin.retained.response_ready)begin
        ck(expected_admin_rsp_valid&&dut.admin.retained.response===expected_admin_rsp,"actual CDC to owner response correspondence");
        owner_wire_replies++;
    end
end
always @(posedge clk)if(!rst)begin
    if(dut.admin.retained.nic.admin_valid&&dut.admin.retained.nic.admin_ready)begin
        ck({dut.admin.retained.nic.admin_epoch,dut.admin.retained.nic.admin_id,dut.admin.retained.nic.admin_arg,dut.admin.retained.nic.admin_op}===expected_admin_req,"exact admin request bundle");
        destination_takes++;
    end
    if(dut.admin.retained.nic.admin_rsp_valid&&dut.admin.retained.nic.admin_rsp_ready)begin
        expected_admin_rsp={dut.admin.retained.nic.admin_rsp_epoch,dut.admin.retained.nic.admin_rsp_id,dut.admin.retained.nic.admin_rsp_arg,dut.admin.retained.nic.admin_rsp_next_epoch,
            dut.admin.retained.nic.admin_rsp_op,dut.admin.retained.nic.admin_rsp_result,dut.admin.retained.nic.admin_rsp_status,dut.admin.retained.nic.admin_rsp_session,dut.admin.retained.nic.admin_rsp_ticket};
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
    @(negedge clk);ingress_fence=1;h_ingress_fence=1;h_service_authorized=0;#1;hps_reset_active=1;#2;hps_reset_active=0;
    wait_loss(1);#1;
    ck(!active&&!h_req_ready&&!h_rsp_valid&&stop&&transport_reset&&!dut.admin.retained.nic.admin_valid,"qualified hardware loss mask");
    repeat(4)tick();ck(dut.admin.retained.nic.admin_live_epoch==e+1,"one epoch per hardware loss (test-only observation)");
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
    sid=e;
    // Test-only trusted provision after actual accepted admin OPEN.
    @(negedge h_clk);h_authorized_session=e;h_lease_token++;h_service_authorized=1;h_ingress_fence=0;repeat(3)htick();
    if(dut.packet_adapter.state==4)h_write(0,7,0);
    admin(6,0,0);wait_host_ready();
    for(int i=0;i<5;i++)tok[i]=64'h100000000*(i+1);
endtask

reg[31:0] h_got;
reg[182:0] driver_packet_request;
reg[191:0] driver_req_words,driver_rsp_words;
integer packet_bus_ops=0,packet_accepts=0,packet_releases=0;
always @(posedge h_clk)if(!rst)begin
    if(dut.h_req_valid&&dut.h_req_ready)packet_accepts++;
    if(dut.h_rsp_valid&&dut.h_rsp_ready)packet_releases++;
end
task h_access(input bit wr,input[5:0] off,input[31:0] data,input bit err);
    @(negedge h_clk);h_bus_req_valid=0;h_bus_rsp_ready=0;htick();
    @(negedge h_clk);h_bus_req_valid=1;h_bus_req_write=wr;h_bus_req_offset=off;h_bus_req_wdata=data;h_bus_req_byteenable=15;#1;
    ck(h_bus_req_ready,"trusted fresh ordinary relative request");
    htick();ck(h_bus_rsp_valid&&h_bus_rsp_error===err,"ordinary bus expected result");
    h_got=h_bus_rsp_rdata;packet_bus_ops++;
    @(negedge h_clk);h_bus_req_valid=0;h_bus_rsp_ready=1;htick();ck(!h_bus_rsp_valid,"ordinary bus reply retired");
    @(negedge h_clk);h_bus_rsp_ready=0;
endtask
task h_write(input[5:0] off,input[31:0] val,input bit err=0);h_access(1,off,val,err);endtask
task h_stage(input bit ack,input[182:0] key);
    reg[191:0] w;
    w={9'b0,key};h_write(0,ack?4:1);
    for(integer i=5;i>=0;i--)h_write(6'h10+i,w[i*32+:32]);
endtask
task post(input int lane,input [63:0] s,t,input [3:0] op,input [15:0] index,input [31:0] data);
    // Source session mismatches are rejected locally by adapter, not
    // sent to NIC. Other lane/token/op checks remain real NIC logic.
    driver_packet_request={3'(lane),s,t,op,index,data};
    h_stage(0,driver_packet_request);h_write(0,2,s!=h_authorized_session);
endtask
task wait_reply_valid;
    int n;n=0;
    begin : wait_state
        forever begin
            h_access(0,1,0,0);
            if(h_got[17:15]==2)disable wait_state;
            n++;if(n>100)$fatal(1,"check %0d: ordinary bus live reply timeout",checks);
        end
    end
    h_write(0,3);
    h_access(0,6'h20,0,0);ck(h_got==26,"captured exact ordinary response"); // state2 + valid8 + history16
    for(integer i=0;i<6;i++)begin
        h_access(0,6'h21+i,0,0);driver_req_words[i*32+:32]=h_got;
        h_access(0,6'h27+i,0,0);driver_rsp_words[i*32+:32]=h_got;
    end
    observed_host_reply=driver_rsp_words[185:0];#1;
    ck(driver_req_words=={9'b0,driver_packet_request}&&driver_rsp_words[191:186]==0&&h_rsp_valid&&
        observed_host_reply==dut.h_rsp_payload,"exact coherent actual ordinary reply through MMIO");
endtask
task await_reply(input int lane,input [63:0] s,t,input [3:0] op,input [15:0] index,input bit ok,input [31:0] data,input [1:0] code);
    wait_reply_valid();
    ck(h_rsp_lane==lane&&h_rsp_session==s&&h_rsp_token==t&&h_rsp_op==op&&h_rsp_index==index&&
        h_rsp_accepted==ok&&h_rsp_data==data&&h_rsp_result==code&&!h_req_ready&&!h_drained&&!host_fault,
        $sformatf("actual ordinary lane %d op %d index %h verdict expected %b %h %d actual %b %h %d ready %b drained %b fault %b, s=%h t=%h",lane,op,index,ok,data,code,h_rsp_accepted,h_rsp_data,h_rsp_result,h_req_ready,h_drained,host_fault,h_rsp_session,h_rsp_token));ops++;
endtask
task retire;
    int n;n=packet_releases;
    h_stage(1,driver_req_words[182:0]);h_write(0,5);
    ck(!h_rsp_valid&&h_drained&&packet_releases==n+1,"one exact MMIO ACK releases actual mailbox");
endtask
task cmd(input int lane,input[63:0] s,t,input[3:0] op,input[15:0] idx,input[31:0] data,input bit ok,input[31:0] reply,input[1:0] code);
    post(lane,s,t,op,idx,data);
    if(s!=h_authorized_session)begin ck(!ok&&!h_rsp_valid,"old session rejected before wire");ops++;end
    else begin await_reply(lane,s,t,op,idx,ok,reply,code);retire();end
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
    repeat(5)tick();@(negedge clk);rst=0;ingress_fence=0;service_authorized=1;configure(60);
    descriptor(16'h4000,16'h4000,1);
    for(int i=0;i<16384;i++)ram_expected[i]=pattern(i);
    for(int i=0;i<8192;i++)cpu(1,1,16,{ram_expected[2*i+1],ram_expected[2*i]},0,0);
    cpu(1,0,7,16'h7f,0,0);
    current_access();discover(2);open_new(64'h100000001);
    // Independent fence alone (authorization remains high) clears an
    // incomplete stage, but cannot create or retire a real NIC command.
    h_write(0,1);h_write(6'h10,32'h12345678);
    @(negedge h_clk);h_ingress_fence=1;#1;
    ck(!h_bus_req_ready&&!h_bus_rsp_valid&&h_drained,"ordinary fence masks access even with authorization high");
    repeat(3)htick();@(negedge h_clk);h_ingress_fence=0;repeat(3)htick();
    h_write(0,2,1);ck(h_drained,"fenced partial stage cannot reach real mailbox");
    // Both independent protected services operate the real NIC.
    receive_frame(SEQ);
    for(int i=0;i<68;i++)ram_expected[16'h600+i]=packet[i];
    cpu(0,0,7,0,0,1);cpu(1,0,7,1,0,0);
    cpu(1,0,0,16'h26,0,0);for(int i=0;i<300;i++)tick();
    view(3,{16'b0,16'd60,64'd1});
    descriptor(16'h4000,60,1);
    for(int i=0;i<30;i++)begin cpu(1,1,16,16'h5aa5,0,0);ram_expected[2*i]=8'ha5;ram_expected[2*i+1]=8'h5a;end
    cpu(1,0,7,16'h40,0,0);
    for(int i=0;i<60;i++)begin
        send(1,tx_payload(0,1,i,0),1);view(4,{8'b0,pattern(i),16'(i),64'd1});txbytes++;
    end
    send(1,tx_payload(1,1,0,0),1);send(1,tx_payload(2,1,0,1),1);
    cpu(0,0,7,0,0,2);ck(irq&&nic_drained,"actual TX complete");cpu(1,0,7,2,0,0);
    descriptor(16'h4000,16'h4000,0);
    for(int i=0;i<8192;i++)cpu(0,1,16,0,0,{ram_expected[2*i+1],ram_expected[2*i]});scans++;
    // Ordinary readout has been taken but not yet explicitly released.
    // Independent admin stop must remain pending, even on local
    // ordinary authorization withdrawal, not infer drained from a view.
    post(7,sid,tok[0]+1,0,16'hcafe,0);
    await_reply(7,sid,tok[0]+1,0,16'hcafe,0,0,0);
    @(negedge h_clk);h_service_authorized=0;#1;
    ck(!h_bus_req_ready&&!h_bus_rsp_valid&&h_rsp_valid&&!h_drained,"ordinary access withdrawn but real mailbox held");
    admin(1,0,0);
    repeat(20)begin tick();ck(!stopped&&!drained&&h_rsp_valid,"unacknowledged ordinary result blocks admin stop");end
    @(negedge h_clk);h_service_authorized=1;h_lease_token++;repeat(3)htick();
    await_reply(7,sid,tok[0]+1,0,16'hcafe,0,0,0);retire();wait_stopped();ck(drained,"exact ACK permits stop");
    admin(6,0,0);wait_host_ready();
    // Accepted, unread mailbox result loses the ordinary transport.
    post(7,sid,tok[0]+2,0,16'hbabe,0);wait_reply_valid();
    ck(h_rsp_valid&&!h_drained,"actual ordinary response held before loss");
    transport_loss();repeat(6)htick();
    begin : wait_lost
        int n;n=0;
        while(dut.packet_adapter.state!=4)begin htick();n++;if(n>100)$fatal(1,"check %0d: local transport loss recovery timeout",checks);end
    end
    ck(!h_bus_rsp_valid&&!h_bus_req_ready,"ordinary fence prevents stale bus access");
    @(negedge a_clk);ingress_fence=0;current_access();repeat(2)atick();
    discover(epoch_cache+1);
    // Same trusted session cannot clear local ambiguity, even if former
    // mailbox now empty. External proof and actual greater OPEN needed.
    @(negedge h_clk);h_ingress_fence=0;h_service_authorized=1;h_lease_token++;repeat(3)htick();
    h_write(0,7,1);ck(dut.packet_adapter.state==4,"old session cannot recover");
    open_new(64'h200000001);
    ck(dut.packet_adapter.state==0,"greater actual session recovers local lost bookkeeping");
    cmd(0,64'h100000001,tok[0]+1,0,0,0,0,0,0);
    cmd(7,sid,tok[0]+1,0,7,0,0,0,0);
    ck(packet_accepts==packet_releases+1,"one ambiguous ordinary owner never falsely ACKed");
    ck(destination_takes==admin_ops&&destination_replies==admin_ops&&owner_allocations==admin_ops&&owner_wire_takes==admin_ops&&owner_wire_replies==admin_ops,"exact independent actual admin ownership");
    $display("PASS dual protected MMIO actual NIC %0d checks, %0d ordinary ops, %0d admin ops, %0d ordinary bus ops, %0d admin bus ops, %0d packet takes %0d releases, %0d TX bytes, %0d RX, %0d full scans",checks,ops,admin_ops,packet_bus_ops,bus_transactions,packet_accepts,packet_releases,txbytes,rxframes,scans);
    $finish;
end
initial begin #150000000;$fatal(1,"check %0d: watchdog",checks);end
endmodule
