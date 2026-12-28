`timescale 1ns/1ps
module tb_ne2000_packet_mmio;
 logic clk=0,rst=1,ingress_fence=1,service_authorized=0;
 always #5 clk=~clk;
 logic [63:0] lease_token=64'h1111222233334444,authorized_session=64'h1234567800000001;
 logic bus_req_valid=0,bus_req_write=0,bus_rsp_ready=0;
 logic [5:0] bus_req_offset=0;
 logic [31:0] bus_req_wdata=0;
 logic [3:0] bus_req_byteenable=15;
 wire bus_req_ready,bus_rsp_valid,bus_rsp_error;
 wire [31:0] bus_rsp_rdata;
 wire h_req_valid,h_rsp_ready;logic h_req_ready=1,h_rsp_valid=0,h_drained=1;
 wire [182:0] h_req_payload;
 logic [185:0] h_rsp_payload=0;
 atlas_ne2000_packet_mmio dut(.*);
 integer checks=0,bus_takes=0,bus_replies=0,wire_takes=0,wire_acks=0;
 reg [182:0] last_request;
 // Controlled mailbox: a wire take really owns the slot until ACK or
 // separately injected transport loss; never drains on service fence.
 always @(posedge clk)if(!rst)begin
   if(bus_req_valid&&bus_req_ready)bus_takes<=bus_takes+1;
   if(bus_rsp_valid&&bus_rsp_ready)bus_replies<=bus_replies+1;
   if(h_req_valid&&h_req_ready)begin
     last_request<=h_req_payload;h_req_ready<=0;h_drained<=0;wire_takes<=wire_takes+1;
   end
   if(h_rsp_valid&&h_rsp_ready)begin
     h_rsp_valid<=0;h_req_ready<=1;h_drained<=1;wire_acks<=wire_acks+1;
   end
 end
 task ck(input logic good,input string msg);
   checks++;if(good!==1'b1)$fatal(1,"check %0d: %s t=%0t",checks,msg,$time);
 endtask
 task tick;@(posedge clk);#1;endtask
 reg[31:0] got;
 task access(input bit wr,input[5:0] off,input[31:0] val,input[3:0] be,input bit err,input int wait_cycles=0);
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=0;tick();
   @(negedge clk);bus_req_valid=1;bus_req_write=wr;bus_req_offset=off;bus_req_wdata=val;bus_req_byteenable=be;#1;
   ck(bus_req_ready,"authorized fresh bus request");tick();ck(bus_rsp_valid&&bus_rsp_error==err,"expected one bus result");got=bus_rsp_rdata;
   repeat(wait_cycles)begin tick();ck(bus_rsp_valid&&bus_rsp_error==err&&bus_rsp_rdata==got&&!bus_req_ready,"stable bus result");end
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=1;tick();ck(!bus_rsp_valid,"retired bus reply");
   @(negedge clk);bus_rsp_ready=0;
 endtask
 task wr(input[5:0] off,input[31:0] val,input bit err=0);access(1,off,val,15,err);endtask
 task rd(input[5:0] off,input[31:0] val,input bit err=0);access(0,off,0,15,err,1);ck(got===val,"exact read data");endtask
 function automatic [182:0] req(input[2:0] lane,input[63:0] s,t,input[3:0] op,input[15:0] index,input[31:0] data);
   return {lane,s,t,op,index,data};
 endfunction
 function automatic [185:0] rsp(input[182:0] request,input bit ok,input[31:0] data,input[1:0] result);
   return {request[182:32],ok,data,result};
 endfunction
 task stage(input bit ack,input[182:0] key,input bit rev=0);
   reg[191:0] words;
   words={9'b0,key};wr(0,ack?4:1);
   for(integer i=0;i<6;i++)begin
     if(rev)wr(6'h10+5-i,words[(5-i)*32+:32]);else wr(6'h10+i,words[i*32+:32]);
   end
 endtask
 task submit(input[182:0] key,input bit reverse=0);
   int n;n=wire_takes;stage(0,key,reverse);wr(0,2);
   ck(wire_takes==n+1&&last_request==key&&!h_drained,"exact underlying request accepted once");
 endtask
 task answer(input[185:0] value);
   @(negedge clk);h_rsp_payload=value;h_rsp_valid=1;tick();ck(!h_rsp_ready&&h_rsp_valid&&!h_drained,"reply retained, no automatic consumption");
 endtask
 task capture(input[2:0] state,input bit valid,hist,input[182:0] key,input[185:0] value,input bit read_all=1);
   reg[191:0] req_words,rsp_words;
   req_words={9'b0,key};rsp_words={6'b0,value};wr(0,3);
   rd(6'h20,{27'b0,hist,valid,state});
   for(integer i=0;i<6;i++)rd(6'h21+i,req_words[32*i+:32]);
   if(read_all)for(integer i=5;i>=0;i--)rd(6'h27+i,rsp_words[32*i+:32]);
 endtask
 task ack(input[182:0] key,input bit err);
   int n;n=wire_acks;stage(1,key,1);wr(0,5,err);
   ck(wire_acks==n+!err,"only exact ACK physically consumes response");
 endtask
 task fence_on;
   @(negedge clk);ingress_fence=1;#1;ck(!bus_req_ready&&!bus_rsp_valid&&!bus_rsp_error&&bus_rsp_rdata===0&&!h_rsp_ready,"fence masks protected ingress");tick();
 endtask
 task fence_off;
   @(negedge clk);ingress_fence=0;lease_token++;bus_req_valid=0;repeat(2)tick();
 endtask
 task lose_wire;
   @(negedge clk);h_rsp_valid=0;h_req_ready=0;h_drained=0;repeat(3)tick();
   @(negedge clk);h_drained=1;h_req_ready=1;tick();
 endtask
 reg[182:0] key1,key2,key3;
 reg[185:0] result1,result2;
 reg[63:0] rnd=64'hfedcba9876543210;
 function automatic [63:0] step(input [63:0] r);return ((r<<13)^r)^(r>>7)^(r<<17);endfunction
 integer n;
 initial begin
   repeat(3)tick();ck(!bus_req_ready&&!bus_rsp_valid,"startup fenced");
   @(negedge clk);rst=0;service_authorized=1;ingress_fence=0;repeat(3)tick();
   rd(0,32'h4e4f3031);rd(1,0);rd(6'h20,0,1);
   wr(6'h10,1,1);wr(0,2,1);wr(0,1);wr(6'h10,5);wr(6'h10,6,1);rd(1,0);
   wr(0,1);wr(6'h10,5);rd(6'h10,0,1);rd(1,10);access(1,6'h11,3,4'b0011,1);rd(1,0);
   wr(0,1);wr(6'h10,5);wr(0,2,1);rd(1,0);
   wr(0,1);for(integer i=0;i<6;i++)wr(6'h10+i,i==5?32'h80000000:0);wr(0,2,1);
   ck(wire_takes==0,"invalid request never reaches real wire");
   key1=req(2,authorized_session,64'hfedcba9876543210,1,16'habcd,32'h87654321);
   begin : valid_fields_invalid_stage
     reg[191:0] w;w={9'b0,key1};
     wr(0,1);for(integer i=1;i<6;i++)wr(6'h10+i,w[i*32+:32]);wr(0,2,1);
     wr(0,1);for(integer i=0;i<6;i++)wr(6'h10+i,w[i*32+:32]|(i==5?32'h80000000:0));wr(0,2,1);
     ck(wire_takes==0,"complete session with incomplete or reserved words cannot launch");
   end
   key2=req(4,authorized_session,64'h1000000002,2,16'hffff,0);
   // Wrong trusted session and unavailable underlying wire are refused locally.
   stage(0,key1^(183'd1<<179));wr(0,2,1);
   @(negedge clk);h_req_ready=0;stage(0,key1);wr(0,2,1);ck(wire_takes==0,"not-ready explicit no-take");
   @(negedge clk);h_req_ready=1;
   submit(key1,1);
   capture(1,0,1,key1,0);
   result1=rsp(key1,1,32'haabbccdd,2);
   answer(result1);
   // Captured WAIT view is historical even after response arrived.
   rd(6'h20,17);rd(6'h27,0);
   capture(2,1,1,key1,result1,0);ack(key1,1);
   for(integer i=0;i<5;i++)access(0,6'h27+i,0,15,0);
   ack(key1,1);access(0,6'h2c,0,15,0);
   ack(key1^(183'd1<<32),1);ck(h_rsp_valid&&!h_drained,"wrong full request does not consume");
   // Fence loses captured view; replacement must recapture/read.
   fence_on();fence_off();rd(6'h20,0,1);ack(key1,1);
   capture(2,1,1,key1,result1);ack(key1,0);
   capture(0,1,1,key1,result1);ck(h_drained,"retired history read-only");
   // Partial stage cancelled on lease change; a held old bus request
   // may not become accepted under a new service token.
   wr(0,1);wr(6'h10,7);
   @(negedge clk);lease_token++;bus_req_valid=1;bus_req_write=1;bus_req_offset=0;bus_req_wdata=2;#1;
   ck(!bus_req_ready&&!bus_rsp_valid,"lease change masks immediately");
   repeat(3)begin tick();ck(!bus_req_ready&&!bus_rsp_valid,"held old request needs low valid");end
   @(negedge clk);bus_req_valid=0;tick();rd(1,0);wr(0,2,1);
   // Loss after real acceptance, no response, no synthetic success/replay.
   submit(key2);fence_on();lose_wire();fence_off();
   capture(4,0,1,key2,0);wr(0,7,1);
   stage(0,key1);wr(0,2,1);ck(wire_takes==2,"ambiguous owner cannot replay");
   wr(0,1);wr(6'h10,55);
   @(negedge clk);authorized_session+=1;#1;ck(!bus_req_ready&&!bus_rsp_valid,"session change fences old stage");tick();tick();
   wr(0,7,0);capture(0,0,1,key2,0);
   // Incorrect echo must remain unconsumed until actual independent loss.
   key3=req(0,authorized_session,3,0,0,0);submit(key3);
   result2=rsp(key3,1,77,0);answer(result2^(186'd1<<182));
   capture(3,0,1,key3,0);ack(key3,1);ck(h_rsp_valid&&!h_drained,"bad wire reply held not acked");
   lose_wire();capture(4,0,1,key3,0);@(negedge clk);authorized_session++;repeat(2)tick();wr(0,7);
   // Response changed after actual capture: reject ACK even with exact
   // read mask; wait for actual wire reset and newer trusted session.
   key3=req(1,authorized_session,4,8,2,1);submit(key3);result2=rsp(key3,1,0,3);answer(result2);
   capture(2,1,1,key3,result2);stage(1,key3);
   // Change the real held response on the same edge as the exact
   // apparent ACK. The combinational live check must prevent consume
   // even before the sequential FAULT state is latched.
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=0;tick();
   @(negedge clk);h_rsp_payload^=186'd4;bus_req_valid=1;bus_req_write=1;bus_req_offset=0;bus_req_wdata=5;bus_req_byteenable=15;#1;
   ck(!h_rsp_ready,"same-edge changed response cannot be consumed");tick();
   ck(bus_rsp_valid&&bus_rsp_error&&h_rsp_valid,"altered held response not acknowledged");
   @(negedge clk);bus_req_valid=0;bus_rsp_ready=1;tick();@(negedge clk);bus_rsp_ready=0;
   lose_wire();@(negedge clk);authorized_session++;repeat(2)tick();wr(0,7);
   // Many full-width requests and exact packed response fields.
   for(integer i=0;i<64;i++)begin
     rnd=step(rnd);key3=req(rnd[2:0],authorized_session,rnd,rnd[6:3],rnd[31:16],rnd[47:16]);
     submit(key3,i%2);
     result2=rsp(key3,i%2,rnd[63:32],i%4);
     if(i%5==0)fence_on();
     answer(result2);
     if(i%5==0)fence_off();
     capture(2,1,1,key3,result2);ack(key3,0);
   end
   // Authorization withdrawal masks read data and does not erase real
   // pending envelope; same lease cannot regain stale captured view.
   key3=req(0,authorized_session,77,0,2,1);submit(key3);result2=rsp(key3,1,22,0);answer(result2);
   @(negedge clk);bus_req_valid=0;tick();
   @(negedge clk);bus_req_valid=1;bus_req_write=0;bus_req_offset=0;#1;ck(bus_req_ready,"identity request");tick();
   ck(bus_rsp_valid&&bus_rsp_rdata==32'h4e4f3031,"identity response held");
   @(negedge clk);service_authorized=0;#1;ck(!bus_req_ready&&!bus_rsp_valid&&bus_rsp_rdata===0,"service revoke masks data");tick();
   ck(h_rsp_valid&&!h_drained&&!h_rsp_ready,"actual underlying owner survives access loss");
   @(negedge clk);service_authorized=1;lease_token++;bus_req_valid=0;repeat(2)tick();
   capture(2,1,1,key3,result2);ack(key3,0);
   ck(wire_takes==wire_acks+3&&h_drained,"three lost/abnormal envelopes not acknowledged");
   $display("PASS ordinary protected packet MMIO %0d comparisons, %0d bus requests, %0d replies, %0d actual envelope takes and %0d exact releases",checks,bus_takes,bus_replies,wire_takes,wire_acks);
   $finish;
 end
 initial begin #20000000;$fatal(1,"check timeout");end
endmodule
