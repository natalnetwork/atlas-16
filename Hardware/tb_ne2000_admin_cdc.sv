`timescale 1ns/1ps
module tb_ne2000_admin_cdc;
logic clk=0,a_clk=0,rst=1,loss=0,peer_reset_confirmed=0;
integer a_half=7;
logic a_clock_on=1,clk_on=1;
always #5 if(clk_on)clk=~clk;
always begin #(a_half);if(a_clock_on)a_clk=~a_clk;end
logic a_cmd_valid=0,a_rsp_ready=0;
wire a_cmd_ready,a_rsp_valid,a_drained;
logic [63:0] a_cmd_epoch=0,a_cmd_id=0,a_cmd_arg=0;
logic [2:0] a_cmd_op=0;
wire [63:0] a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_session,a_rsp_ticket;
wire [2:0] a_rsp_op;
wire [1:0] a_rsp_result;
wire [7:0] a_rsp_status;
wire admin_valid,admin_ready,admin_rsp_valid,admin_rsp_ready;
wire [63:0] admin_epoch,admin_id,admin_arg,admin_rsp_epoch,admin_rsp_id,admin_rsp_arg,
            admin_rsp_next_epoch,admin_rsp_session,admin_rsp_ticket;
wire [2:0] admin_op,admin_rsp_op;
wire [1:0] admin_rsp_result;
wire [7:0] admin_rsp_status;
wire stop,quiesce,transport_reset,peer_proof,open_valid,host_abort_valid,exhausted;
wire [63:0] epoch,open_session,host_abort_ticket;
logic stopped=1,drained=1,active=0,host_pending=0,open_ready=1,host_abort_ready=1;
logic [63:0] active_session=0,host_ticket=0;
wire open_accepted=open_valid&&open_ready;
wire host_abort_accepted=host_abort_valid&&host_abort_ready&&host_pending&&host_abort_ticket==host_ticket;
atlas_ne2000_admin_cdc transport(.*);
atlas_ne2000_supervisor supervisor(
 .clk(clk),.rst(rst),.loss(loss),.peer_reset_confirmed(peer_reset_confirmed),
 .cmd_valid(admin_valid),.cmd_ready(admin_ready),.cmd_epoch(admin_epoch),.cmd_id(admin_id),.cmd_arg(admin_arg),.cmd_op(admin_op),
 .rsp_valid(admin_rsp_valid),.rsp_ready(admin_rsp_ready),.rsp_epoch(admin_rsp_epoch),.rsp_id(admin_rsp_id),.rsp_arg(admin_rsp_arg),
 .rsp_next_epoch(admin_rsp_next_epoch),.rsp_op(admin_rsp_op),.rsp_result(admin_rsp_result),.rsp_status(admin_rsp_status),
 .rsp_session(admin_rsp_session),.rsp_ticket(admin_rsp_ticket),
 .epoch(epoch),.exhausted(exhausted),.stop(stop),.quiesce(quiesce),.transport_reset(transport_reset),.peer_proof(peer_proof),
 .open_valid(open_valid),.host_abort_valid(host_abort_valid),.open_session(open_session),.host_abort_ticket(host_abort_ticket),
 .stopped(stopped),.drained(drained),.active(active),.host_pending(host_pending),.open_ready(open_ready),.host_abort_ready(host_abort_ready),
 .active_session(active_session),.host_ticket(host_ticket),.open_accepted(open_accepted),.host_abort_accepted(host_abort_accepted));
integer checks=0,ops=0,accepted=0,reset_edges=0,abort_edges=0;
logic [396:0] expected_rsp;
logic [194:0] expected_req;
logic expected_valid=0;
task ck(input logic ok,input string why);
    checks++;if(ok!==1)$fatal(1,"check %0d: %s",checks,why);
endtask
always @(posedge clk) if(!rst)begin
    if(transport_reset)begin active<=0;active_session<=0;reset_edges<=reset_edges+1;end
    if(quiesce)begin active<=0;active_session<=0;end
    if(open_accepted)begin active<=1;active_session<=open_session;end
    if(host_abort_accepted)begin host_pending<=0;host_ticket<=0;drained<=1;abort_edges<=abort_edges+1;end
    if(admin_valid&&admin_ready)begin
        ck({admin_epoch,admin_id,admin_arg,admin_op}===expected_req,"exact request bundle");
        accepted<=accepted+1;
    end
    if(admin_rsp_valid&&admin_rsp_ready)begin
        expected_rsp<={admin_rsp_epoch,admin_rsp_id,admin_rsp_arg,admin_rsp_next_epoch,admin_rsp_op,
                       admin_rsp_result,admin_rsp_status,admin_rsp_session,admin_rsp_ticket};
        expected_valid<=1;
    end
end
task tick; @(posedge clk);#1;endtask
task atick; @(posedge a_clk);#1;endtask
task post(input [63:0] e,id,arg,input [2:0] op);
    int n;
    @(negedge a_clk);n=0;
    while(!a_cmd_ready)begin @(negedge a_clk);n++;if(n>100)$fatal(1,"check %0d: source ready timeout",checks);end
    expected_req={e,id,arg,op};expected_valid=0;
    a_cmd_epoch=e;a_cmd_id=id;a_cmd_arg=arg;a_cmd_op=op;a_cmd_valid=1;
    atick();ck(!a_cmd_ready&&!a_drained,"one accepted source slot");
    @(negedge a_clk);a_cmd_valid=0;
    a_cmd_epoch=~e;a_cmd_id=~id;a_cmd_arg=~arg;a_cmd_op=~op;
endtask
task response(input [63:0] e,id,arg,next_e,input [2:0] op,input [1:0] result);
    int n;
    n=0;while(!a_rsp_valid)begin atick();n++;if(n>200)$fatal(1,"check %0d: reply timeout",checks);end
    ck(expected_valid&&{a_rsp_epoch,a_rsp_id,a_rsp_arg,a_rsp_next_epoch,a_rsp_op,
             a_rsp_result,a_rsp_status,a_rsp_session,a_rsp_ticket}===expected_rsp,"full 397-bit captured response");
    ck(a_rsp_epoch==e&&a_rsp_id==id&&a_rsp_arg==arg&&a_rsp_next_epoch==next_e&&a_rsp_op==op&&a_rsp_result==result,
       "semantic key/result/epoch");
    ck(!a_cmd_ready&&!a_drained,"response retains ownership");
endtask
task retire;
    @(negedge a_clk);a_rsp_ready=1;atick();ck(!a_rsp_valid&&a_drained,"response retires");
    @(negedge a_clk);a_rsp_ready=0;ops++;
endtask
task transact(input [63:0] e,id,arg,next_e,input [2:0] op,input [1:0] result);
    post(e,id,arg,op);response(e,id,arg,next_e,op,result);retire();
endtask
task prove;
    @(negedge clk);peer_reset_confirmed=0;tick();
    @(negedge clk);peer_reset_confirmed=1;tick();
endtask
task lose;
    @(negedge clk);loss=1;repeat(3)tick();@(negedge clk);loss=0;tick();
endtask
logic [63:0] id=64'hfedcba9800000000;
initial begin
    repeat(4)tick();@(negedge clk);rst=0;
    transact(0,0,0,1,0,2);ck(a_rsp_status==0&&!active,"discovery has no effect");
    prove();
    id++;transact(1,id,64'h89abcdef01234567,1,5,0);
    ck(active&&active_session==64'h89abcdef01234567,"full session opened");
    id++;transact(1,id,0,1,6,0);ck(!stop,"run");
    // Fake NIC pending ticket to exercise both independently held snapshots.
    @(negedge clk);host_pending=1;host_ticket=64'h8123456789abcdef;drained=0;
    id++;post(1,id,0,0);response(1,id,0,1,0,0);
    ck(a_rsp_session==64'h89abcdef01234567&&a_rsp_ticket==64'h8123456789abcdef&&a_rsp_status[1:0]==3,"full actual snapshot");
    a_clock_on=0;lose();
    ck(epoch==2&&stop&&!active,"ordinary loss while admin source stopped");
    repeat(8)tick();a_clock_on=1;
    response(1,id,0,1,0,0);ck(a_rsp_session==64'h89abcdef01234567&&a_rsp_ticket==64'h8123456789abcdef,"held old snapshot");
    retire();
    transact(0,0,0,2,0,2);
    // Capture command while NIC clock paused, then assert loss before capture.
    @(negedge clk);clk_on=0;id++;post(2,id,0,3);
    loss=1;repeat(8)atick();ck(!a_rsp_valid&&!a_cmd_ready,"NIC clock stopped");
    clk_on=1;repeat(12)tick();
    ck(epoch==3&&transport.d_valid&&!admin_valid&&!transport.d_ready,"loss preserves queued offer and gates both handshake directions");
    @(negedge clk);loss=0;tick();response(2,id,0,3,3,2);retire();
    // Queued request now stale instead of deadlocked or replayed.
    ck(epoch==3&&host_pending&&host_ticket==64'h8123456789abcdef,"stale reset did not run");
    id++;transact(3,id,64'h8123456789abcdef,3,4,1);
    ck(host_pending&&abort_edges==0,"fresh proof still necessary");
    prove();id++;transact(3,id,64'h0123456789abcdef,3,4,1);
    id++;transact(3,id,64'h8123456789abcdef,3,4,0);ck(!host_pending&&abort_edges==1,"exact full-width ticket abort");
    // Wrong epoch with upper-bit difference and nontrivial fields.
    id++;transact(64'h100000003,id,64'hb6a5a5a5deadbeef,3,7,2);
    transact(0,0,0,3,0,2);
    // Loss begins after a command is accepted, before its reply is
    // captured by the destination mailbox; reply must still handshake.
    id++;post(3,id,0,0);
    wait(admin_rsp_valid);@(negedge clk);loss=1;repeat(3)tick();
    @(negedge clk);loss=0;
    response(3,id,0,3,0,0);retire();ck(epoch==4,"loss after command accepts");
    // The accepted reset reply survives the very reset it schedules.
    a_half=3;id++;post(4,id,0,3);a_clock_on=0;
    repeat(30)tick();ck(epoch==5&&stop,"explicit reset executed without admin clock");
    a_clock_on=1;response(4,id,0,5,3,0);retire();
    // Replayed same ID in new epoch is still stale; discovery did not consume it.
    transact(5,id,0,5,6,2);ck(stop,"old administrative ID did not release stop");
    // Exact full-width requests/replies across several ratios and key patterns.
    for(int i=0;i<90;i++)begin
        a_half=(i%3==0)?2:(i%3==1)?11:7;
        id++;transact(5,id,64'hf0e1d2c3b4a59687^(64'h1000100010001*i),5,7,1);
    end
    // High-entropy nonmatching epoch, ID, argument and op exercise all
    // packed fields without ever allowing stale commands to execute.
    for(int j=0;j<512;j++)begin
        logic [63:0] random_epoch,random_id,random_arg;
        logic [2:0] random_op;
        random_epoch={32'h80000000|$unsigned($random),$unsigned($random)};
        random_id={$unsigned($random),$unsigned($random)};
        random_arg={$unsigned($random),$unsigned($random)};
        random_op=3'(j);
        a_half=(j%3==0)?2:(j%3==1)?11:7;
        transact(random_epoch,random_id,random_arg,5,random_op,2);
        ck(epoch==5&&stop,"stale random command has no side effect");
    end
    id++;post(5,id,0,0);response(5,id,0,5,0,0);
    // Coordinated system reset masks both domains, not just ordinary mailbox.
    @(negedge clk);rst=1;#1;ck(!a_rsp_valid&&!a_cmd_ready&&!admin_valid&&!admin_rsp_ready,"system reset masks slots");
    repeat(5)tick();@(negedge clk);rst=0;
    transact(0,0,0,1,0,2);ck(epoch==1&&stop,"new coordinated lifetime");
    $display("PASS admin CDC %0d checks, %0d completed operations, %0d actual accepted commands, %0d exact aborts",checks,ops,accepted,abort_edges);$finish;
end
initial begin #5000000;$fatal(1,"check %0d: watchdog",checks);end
endmodule
