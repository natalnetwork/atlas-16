`timescale 1ns/1ps
// Standalone proof of bounded, precise idle gating. No public address.
module tb_atlas_file_wait_gate;
 logic clk=0,rst=1,enabled=1,scope=1,at_pending=1,irq_context=0;
 logic irq_valid=0,live=1,timer_ok=1;
 logic [2:0] state=2;
 wire hold,watchdog_wake;
 atlas_file_wait_gate #(.MAX_WAIT_CLOCKS(8)) dut(.*);
 integer checks=0;
 task check(input logic yes,input string why);begin
   checks++;if(yes!==1'b1)$fatal(1,"%s",why);
 end endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task check_hold(input logic expect_hold,input string why);begin #1;check(hold===expect_hold,why);end endtask
 initial begin
  check_hold(0,"reset cannot stall CPU");tick;rst=0;
  check_hold(1,"pending queued");
  for(integer n=0;n<7;n++)begin tick;check_hold(1,"bounded wait before watchdog");end
  tick;check_hold(0,"watchdog releases");check(watchdog_wake,"watchdog evidence");
  repeat(10)begin tick;check_hold(0,"watchdog remains awake until leave");end
  at_pending=0;tick;check_hold(0,"non-entry never held");
  at_pending=1;check_hold(1,"new pending visit");
  irq_valid=1;check_hold(0,"IRQ releases");
  tick;irq_valid=0;check_hold(0,"transient IRQ wake remains awake through fetch/retire");
  at_pending=0;tick;at_pending=1;state=3;check_hold(1,"claimed");
  state=4;check_hold(1,"response staged");
  state=5;check_hold(0,"READY releases");tick;state=4;check_hold(0,"READY wake latched");
  at_pending=0;tick;at_pending=1;state=2;scope=0;check_hold(0,"invalid scope fail open to native guard");tick;
  scope=1;check_hold(0,"scope wake cannot re-stall same visit");
  at_pending=0;tick;at_pending=1;live=0;check_hold(0,"owner revoked releases");tick;
  live=1;at_pending=0;tick;at_pending=1;timer_ok=0;check_hold(0,"timer fault releases");tick;
  at_pending=0;tick;at_pending=1;timer_ok=1;irq_context=1;check_hold(0,"interrupt never held");tick;
  at_pending=0;tick;at_pending=1;irq_context=0;enabled=0;check_hold(0,"classic disabled");tick;
  enabled=1;at_pending=0;tick;at_pending=1;state=0;check_hold(0,"idle unexpected releases");
  state=6;check_hold(0,"fenced releases");
  rst=1;tick;check_hold(0,"reset clears");
  $display("PASS wait gate %0d checks",checks);$finish;
 end
endmodule
