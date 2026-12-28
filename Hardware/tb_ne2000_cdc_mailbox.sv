`timescale 1ns/1ps
module tb_ne2000_cdc_mailbox #(parameter int HH=5,DH=7,ROUNDS=256);
logic h_clk=0,d_clk=0,h_run=1,d_run=1,reset=0,h_stop=0;
always begin #HH;if(h_run)h_clk=~h_clk;end
initial begin #3;forever begin #DH;if(d_run)d_clk=~d_clk;end end
logic h_req_valid=0,h_rsp_ready=0,d_req_ready=0,d_rsp_valid=0;
logic [182:0] h_req_payload=0;
logic [185:0] d_rsp_payload=0;
wire h_req_ready,h_rsp_valid,d_req_valid,d_rsp_ready,h_drained,d_drained;
wire [185:0] h_rsp_payload;
wire [182:0] d_req_payload;
atlas_ne2000_cdc_mailbox dut(.*);
int checks=0,host_req_count=0,peer_req_count=0,peer_rsp_count=0,host_rsp_count=0,completed=0;
logic [182:0] original;
logic [185:0] expected;
task ck(input logic ok,input string msg);
    checks++;if(ok!==1'b1)$fatal(1,"check %0d: %s",checks,msg);
endtask
always @(posedge h_clk)if(!reset)begin
    if(h_req_valid&&h_req_ready)host_req_count++;
    if(h_rsp_valid&&h_rsp_ready)host_rsp_count++;
end
always @(posedge d_clk)if(!reset)begin
    if(d_req_valid&&d_req_ready)peer_req_count++;
    if(d_rsp_valid&&d_rsp_ready)peer_rsp_count++;
end
function automatic [182:0] rand_req;
    rand_req={$urandom,$urandom,$urandom,$urandom,$urandom,$urandom};
endfunction
function automatic [185:0] response(input [182:0] data);
    response={3'b101,~data};
endfunction
task wait_host_ready;
    int n;n=0;
    while(!h_req_ready)begin @(negedge h_clk);n++;
        if(n>300)$fatal(1,"check %0d: host up/ready timeout",checks);
    end
endtask
task wait_peer_request;
    int n;n=0;
    while(!d_req_valid)begin @(negedge d_clk);n++;
        if(n>300)$fatal(1,"check %0d: peer request timeout",checks);
    end
endtask
task wait_host_response;
    int n;n=0;
    while(!h_rsp_valid)begin @(negedge h_clk);n++;
        if(n>300)$fatal(1,"check %0d: host response timeout",checks);
    end
endtask
task post(input [182:0] data);
    @(negedge h_clk);wait_host_ready();
    h_req_payload=data;h_req_valid=1;
    @(posedge h_clk);#1;ck(!h_req_ready&&!h_drained,"host accepted owns slot");
    @(negedge h_clk);h_req_valid=0;h_req_payload=~data;
endtask
task peer_take(input [182:0] data,input int stalls);
    @(negedge d_clk);wait_peer_request();
    ck(!d_rsp_ready&&!d_drained,"peer not ready for early response");
    for(int n=0;n<stalls;n++)begin
        ck(d_req_valid&&d_req_payload==data&&!d_rsp_ready&&!d_drained,"held full request");
        @(negedge d_clk);
    end
    ck(d_req_payload==data,"exact captured all request bits");
    d_req_ready=1;@(posedge d_clk);#1;
    ck(!d_req_valid&&d_rsp_ready&&!d_drained,"peer request consumed exactly once");
    @(negedge d_clk);d_req_ready=0;
endtask
task peer_respond(input [185:0] data,input int stalls);
    @(negedge d_clk);
    repeat(stalls)begin ck(d_rsp_ready&&!d_req_valid&&!d_drained,"peer response pending");@(negedge d_clk);end
    d_rsp_payload=data;d_rsp_valid=1;
    ck(d_rsp_ready,"peer reply ready");
    @(posedge d_clk);#1;ck(!d_rsp_ready&&!d_req_valid,"peer reply consumed exactly once");
    @(negedge d_clk);d_rsp_valid=0;d_rsp_payload=~data;
endtask
task retire_host(input [185:0] data,input int stalls);
    @(negedge h_clk);wait_host_response();
    repeat(stalls)begin
        ck(h_rsp_valid&&h_rsp_payload==data&&!h_req_ready&&!h_drained,"held full response");
        @(negedge h_clk);
    end
    ck(h_rsp_valid&&h_rsp_payload==data&&!h_req_ready&&!h_drained,"exact response");
    h_rsp_ready=1;@(posedge h_clk);#1;
    ck(!h_rsp_valid&&h_drained,"host reply retired, drain true");
    @(negedge h_clk);h_rsp_ready=0;
endtask
task transact(input [182:0] data,input int a,b,c,input bit stop_busy);
    int hr,pr,ps,hs;
    hr=host_req_count;pr=peer_req_count;ps=peer_rsp_count;hs=host_rsp_count;
    post(data);
    if(stop_busy)h_stop=1;
    peer_take(data,a);
    peer_respond(response(data),b);
    retire_host(response(data),c);
    ck(host_req_count==hr+1&&peer_req_count==pr+1&&peer_rsp_count==ps+1&&host_rsp_count==hs+1,"one request and response across domains");
    if(stop_busy)begin
        ck(!h_req_ready&&h_drained,"stop does not cancel prior reply or hide drained");
        h_stop=0;#1;ck(h_req_ready,"admission resumes");
    end
    completed++;
endtask
task coordinated_reset;
    int h0,d0,hr0,dr0;
    h0=host_req_count;d0=peer_req_count;hr0=host_rsp_count;dr0=peer_rsp_count;
    reset=1;#1;
    ck(!h_req_ready&&!h_rsp_valid&&!d_req_valid&&!d_rsp_ready&&!h_drained&&!d_drained,"immediate reset masking");
    ck(h_rsp_payload==0&&d_req_payload==0,"masked data");
    h_req_valid=0;d_req_ready=0;h_rsp_ready=0;d_rsp_valid=0;
    #(HH+DH+5);reset=0;h_run=1;d_run=1;h_stop=0;
    wait_host_ready();
    repeat(8)@(negedge d_clk);
    ck(h_drained&&d_drained&&h_req_ready&&!d_req_valid&&!h_rsp_valid&&!d_rsp_ready,"both reset domains empty");
    ck(host_req_count==h0&&peer_req_count==d0&&host_rsp_count==hr0&&peer_rsp_count==dr0,"no replay on reset release");
endtask
initial begin
    // Common reset, NIC clock held stopped throughout assertion/release.
    d_run=0;#1;reset=1;#2;ck(!h_req_ready&&!d_req_valid,"initial reset");
    #(HH*5+2);reset=0;
    repeat(8)begin @(negedge h_clk);ck(!h_req_ready&&!h_drained,"host waits stopped remote reset-release proof");end
    d_run=1;wait_host_ready();
    repeat(4)@(negedge d_clk);ck(d_drained&&h_drained,"both running initialized");
    // Stopped receiver: host can post but cannot complete until peer clock runs.
    @(negedge d_clk);d_run=0;
    original=rand_req();post(original);
    repeat(9)begin @(negedge h_clk);ck(!h_rsp_valid&&!h_req_ready&&!h_drained,"request cannot be lost while peer clock stopped");end
    ck(d_drained,"destination local drain is not global drain while host request unseen");
    d_run=1;peer_take(original,3);
    // Stop host clock before peer publishes reply, then resume.
    @(negedge h_clk);h_run=0;peer_respond(response(original),2);
    repeat(9)@(negedge d_clk);ck(!d_req_valid&&!d_rsp_ready,"no phantom peer transaction");
    h_run=1;retire_host(response(original),2);completed++;
    for(int k=0;k<ROUNDS;k++)begin
        original=rand_req();
        transact(original,$urandom_range(0,8),$urandom_range(0,12),$urandom_range(0,14),k%17==0);
    end
    // Each loss phase: no auto-replay following coordinated reset.
    @(negedge d_clk);d_run=0;post(rand_req());coordinated_reset();
    original=rand_req();post(original);wait_peer_request();coordinated_reset();
    original=rand_req();post(original);peer_take(original,1);coordinated_reset();
    original=rand_req();post(original);peer_take(original,1);peer_respond(response(original),1);
    wait_host_response();ck(h_rsp_valid&&!h_drained,"lost held reply");coordinated_reset();
    // Both clocks can restart in either order. Host stop blocks admission after reset.
    @(negedge h_clk);h_run=0;reset=1;#2;reset=0;
    repeat(8)begin @(negedge d_clk);ck(!d_req_valid&&!d_rsp_ready&&!d_drained,"peer waits stopped host reset proof");end
    h_run=1;#1;wait_host_ready();
    h_stop=1;#1;ck(!h_req_ready&&h_drained,"inhibit blocks new admission");h_stop=0;
    transact({183{1'b1}},2,0,5,1);transact(0,0,4,0,0);
    $display("PASS coherent CDC %0d checks, %0d complete transactions, host request/reply %0d/%0d peer request/reply %0d/%0d clocks %0d/%0d",checks,completed,host_req_count,host_rsp_count,peer_req_count,peer_rsp_count,HH,DH);
    $finish;
end
initial begin #10000000;$fatal(1,"check %0d: watchdog",checks);end
endmodule
