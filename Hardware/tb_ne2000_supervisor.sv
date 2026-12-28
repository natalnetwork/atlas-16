`timescale 1ns/1ps
module tb_ne2000_supervisor;
 logic clk=0; always #5 clk=~clk;
 logic rst=1,loss=0,peer_reset_confirmed=1;
 logic cmd_valid=0,cmd_ready,rsp_valid,rsp_ready=0;
 logic [63:0] cmd_epoch=1,cmd_id=0,cmd_arg=0,rsp_epoch,rsp_id,rsp_arg,rsp_next_epoch;
 logic [2:0] cmd_op=0,rsp_op;
 logic [1:0] rsp_result;
 logic [7:0] rsp_status;
 logic [63:0] rsp_session,rsp_ticket,epoch,active_session,host_ticket=0,session_high=0;
 logic exhausted,stop,quiesce,transport_reset,peer_proof,open_valid,host_abort_valid;
 logic [63:0] open_session,host_abort_ticket;
 logic stopped=1,drained=1,active=0,host_pending=0,open_ready=1,host_abort_ready=1;
 wire open_accepted=open_valid&&open_ready&&open_session>session_high;
 wire host_abort_accepted=host_abort_valid&&host_abort_ready&&host_pending&&host_abort_ticket==host_ticket;
 assign active_session=active?session_high:0;
 integer checks=0,opens=0,aborts=0,resets=0,revokes=0;
 atlas_ne2000_supervisor dut(.*);
 always @(posedge clk) if(!rst) begin
   if(open_accepted) begin active<=1; session_high<=open_session; opens<=opens+1; end
   if(quiesce||transport_reset) active<=0;
   if(quiesce) revokes<=revokes+1;
   if(transport_reset) resets<=resets+1;
   if(host_abort_valid&&(!host_pending||host_abort_ticket!=host_ticket)) $fatal(1,"wrong abort forwarded");
   if(host_abort_accepted) begin host_pending<=0; host_ticket<=0; aborts<=aborts+1; end
 end
 task check(input logic ok,input string why);
 begin checks++; if(ok!==1) $fatal(1,"%s",why); end endtask
 task tick; begin @(posedge clk); #1; end endtask
 task offer(input [63:0] e,id,input [2:0] op,input [63:0] arg,input [1:0] expected,input [63:0] next_e);
 begin
  @(negedge clk); cmd_epoch=e;cmd_id=id;cmd_op=op;cmd_arg=arg;cmd_valid=1;#1;
  check(cmd_ready,"command not ready");
  tick();
  check(rsp_valid&&rsp_epoch==e&&rsp_id==id&&rsp_op==op&&rsp_arg==arg,"keyed response");
  check(rsp_result==expected&&rsp_next_epoch==next_e,"verdict/epoch");
  check(epoch==next_e,"live epoch");
  repeat(2) begin
   @(negedge clk); cmd_id=cmd_id+1;cmd_arg=~cmd_arg;#1;
   check(!cmd_ready,"held reply admitted command");tick();
   check(rsp_valid&&rsp_id==id&&rsp_arg==arg&&rsp_result==expected&&rsp_next_epoch==next_e,"reply mutated");
  end
  @(negedge clk);rsp_ready=1;tick();
  check(!rsp_valid,"response not retired");
  repeat(2) begin tick();check(!cmd_ready,"held valid rearmed");end
  @(negedge clk);cmd_valid=0;rsp_ready=0;tick();
 end endtask
 initial begin
  repeat(2)tick();@(negedge clk);rst=0;tick();
  check(stop&&epoch==1&&!peer_proof&&!exhausted,"reset default");
  offer(1,1,5,10,1,1);check(opens==0,"stale high proof opened");
  @(negedge clk);peer_reset_confirmed=0;tick();@(negedge clk);peer_reset_confirmed=1;tick();
  check(peer_proof,"fresh proof missing");
  offer(1,2,5,10,0,1);check(active&&opens==1,"actual open missing");
  offer(1,2,1,0,2,1);check(stop,"replay changed stop");
  offer(1,3,6,0,0,1);check(!stop,"run not enabled");
  offer(1,4,2,0,1,1);check(active&&revokes==0,"unsafe revoke");
  offer(1,5,1,0,0,1);check(stop,"stop not held");
  @(negedge clk);stopped=0;drained=0;
  offer(1,6,2,0,1,1);check(revokes==0,"false drain");
  offer(1,7,3,0,0,2);check(!active&&!peer_proof&&resets==1,"reset didn't revoke");
  @(negedge clk);stopped=1;host_pending=1;host_ticket=64'h100000001;
  offer(1,999,4,64'h100000001,2,2);check(aborts==0,"stale epoch aborted");
  offer(2,8,4,64'h100000001,1,2);check(aborts==0,"unproved abort");
  @(negedge clk);peer_reset_confirmed=0;tick();@(negedge clk);peer_reset_confirmed=1;tick();
  offer(2,9,4,1,1,2);check(host_pending&&aborts==0,"truncated ticket accepted");
  offer(2,10,5,11,1,2);check(opens==1,"opened against pending drain");
  offer(2,11,4,64'h100000001,0,2);check(!host_pending&&aborts==1,"exact abort");
  @(negedge clk);drained=1;
  offer(2,12,5,10,1,2);check(opens==1,"NIC rejected stale session");
  offer(2,13,5,11,0,2);check(opens==2&&active,"fresh session");
  offer(2,14,2,0,0,3);check(!active&&revokes==1&&!peer_proof,"normal revoke");
  // Loss takes precedence over a fresh command and retains old immutable reply.
  @(negedge clk);cmd_epoch=3;cmd_id=15;cmd_op=0;cmd_arg=0;cmd_valid=1;tick();
  check(rsp_valid&&rsp_next_epoch==3,"status before loss");
  @(negedge clk);cmd_valid=0;tick();#1;check(!cmd_ready,"reply occupied despite rearm");
  @(negedge clk);cmd_valid=1;cmd_id=16;cmd_op=3;#1;check(!cmd_ready,"new offer during held reply");tick();
  @(negedge clk);loss=1;#1;check(stop&&transport_reset&&!cmd_ready,"loss immediate gate");tick();
  check(epoch==4&&rsp_valid&&rsp_next_epoch==3,"loss replaced reply");
  repeat(4)tick();check(epoch==4,"held loss advanced epoch again");
  @(negedge clk);loss=0;rsp_ready=1;tick();check(!rsp_valid,"retire stale status");
  tick();check(!cmd_ready&&!peer_proof,"held offer or proof rearmed");
  @(negedge clk);cmd_valid=0;rsp_ready=0;tick();
  offer(3,16,3,0,2,4);check(epoch==4,"stale command reset");
  offer(4,16,7,0,1,4); // same ID not burned by stale epoch
  offer(4,17,0,1,1,4);
  offer(4,18,0,0,0,4);
  check(rsp_status[4]&& !rsp_status[5],"snapshot stop/proof");
  // A low sampled during the registered reset pulse is not post-reset evidence.
  @(negedge clk);cmd_epoch=4;cmd_id=19;cmd_op=3;cmd_arg=0;cmd_valid=1;tick();
  check(transport_reset&&epoch==5,"registered loss pulse");
  @(negedge clk);peer_reset_confirmed=0;tick();
  @(negedge clk);peer_reset_confirmed=1;cmd_valid=0;rsp_ready=1;tick();
  check(!peer_proof,"low during reset pulse armed fresh proof");
  @(negedge clk);rsp_ready=0;tick();
  offer(5,20,5,12,1,5);
  @(negedge clk);peer_reset_confirmed=0;tick();@(negedge clk);peer_reset_confirmed=1;tick();
  offer(5,64'h100000015,5,12,0,5);
  offer(5,64'h16,1,0,2,5);
  offer(5,64'h100000016,6,0,0,5);check(!stop,"run");
  offer(5,64'h100000017,1,0,0,5);
  @(negedge clk);drained=0;
  offer(5,64'h100000018,6,0,0,5);check(!stop,"normal resume of unfinished work");
  // Loss concurrent with a new command is never allowed to execute it.
  @(negedge clk);cmd_epoch=5;cmd_id=64'h100000019;cmd_op=0;cmd_arg=0;cmd_valid=1;loss=1;#1;
  check(!cmd_ready&&stop&&transport_reset,"loss priority");tick();
  check(!rsp_valid&&epoch==6&&!active,"concurrent command consumed");
  @(negedge clk);loss=0;tick();check(!cmd_ready,"loss held command rearmed");
  @(negedge clk);cmd_valid=0;tick();
  offer(6,64'h100000019,0,0,0,6);
  // Full-width boundary is otherwise unreachable in finite simulation.
  @(negedge clk);force dut.epoch=64'hffffffffffffffff; #1; release dut.epoch;
  offer(64'hffffffffffffffff,64'h10000001a,3,0,0,64'hffffffffffffffff);
  check(exhausted&&stop&&!cmd_ready,"epoch wrap did not lock out");
  $display("PASS supervisor checks=%0d opens=%0d aborts=%0d revokes=%0d",checks,opens,aborts,revokes);$finish;
 end
 initial begin #100000;$fatal(1,"timeout");end
endmodule
