`timescale 1ns/1ps
module tb_ne2000_admin_mmio;
 logic clk=0,rst=1,ingress_fence=1,service_authorized=0;
 always #5 clk=~clk;
 logic [63:0] boot_lifetime=64'h9876543210abcdef,lease_lifetime=0,lease_generation=0;
 logic bus_req_valid=0,bus_req_write=0,bus_rsp_ready=0;
 logic [5:0] bus_req_offset=0;
 logic [31:0] bus_req_wdata=0;
 logic [3:0] bus_req_byteenable=15;
 wire bus_req_ready,bus_rsp_valid,bus_rsp_error,owner_fence;
 wire [31:0] bus_rsp_rdata;
 wire offer_valid,offer_ready,retire_valid,retire_ready;
 wire [63:0] access_lifetime,access_generation,offer_epoch,offer_arg,offer_expected_last;
 wire [2:0] offer_op;
 wire [194:0] retire_key;
 wire [63:0] view_lifetime,view_generation,last_id;
 wire [2:0] view_state;
 wire [194:0] view_key,command;
 wire [396:0] view_response;
 wire view_response_valid,ingress_locked,command_valid,response_ready;
 logic command_ready=0,response_valid=0;
 logic [396:0] response=0;
 atlas_ne2000_admin_mmio dut(.*);
 atlas_ne2000_admin_owner owner(.clk(clk),.rst(rst),.ingress_fence(owner_fence),
   .boot_lifetime(boot_lifetime),.access_lifetime(access_lifetime),.access_generation(access_generation),
   .offer_valid(offer_valid),.offer_ready(offer_ready),.offer_epoch(offer_epoch),.offer_arg(offer_arg),
   .offer_expected_last(offer_expected_last),.offer_op(offer_op),
   .retire_valid(retire_valid),.retire_ready(retire_ready),.retire_key(retire_key),
   .command_valid(command_valid),.command_ready(command_ready),.command(command),
   .response_valid(response_valid),.response_ready(response_ready),.response(response),
   .view_lifetime(view_lifetime),.view_generation(view_generation),.last_id(last_id),
   .view_state(view_state),.view_key(view_key),.view_response(view_response),
   .view_response_valid(view_response_valid),.ingress_locked(ingress_locked));
 integer checks=0,bus_takes=0,bus_replies=0,wire_takes=0,wire_replies=0,allocated=0,retired=0;
 always @(posedge clk)if(!rst)begin
   if(bus_req_valid&&bus_req_ready)bus_takes<=bus_takes+1;
   if(bus_rsp_valid&&bus_rsp_ready)bus_replies<=bus_replies+1;
   if(command_valid&&command_ready)wire_takes<=wire_takes+1;
   if(response_valid&&response_ready)wire_replies<=wire_replies+1;
   if(offer_valid&&offer_ready)allocated<=allocated+1;
   if(retire_valid&&retire_ready)retired<=retired+1;
 end
 task ck(input logic condition,input string msg);
   checks++;if(condition!==1'b1)$fatal(1,"check %0d: %s t=%0t",checks,msg,$time);
 endtask
 task tick;@(posedge clk);#1;endtask
 task lease_now;lease_lifetime=view_lifetime;lease_generation=view_generation;endtask
 task request(input bit wr,input [5:0] off,input [31:0] data,input [3:0] be,
              input logic err,input integer stall,output reg [31:0] got);
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=0;tick();
   @(negedge clk);bus_req_valid=1;bus_req_write=wr;bus_req_offset=off;bus_req_wdata=data;bus_req_byteenable=be;#1;
   ck(bus_req_ready,"authorized fresh request ready");tick();
   ck(bus_rsp_valid&&bus_rsp_error===err,"one expected bus reply");got=bus_rsp_rdata;
   repeat(stall)begin tick();ck(bus_rsp_valid&&bus_rsp_error===err&&bus_rsp_rdata===got&&!bus_req_ready,"stalled immutable response");end
   @(negedge clk);bus_rsp_ready=1;bus_req_valid=0;tick();
   ck(!bus_rsp_valid,"reply retired");
   @(negedge clk);bus_rsp_ready=0;
 endtask
 reg [31:0] got;
 task wr(input [5:0] off,input[31:0] val,input bit err);
   request(1,off,val,15,err,0,got);
 endtask
 task rd(input[5:0] off,input[31:0] val,input bit err=0);
   request(0,off,0,15,err,2,got);ck(got===val,"exact read data");
 endtask
 function automatic [863:0] snapshot();
   return {19'b0,view_response,29'b0,view_key,27'b0,ingress_locked,view_response_valid,view_state,last_id,view_generation,view_lifetime};
 endfunction
 task compare_snapshot(input [863:0] want);
   for(integer i=0;i<27;i++)rd(6'h20+i,want[i*32+:32]);
 endtask
 task stage_offer(input [63:0] ep,arg,last,input [2:0] opcode,input bit reverse=0);
   reg[223:0] data;
   data={29'b0,opcode,last,arg,ep};
   wr(0,2,0);
   for(integer i=0;i<7;i++)begin
     if(reverse)wr(6'h10+6-i,data[(6-i)*32+:32],0);
     else wr(6'h10+i,data[i*32+:32],0);
   end
   rd(1,{22'b0,7'h7f,2'd1,1'b0}|(snapshot_valid_seen?32'd1:0));
 endtask
 // Snapshot valid is tracked independently by accepted captures/fences.
 logic snapshot_valid_seen=0;
 task capture(output reg [863:0] want);
   want=snapshot();wr(0,1,0);snapshot_valid_seen=1;
 endtask
 task stage_retire(input [194:0] key);
   reg[223:0] data;
   data={29'b0,key};wr(0,3,0);
   for(integer i=0;i<7;i++)wr(6'h10+i,data[32*i+:32],0);
 endtask
 task take_command(input [194:0] want);
   @(negedge clk);command_ready=1;#1;ck(command_valid&&command===want,"exact retained wire key");
   tick();ck(view_state==2&&!command_valid&&response_ready,"command taken");
   @(negedge clk);command_ready=0;
 endtask
 function automatic [396:0] make_response(input [194:0] key,input [1:0] result,input [63:0] salt);
   return {key[194:131],key[130:67],key[66:3],salt,key[2:0],result,salt[7:0],~salt,salt^64'h123456789abcdef0};
 endfunction
 task answer(input [396:0] value,input bit good);
   @(negedge clk);response=value;response_valid=1;#1;ck(response_ready,"wire response accepted");
   tick();ck(good?(view_state==3&&view_response_valid&&view_response===value):(view_state==4&&ingress_locked),"owner response state");
   @(negedge clk);response_valid=0;
 endtask
 task fence_on;
   @(negedge clk);ingress_fence=1;#1;ck(owner_fence&&!bus_req_ready&&!bus_rsp_valid&&!bus_rsp_error&&bus_rsp_rdata===0,"Immediate fence hides bus");
   tick();snapshot_valid_seen=0;
 endtask
 task fence_off;
   @(negedge clk);ingress_fence=0;lease_now();bus_req_valid=0;tick();ck(!owner_fence,"current protected ingress");
 endtask
 task coord(input[63:0] lifetime);
   @(negedge clk);rst=1;ingress_fence=1;service_authorized=0;boot_lifetime=lifetime;
   bus_req_valid=0;bus_rsp_ready=0;command_ready=0;response_valid=0;snapshot_valid_seen=0;
   repeat(2)tick();@(negedge clk);rst=0;service_authorized=1;ingress_fence=0;lease_now();repeat(2)tick();
 endtask
 reg[863:0] frozen;
 reg[194:0] key1,key2;
 reg[396:0] reply1,reply2;
 reg[63:0] rnd=64'h9e3779b97f4a7c15;
 function automatic [63:0] advance(input [63:0] x);return ((x<<13)^x)^(x>>7)^(x<<17);endfunction
 integer prior;
 initial begin
   repeat(3)tick();ck(!bus_req_ready&&!bus_rsp_valid&&owner_fence,"startup disabled");
   @(negedge clk);rst=0;ingress_fence=0;service_authorized=1;lease_now();repeat(2)tick();
   rd(0,32'h4e413031);rd(1,0);rd(6'h20,0,1);
   // No stage writes until begin. All malformed writes discard stage.
   wr(6'h10,1,1);wr(0,4,1);wr(0,2,0);wr(6'h10,1,0);wr(0,4,1);rd(1,0);
   wr(0,2,0);wr(6'h10,1,0);wr(6'h10,2,1);rd(1,0);
   wr(0,2,0);wr(6'h10,1,0);request(1,6'h11,2,4'b0011,1,0,got);rd(1,0);
   wr(0,2,0);wr(6'h10,1,0);wr(6'h17,2,1);rd(1,0);
   wr(0,2,0);wr(6'h10,1,0);rd(6'h10,0,1);rd(1,10);
   request(0,0,0,4'b0011,1,0,got);ck(got==0,"partial read returns zero");
   rd(1,10);wr(0,5,0);rd(1,0);
   wr(0,2,0);for(integer i=0;i<7;i++)wr(6'h10+i,i==6?32'h8:0,0);
   wr(0,4,1);ck(last_id==0&&view_state==0,"reserved padding cannot submit");
   // Stage first offer and hold SUBMIT bus reply through service replacement.
   stage_offer(64'h0123456789abcdef,64'hfedcba9876543210,0,3,1);
   @(negedge clk);bus_req_valid=0;tick();@(negedge clk);bus_req_valid=1;bus_req_write=1;bus_req_offset=0;bus_req_wdata=4;bus_req_byteenable=15;#1;
   ck(bus_req_ready,"complete SUBMIT ready");tick();
   key1={64'h0123456789abcdef,64'd1,64'hfedcba9876543210,3'd3};
   ck(bus_rsp_valid&&!bus_rsp_error&&last_id==1&&view_key==key1&&view_state==1,"one exact offer");
   fence_on();ck(view_generation==2&&view_state==1&&command==key1,"accepted owner key persists");
   // Held old request cannot act even with new tag; discarded reply not visible.
   @(negedge clk);ingress_fence=0;lease_now();repeat(3)begin tick();ck(!bus_req_ready&&!bus_rsp_valid&&last_id==1,"held stale bus request requires low");end
   @(negedge clk);bus_req_valid=0;tick();ck(bus_req_ready,"rearm new request");
   rd(1,0);rd(6'h20,0,1);capture(frozen);
   take_command(key1);reply1=make_response(key1,2,64'h123456789abcdef0);answer(reply1,1);
   compare_snapshot(frozen);capture(frozen);compare_snapshot(frozen);
   // Wrong full key cannot retire. Local stage consumed even on refusal.
   stage_retire(key1^(195'd1<<130));wr(0,4,1);ck(view_state==3&&view_response==reply1,"wrong key leaves owner reply");
   rd(1,1);
   stage_retire(key1);wr(0,4,0);ck(view_state==0&&view_response==reply1&&view_response_valid,"retired history");
   compare_snapshot(frozen);capture(frozen);compare_snapshot(frozen);
   stage_offer(0,0,0,0);wr(0,4,1);ck(last_id==1,"old expected last cannot replay");
   // Partial stage cannot survive auth loss even without explicit fence.
   wr(0,2,0);wr(6'h10,1,0);
   @(negedge clk);service_authorized=0;#1;ck(owner_fence&&!bus_req_ready&&!bus_rsp_valid,"auth loss fences owner");tick();snapshot_valid_seen=0;
   @(negedge clk);service_authorized=1;lease_now();repeat(2)tick();
   rd(1,0);wr(0,4,1);rd(6'h20,0,1);
   // Wrong lease, including full 64-bit high-bit comparison, masks response.
   @(negedge clk);lease_lifetime=view_lifetime^64'h100000000;bus_req_valid=1;bus_req_offset=0;bus_req_write=0;repeat(2)begin tick();ck(!bus_req_ready&&!bus_rsp_valid,"wrong lifetime blocked");end
   @(negedge clk);lease_now();lease_generation=view_generation^64'h100000000;bus_req_valid=0;repeat(2)tick();
   @(negedge clk);bus_req_valid=1;repeat(2)begin tick();ck(!bus_req_ready&&!bus_rsp_valid,"wrong generation blocked");end
   @(negedge clk);lease_now();repeat(2)begin tick();ck(!bus_req_ready,"stale held request blocked on renewed tag");end
   @(negedge clk);bus_req_valid=0;tick();rd(0,32'h4e413031);
   // An authorization loss while an identity read response is stalled
   // must immediately hide the response payload, not merely its valid bit.
   @(negedge clk);bus_req_valid=0;tick();
   @(negedge clk);bus_req_valid=1;bus_req_write=0;bus_req_offset=0;bus_req_byteenable=15;#1;
   ck(bus_req_ready,"identity access before auth loss");tick();
   ck(bus_rsp_valid&&bus_rsp_rdata==32'h4e413031,"stalled identity read");
   @(negedge clk);service_authorized=0;#1;
   ck(!bus_rsp_valid&&bus_rsp_rdata===0&&!bus_rsp_error&&!bus_req_ready,"revoked reply data masked");tick();
   @(negedge clk);service_authorized=1;lease_now();bus_req_valid=0;tick();snapshot_valid_seen=0;
   rd(1,0);
   // Capturing in WAIT and holding bus data while wire transitions.
   stage_offer(9,8,1,7);wr(0,4,0);key2=view_key;
   take_command(key2);capture(frozen);
   reply2=make_response(key2,0,64'h1122334455667788);answer(reply2,1);compare_snapshot(frozen);
   // Loss while actual reply retained; snapshot must be recaptured with new lease.
   fence_on();fence_off();rd(6'h20,0,1);capture(frozen);compare_snapshot(frozen);
   stage_retire(key2);wr(0,4,0);ck(view_state==0,"new lease exact retirement");
   // Held valid through accepted reply must not retrigger.
   @(negedge clk);bus_req_valid=0;tick();@(negedge clk);bus_req_valid=1;bus_req_write=0;bus_req_offset=0;#1;
   ck(bus_req_ready,"read prepared");tick();ck(bus_rsp_valid&&bus_rsp_rdata==32'h4e413031,"identity held");
   @(negedge clk);bus_rsp_ready=1;tick();@(negedge clk);bus_rsp_ready=0;
   repeat(3)begin tick();ck(!bus_req_ready&&!bus_rsp_valid,"held request cannot repeat");end
   @(negedge clk);bus_req_valid=0;tick();
   // Full-width high entropy staged fields and snapshots.
   for(integer i=0;i<64;i++)begin
     rnd=advance(rnd);prior=last_id;
     stage_offer(rnd,~rnd,last_id,rnd[2:0],i%2);wr(0,4,0);
     ck(last_id==prior+1&&view_key=={rnd,last_id,~rnd,rnd[2:0]},"full-width packed ownership");
     key2=view_key;take_command(key2);reply2=make_response(key2,i%3,rnd);
     if(i%5==0)fence_on();
     answer(reply2,1);
     if(i%5==0)fence_off();
     capture(frozen);compare_snapshot(frozen);
     if(i%3==0)begin stage_retire(key2^(195'd1<<194));wr(0,4,1);end
     stage_retire(key2);wr(0,4,0);ck(view_state==0&&view_response==reply2,"exact random retire");
   end
   // Fault leaves read-only reconciliation; no new offer or retire.
   stage_offer(3,4,last_id,1);wr(0,4,0);key2=view_key;take_command(key2);
   answer(make_response(key2,3,87),0);capture(frozen);compare_snapshot(frozen);
   stage_offer(2,1,last_id,0);wr(0,4,1);
   stage_retire(key2);wr(0,4,1);
   ck(ingress_locked&&view_state==4&&allocated==wire_takes&&allocated==wire_replies&&retired+1==allocated,"fault retained; one owner wire per accepted command");
   // Lifetime change, old lease and snapshot blocked, coordinated reset.
   @(negedge clk);boot_lifetime=0;tick();ck(ingress_locked,"bad owner lifetime lock");
   coord(64'h7777666655554444);rd(1,0);rd(6'h20,0,1);ck(last_id==0,"fresh coordinated lifetime");
   $display("PASS protected admin MMIO %0d comparisons, %0d bus requests, %0d replies, %0d owner allocations %0d exact retirements, %0d wire takes %0d replies",checks,bus_takes,bus_replies,allocated,retired,wire_takes,wire_replies);
   $finish;
 end
 initial begin #20000000;$fatal(1,"check timeout");end
endmodule
