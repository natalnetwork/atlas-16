`timescale 1ns/1ps
// Controlled synchronous peer models actual snapshot pulse/held descriptor
// and separate guest pending ticket; no claim of actual NIC or external send.
module tb_ne2000_host_tx_guard;
  logic clk=0,rst=1,quiesce=0,peer_reset_confirmed=1,open_valid=0;
  logic [63:0] open_session=0,msg_session=0,msg_ticket=0;
  wire active,open_ready,open_accepted,open_rejected,match;
  wire [63:0] active_session;
  logic msg_valid=0,msg_ok=0,byte_ready=0;
  logic [1:0] msg_op=0;
  logic [15:0] msg_index=0;
  wire msg_ready,msg_accepted,msg_rejected,descriptor_valid,byte_valid,fault,drained;
  wire [63:0] descriptor_session,descriptor_ticket,byte_session,byte_ticket;
  wire [15:0] descriptor_length,byte_index;
  wire [7:0] byte_data;
  logic peer_pending=0,peer_cancel=0,peer_idle=1,peer_result_valid=0;
  logic [63:0] peer_ticket=0,peer_result_ticket=0;
  logic [15:0] peer_length=0;
  logic [1:0] peer_result=1;
  wire peer_result_ready;
  wire peer_read_req;
  wire [15:0] peer_read_index;
  logic peer_read_ready=1,peer_read_valid=0,peer_read_error=0,inject_error=0;
  logic [7:0] peer_read_byte=0;
  wire peer_complete_valid,peer_complete_ok;
  wire [63:0] peer_complete_ticket;
  logic peer_complete_ready=1,force_reject_completion=0;
  wire peer_complete_accepted=peer_complete_valid&&peer_complete_ready&&!force_reject_completion&&peer_pending&&!peer_cancel&&peer_complete_ticket==peer_ticket;
  wire peer_drained=peer_idle&&!peer_pending&&!peer_result_valid&&!peer_read_valid;
  atlas_ne2000_session_guard sg(.clk(clk),.rst(rst),.quiesce(quiesce),
    .local_drained(drained),.peer_reset_confirmed(peer_reset_confirmed),
    .open_valid(open_valid),.open_session(open_session),.open_ready(open_ready),
    .open_accepted(open_accepted),.open_rejected(open_rejected),.active(active),.active_session(active_session),
    .rx_session(64'b0),.tx_session(msg_session),.completion_session(64'b0),.rx_match(),.tx_match(match),.completion_match());
  atlas_ne2000_host_tx_guard dut(.session_active(active),.session_match(match),.*);
  always #5 clk=~clk;
  integer checks=0,reads=0,releases=0,completions=0;
  logic last_complete_ok=0;
  function automatic [7:0] pattern(input [15:0] idx);pattern=(idx*73)^(idx>>4)^8'hb5;endfunction
  task ck(input logic good,input string msg);
    if(good!==1'b1)$fatal(1,"check %0d: %s",checks,msg);checks=checks+1;
  endtask
  task tick;@(posedge clk);#1;endtask
  always @(posedge clk) begin
    if(rst||peer_cancel)begin peer_read_valid<=0;peer_pending<=0;peer_result_valid<=0;peer_idle<=1;end
    else begin
      peer_read_valid<=peer_read_req&&peer_read_ready&&peer_result_valid;
      if(peer_read_req&&peer_read_ready&&peer_result_valid)begin
        ck(peer_pending&&peer_read_index<peer_length,"peer read valid range");
        peer_read_byte<=pattern(peer_read_index);peer_read_error<=inject_error;reads=reads+1;
      end
      if(peer_result_valid&&peer_result_ready)begin peer_result_valid<=0;releases=releases+1;end
      if(peer_complete_accepted)begin
        ck(!peer_result_valid,"completion follows release");
        last_complete_ok<=peer_complete_ok;peer_pending<=0;peer_idle<=1;completions=completions+1;
      end
    end
  end
  task activate(input [63:0] key);
    @(negedge clk);open_valid=0;tick();@(negedge clk);open_valid=1;open_session=key;#1;
    ck(open_ready&&open_accepted,"open drained session");tick();@(negedge clk);open_valid=0;msg_session=key;
  endtask
  task create_frame(input [63:0] k,input integer n);
    @(negedge clk);peer_pending=1;peer_idle=0;peer_ticket=k;peer_result_ticket=k;peer_length=n;
    peer_result_valid=1;peer_result=1;tick();
    ck(descriptor_valid&&descriptor_length==n&&descriptor_ticket==k&&descriptor_session==msg_session,"held exact descriptor");
    @(negedge clk);msg_ticket=k;
  endtask
  task offer(input [1:0] op,input [15:0] idx,input bit ok,input integer verdict);
    @(negedge clk);msg_valid=1;msg_op=op;msg_index=idx;msg_ok=ok;#1;
    ck(msg_ready==(verdict!=0)&&msg_accepted==(verdict==1)&&msg_rejected==(verdict==2),$sformatf("offer op=%d idx=%d verdict=%d",op,idx,verdict));
    tick();@(negedge clk);msg_valid=0;
  endtask
  task consume(input [15:0] idx,input bit stall);
    integer i;
    for(i=0;i<8;i=i+1)begin
      if(byte_valid)i=8;else tick();
    end
    ck(byte_valid&&byte_index==idx&&byte_data==pattern(idx)&&byte_ticket==msg_ticket&&byte_session==msg_session,"ordered byte with identity");
    if(stall)begin repeat(3)begin tick();ck(byte_valid&&byte_data==pattern(idx)&&byte_index==idx,"held byte stable");end end
    @(negedge clk);byte_ready=1;tick();ck(!byte_valid,"one accepted byte");@(negedge clk);byte_ready=0;
  endtask
  task capture(input integer n);
    integer j;
    for(j=0;j<n;j=j+1)begin
      if(j%13==0)begin
        @(negedge clk);peer_read_ready=0;msg_valid=1;msg_op=0;msg_index=j;#1;
        ck(peer_read_req&&!msg_ready&&!msg_accepted,"read backpressured");
        repeat(2)begin tick();ck(peer_read_req&&peer_read_index==j&&!msg_ready,"read offer remains stable");end
        @(negedge clk);peer_read_ready=1;#1;ck(msg_accepted,"held read accepted");
        tick();@(negedge clk);msg_valid=0;
      end else offer(0,j,0,1);
      consume(j,j%17==0);
    end
  endtask
  task cancel_peer;
    @(negedge clk);peer_cancel=1;#1;ck(!descriptor_valid&&!byte_valid&&!peer_complete_valid,"same-edge peer cancellation masks offers");tick();
    @(negedge clk);peer_cancel=0;tick();ck(drained,"local guard and peer drained");
  endtask
  task revoke;
    @(negedge clk);quiesce=1;#1;ck(!msg_ready&&!descriptor_valid&&!byte_valid&&!peer_complete_valid,"revoke masks external signals");
    tick();@(negedge clk);quiesce=0;tick();
  endtask
  integer n,i,prior;
  initial begin
    tick();@(negedge clk);rst=0;activate(64'h100000001);
    for(i=0;i<6;i=i+1)begin
      case(i) 0:n=60;1:n=61;2:n=255;3:n=256;4:n=1513;default:n=1514;endcase
      create_frame(64'h200000001+i,n);
      offer(1,0,0,2);offer(2,0,1,2);offer(3,0,0,2);
      msg_ticket=msg_ticket+64'h100000000;offer(0,0,0,2);msg_ticket=msg_ticket-64'h100000000;
      msg_session=1;offer(0,0,0,2);msg_session=64'h100000001;
      offer(0,16'h8000,0,2);offer(0,1,0,2);
      capture(n);
      offer(0,n,0,2);offer(2,0,1,2);
      prior=releases;offer(1,0,0,1);ck(releases==prior+1&&!peer_result_valid&&peer_pending,"release only snapshot");
      offer(1,0,0,2);
      @(negedge clk);peer_complete_ready=0;msg_valid=1;msg_op=2;msg_ok=i%2;#1;
      ck(peer_complete_valid&&!msg_ready&&!msg_accepted,"completion backpressured");
      repeat(3)begin tick();ck(peer_complete_valid&&peer_complete_ticket==msg_ticket&&peer_complete_ok==msg_ok&&!msg_ready,"completion offer held");end
      @(negedge clk);peer_complete_ready=1;#1;ck(msg_accepted,"held completion accepted");
      prior=completions;tick();@(negedge clk);msg_valid=0;
      ck(completions==prior+1&&last_complete_ok==msg_ok&&!peer_pending,"matching completion only");
      offer(2,0,1,2);ck(drained,"drained after completion");
    end
    // Malformed trusted descriptor cannot leak bytes or fabricate completion.
    @(negedge clk);peer_pending=1;peer_idle=0;peer_ticket=64'h300000000;
    peer_result_ticket=peer_ticket;peer_result_valid=1;peer_length=59;tick();
    ck(fault&&!descriptor_valid&&!byte_valid,"invalid length quarantined");
    msg_ticket=peer_ticket;offer(2,0,1,2);cancel_peer();
    @(negedge clk);peer_pending=1;peer_idle=0;peer_ticket=64'h300000001;
    peer_result_ticket=64'h130000001;peer_result_valid=1;peer_length=60;tick();
    ck(fault&&!descriptor_valid&&!byte_valid&&!peer_result_ready,"wrong peer snapshot ticket cannot leak or release");
    cancel_peer();
    // cancellation while a byte is held
    create_frame(64'h300000001,60);offer(0,0,0,1);tick();ck(byte_valid,"held before cancel");cancel_peer();
    // read error quarantines, never fabricates completion
    create_frame(64'h300000002,60);inject_error=1;offer(0,0,0,1);tick();ck(fault&&!byte_valid&&!descriptor_valid,"read error quarantined");
    inject_error=0;offer(2,0,1,2);cancel_peer();
    // revoke incomplete or complete capture: old host cannot complete;
    // local peer must actually cancel/drain, not just hide result_valid.
    create_frame(64'h300000003,60);offer(0,0,0,1);revoke();ck(!drained,"revoke does not imply true drain");
    @(negedge clk);open_valid=1;open_session=64'h200000001;#1;ck(!open_ready,"old pending blocks new session");
    cancel_peer();#1;ck(open_ready,"new offer only after actual drain");tick();@(negedge clk);open_valid=0;msg_session=64'h200000001;
    create_frame(64'h300000004,60);capture(60);offer(1,0,0,1);revoke();ck(!drained,"released snapshot still pending guest TX");
    cancel_peer();activate(64'h300000001);
    create_frame(64'h300000005,60);capture(60);offer(1,0,0,1);
    msg_session=64'h200000001;offer(2,0,1,2);msg_session=64'h300000001;
    offer(2,0,0,1);ck(drained,"fresh session completes");
    // A ready peer can still reject the terminal offer. Never consume
    // ready as equivalent to accepted; retain fault until actual cancel.
    create_frame(64'h300000006,60);capture(60);offer(1,0,0,1);
    force_reject_completion=1;prior=completions;offer(2,0,1,2);
    ck(fault&&peer_pending&&completions==prior,"rejected terminal quarantines");
    force_reject_completion=0;offer(2,0,1,2);cancel_peer();
    // Quiesce before first descriptor: a reservation not yet copied
    // remains a real local owner even though no host descriptor exists.
    @(negedge clk);peer_pending=1;peer_idle=0;peer_ticket=64'h300000007;
    revoke();ck(!drained,"pre-copy reservation blocks new session");
    cancel_peer();activate(64'h400000001);
    create_frame(64'h300000008,60);offer(0,0,0,1);
    @(negedge clk);rst=1;#1;ck(!byte_valid&&!descriptor_valid&&!drained,"coordinated reset suppresses old stage");tick();
    @(negedge clk);rst=0;tick();ck(drained&&!active,"reset drains coordinated peer");
    $display("PASS host TX guard %0d checks, %0d peer reads, %0d releases, %0d completions",checks,reads,releases,completions);$finish;
  end
  initial begin #20000000;$fatal(1,"test timeout");end
endmodule
