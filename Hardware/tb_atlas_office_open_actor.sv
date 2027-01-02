`timescale 1ns/1ps
// Focused actor access scoreboard; no native guest or physical register map.
module tb_atlas_office_open_actor;
 localparam POLL=1195,ENTRY=22990,BASE=26345,ACTOR=26346,AE=28131,AR=31193;
 localparam [225:0] CTX={64'd1,64'd88,16'd8,8'd2,8'd2,1'b0,1'b0,32'd1,32'd1};
 localparam [127:0] GRANT={64'd1,32'd1,32'd1};
 logic clk=0;always #5 clk=~clk;
 logic reset=1,grant_live=1,gate_free=1,offer=0,retire=0,ri=0,wi=0,irq=0,delivered=0,withdrawn=0,drained=0;
 logic [14:0] pc=0;logic [2:0] page=0;logic [15:0] addr=0;
 logic [225:0] ctx=CTX;logic [127:0] grant=GRANT;
 wire ready,accepted,permit,entry,active,fault,revoke,actor_read,receiver_live;wire [15:0] rd,actor_data;
 atlas_office_open_scheduler #(.READ_PC(POLL),.ENTRY_PC(ENTRY),.BASE(BASE),.WAIT_LIMIT(32),
   .ACTOR_BASE(ACTOR),.ACTOR_ENTRY_PC(AE),.ACTOR_RETURN_PC(AR)) dut(
  .clk(clk),.reset(reset),.core_live(1'b1),.post_rearmed(1'b1),.gate_free(gate_free),.result_closed(1'b1),
  .grant_live(grant_live),.dispatch_selected(1'b1),.live_context(ctx),.live_grant(grant),
  .offer_valid(offer),.offer_context(CTX),.offer_grant(GRANT),.offer_ready(ready),.offer_accepted(accepted),
  .cpu_retire(retire),.cpu_ri(ri),.cpu_wi(wi),.irq_context(irq),.cpu_pc(pc),.cpu_page(page),.cpu_addr(addr),.cpu_rdata(rd),
  .entry_permit(permit),.entry_accepted(entry),.operation_active(active),.actor_rdata(actor_data),.actor_read(actor_read),.receiver_live(receiver_live),
  .delivered(delivered),.delivery_context(CTX),.delivery_grant(GRANT),.withdrawn(withdrawn),.drained(drained),.fault(fault),.revoke_request(revoke));
 int checks=0;
 task tick;begin @(negedge clk);#1;end endtask
 task ck(input bit ok,input string m);begin if(ok!==1'b1)$fatal(1,"%s pc=%0d state=%0d",m,pc,dut.state);checks++;end endtask
 task fetch(input int p,input bit r,input bit w,input bit ret,input int a,input int pg);
 begin pc=p;ri=r;wi=w;retire=ret;addr=a;page=pg;#1;end endtask
 task fresh;begin reset=1;offer=0;retire=0;ri=0;wi=0;irq=0;delivered=0;withdrawn=0;drained=0;grant_live=1;gate_free=1;ctx=CTX;grant=GRANT;pc=0;page=0;addr=0;tick;reset=0;tick;ck(ready&&!active&&!receiver_live&&!fault,"fresh");end endtask
 task claim;begin offer=1;tick;offer=0;ck(accepted,"offer");fetch(POLL,1,0,1,BASE,0);ck(rd==1,"status");tick;
 fetch(POLL+1,0,0,1,0,0);tick;fetch(POLL+2,0,0,1,0,0);tick;
 fetch(ENTRY,0,0,1,0,0);ck(permit&&receiver_live,"exact entry permit");tick;retire=0;ck(entry&&active&&receiver_live,"active receiver");end endtask
 task actor_in;begin fetch(AE,1,0,1,ACTOR,2);ck(actor_read&&actor_data==1,"exact entry actor");tick;retire=0;ck(!fault,"entry accepted");end endtask
 task actor_out;begin ctx[65]=1;fetch(AR,1,0,1,ACTOR,2);ck(actor_read&&actor_data==1,"exact return actor");tick;retire=0;ck(!fault,"return accepted");end endtask
 initial begin
 fresh;fetch(AE,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0&&!receiver_live,"actor inaccessible before entry");tick;retire=0;
 claim;fetch(AE,1,0,0,ACTOR,2);ck(!actor_read&&actor_data==0,"stalled actor read");tick;actor_in;actor_out;
 delivered=1;tick;delivered=0;ck(active&&receiver_live&&!fault,"actual returned actor completed");grant_live=0;withdrawn=1;#1;ck(!receiver_live,"immediate withdrawal masks receiver");drained=1;tick;ck(ready&&!active&&!fault,"joint completion");
 fresh;claim;fetch(AR,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0,"return before entry denied");tick;ck(fault&&revoke,"reversed order");
 fresh;claim;actor_in;fetch(AE,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0,"duplicate actor entry denied");tick;ck(fault,"duplicate entry fenced");
 fresh;claim;actor_in;actor_out;fetch(AR,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0,"duplicate actor return denied");tick;ck(fault,"duplicate return fenced");
 fresh;claim;fetch(AE,1,0,1,ACTOR,0);ck(!actor_read&&actor_data==0,"wrong page");tick;ck(fault,"wrong page fences");
 fresh;claim;fetch(AE+1,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0,"wrong PC");tick;ck(fault,"wrong PC fences");
 fresh;claim;irq=1;fetch(AE,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0,"IRQ denied");tick;ck(fault,"IRQ fences");
 fresh;claim;fetch(AE,1,1,1,ACTOR,2);ck(!actor_read&&actor_data==0,"RMW denied");tick;ck(fault,"RMW fences");
 fresh;claim;fetch(AE,0,1,1,ACTOR,2);ck(!actor_read&&actor_data==0,"write denied");tick;ck(fault,"write fences");
 fresh;claim;actor_in;ctx[65]=1;delivered=1;tick;ck(fault,"delivery without return actor denied");
 fresh;claim;grant_live=0;fetch(AE,1,0,1,ACTOR,2);ck(!actor_read&&actor_data==0&&!receiver_live,"loss immediately masks actor and receiver");tick;ck(fault,"loss fenced");
 fresh;claim;grant[0]=0;fetch(AE,1,0,1,ACTOR,2);ck(!actor_read&&!receiver_live,"wrong live grant masked");tick;ck(fault,"wrong grant fenced");
 $display("PASS exact actor policy %0d checks",checks);$finish;
 end
endmodule
