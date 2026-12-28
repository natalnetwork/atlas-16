`timescale 1ns/1ps
module tb_ne2000_hps_loss;
 logic clk=0, run_clock=1, rst=1, hps_reset_active=0, service_loss=0;
 always #5 if(run_clock) clk=~clk;
 wire loss;
 atlas_ne2000_hps_loss dut(.*);

 logic cmd_valid=0, rsp_ready=0, peer_reset_confirmed=0;
 logic [63:0] cmd_epoch=0, cmd_id=0, cmd_arg=0;
 logic [2:0] cmd_op=0;
 wire cmd_ready,rsp_valid,stop,transport_reset,peer_proof,open_valid;
 wire [63:0] epoch,rsp_id,rsp_epoch,rsp_next_epoch;
 wire [1:0] rsp_result;
 atlas_ne2000_supervisor supervisor(
  .clk(clk),.rst(rst),.loss(loss),.peer_reset_confirmed(peer_reset_confirmed),
  .cmd_valid(cmd_valid),.cmd_ready(cmd_ready),.cmd_epoch(cmd_epoch),
  .cmd_id(cmd_id),.cmd_arg(cmd_arg),.cmd_op(cmd_op),.rsp_valid(rsp_valid),
  .rsp_ready(rsp_ready),.rsp_epoch(rsp_epoch),.rsp_id(rsp_id),
  .rsp_next_epoch(rsp_next_epoch),.rsp_result(rsp_result),.epoch(epoch),
  .stop(stop),.transport_reset(transport_reset),.peer_proof(peer_proof),
  .open_valid(open_valid),.stopped(1'b1),.drained(1'b1),.active(1'b0),
  .host_pending(1'b0),.open_ready(1'b1),.host_abort_ready(1'b0),
  .active_session(64'd0),.host_ticket(64'd0),.open_accepted(open_valid),
  .host_abort_accepted(1'b0)
 );
 integer checks=0,rises=0;
 logic last_loss=0;
 always @(posedge clk) if(!rst)begin
   if(loss&&!last_loss)rises<=rises+1;
   last_loss<=loss;
 end
 task ck(input logic condition,input string label);
   checks++;
   if(condition!==1'b1)$fatal(1,"check %0d: %s at %0t",checks,label,$time);
 endtask
 task tick;
   @(posedge clk);#1;
 endtask
 task collect(input logic want,input integer limit);
   integer i;
   begin
     i=0;
     while(loss!==want&&i<limit)begin tick();i++;end
     ck(loss===want,"qualified loss/release arrives within bound");
   end
 endtask
 task assert_short;
   @(negedge clk);#1;hps_reset_active=1;#2;hps_reset_active=0;#1;
 endtask
 task offer(input [2:0] op,input [63:0] id,input [63:0] arg);
   integer k;
   begin
    @(negedge clk);cmd_valid=0;
    tick();
    @(negedge clk);cmd_epoch=epoch;cmd_id=id;cmd_arg=arg;cmd_op=op;cmd_valid=1;
    k=0;while(!cmd_ready&&k<16)begin @(negedge clk);k++;end
    ck(cmd_ready,"offer accepted by supervisor");
    tick();
    ck(rsp_valid&&rsp_id==id&&rsp_epoch==cmd_epoch,"actual keyed response");
    @(negedge clk);cmd_valid=0;
   end
 endtask
 task retire;
   @(negedge clk);rsp_ready=1;tick();@(negedge clk);rsp_ready=0;
   ck(!rsp_valid,"reply retired");
 endtask

 logic [63:0] before_epoch, held_epoch;
 integer before_rises;
 initial begin
   repeat(3)tick();ck(loss,"coordinated reset fails closed");
   @(negedge clk);rst=0;
   collect(0,10);repeat(3)tick();
   ck(epoch==2&&rises==1,"startup qualified loss advances epoch once");
   ck(!peer_proof&&stop,"release is not proof or RUN");

   before_epoch=epoch;before_rises=rises;
   assert_short();ck(!loss,"subcycle reset does not drive async loss");
   collect(1,8);tick();ck(stop&&transport_reset&&epoch==before_epoch+1,"pulse invalidates actual epoch");
   collect(0,10);repeat(2)tick();
   ck(rises==before_rises+1&&epoch==before_epoch+1,"single pulse creates one episode");

   // With no clock, asynchronous assertion must still be captured.
   @(negedge clk);run_clock=0;#1;hps_reset_active=1;#2;hps_reset_active=0;
   #30;ck(!loss,"loss output remains registered while clock stopped");
   before_epoch=epoch;before_rises=rises;
   run_clock=1;collect(1,8);tick();collect(0,10);repeat(2)tick();
   ck(epoch==before_epoch+1&&rises==before_rises+1,"halted-clock pulse captured once");

   // Hold a real administrative reply across independent loss.
   offer(0,1,0);ck(rsp_result==0,"STATUS OK");held_epoch=rsp_next_epoch;
   before_epoch=epoch;before_rises=rises;
   @(negedge clk);hps_reset_active=1;collect(1,8);
   repeat(20)begin tick();ck(loss&&stop&&transport_reset&&rsp_valid&&rsp_id==1&&rsp_next_epoch==held_epoch,"held reset and immutable response");end
   ck(epoch==before_epoch+1&&rises==before_rises+1,"held hardware loss invalidates once");
   @(negedge clk);hps_reset_active=0;
   // A reassertion during recovery extends the same episode.
   tick();@(negedge clk);hps_reset_active=1;
   repeat(5)begin tick();ck(loss,"reassertion extends loss");end
   @(negedge clk);service_loss=1;hps_reset_active=0;
   repeat(12)begin tick();ck(loss,"service loss overlaps released hardware");end
   ck(epoch==before_epoch+1,"overlap is one uninterrupted episode");
   @(negedge clk);service_loss=0;
   collect(0,4);repeat(3)tick();
   ck(rsp_valid&&rsp_id==1&&rsp_next_epoch==held_epoch&&!peer_proof,"release preserves response and no proof");
   retire();

   // Actual OPEN is refused without independent proof. A new separate
   // loss from the service must invalidate while HPS stays out of reset.
   offer(5,2,1);ck(rsp_result==1&&!peer_proof,"hardware release alone must refuse OPEN");retire();
   before_epoch=epoch;before_rises=rises;
   @(negedge clk);service_loss=1;#1;ck(!loss,"service loss is registered");
   collect(1,4);repeat(5)tick();ck(epoch==before_epoch+1&&rises==before_rises+1,"service-only loss invalidates");
   @(negedge clk);service_loss=0;
   collect(0,4);repeat(3)tick();
   offer(5,3,1);ck(rsp_result==1,"service release alone must refuse OPEN");retire();
   @(negedge clk);peer_reset_confirmed=1;tick();
   offer(5,4,1);ck(rsp_result==0,"independent fresh proof permits actual accepted OPEN");retire();

   // Repeated short hardware assertions with phases entirely between edges.
   for(integer i=0;i<24;i++)begin
     before_epoch=epoch;
     @(negedge clk);#(1+(i%3));hps_reset_active=1;#1;hps_reset_active=0;
     collect(1,8);tick();collect(0,10);repeat(2)tick();
     ck(epoch==before_epoch+1&&!peer_proof,"short pulse invalidates; stale high proof barred");
   end
   $display("PASS HPS loss monitor %0d checks, %0d qualified episodes, actual supervisor",checks,rises);
   $finish;
 end
 initial begin #50000;$fatal(1,"timeout");end
endmodule
