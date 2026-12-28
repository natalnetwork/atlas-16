`timescale 1ns/1ps
module tb_ne2000_admin_owner;
 logic clk=0,rst=1,ingress_fence=1;
 always #5 clk=~clk;
 logic [63:0] boot_lifetime=64'h9876543210abcdef;
 logic [63:0] access_lifetime=0,access_generation=0;
 logic offer_valid=0,retire_valid=0;
 logic [63:0] offer_epoch=0,offer_arg=0,offer_expected_last=0;
 logic [2:0] offer_op=0;
 logic [194:0] retire_key=0;
 wire offer_ready,retire_ready,command_valid,response_ready;
 logic command_ready=0,response_valid=0;
 wire [194:0] command;
 logic [396:0] response=0;
 wire [63:0] view_lifetime,view_generation,last_id;
 wire [2:0] view_state;
 wire [194:0] view_key;
 wire [396:0] view_response;
 wire view_response_valid,ingress_locked;
 atlas_ne2000_admin_owner dut(.*);
 integer checks=0,takes=0,replies=0;
 always @(posedge clk) if(!rst)begin
   if(command_valid&&command_ready)takes<=takes+1;
   if(response_ready&&response_valid)replies<=replies+1;
 end
 task ck(input logic condition,input string label);
  checks++;
  if(condition!==1'b1)$fatal(1,"check %0d: %s at %0t",checks,label,$time);
 endtask
 task tick;@(posedge clk);#1;endtask
 task access_now;access_lifetime=view_lifetime;access_generation=view_generation;endtask
 task red_ready(input string why);#1;ck(!offer_ready&&!retire_ready,why);endtask
 task set_offer(input [63:0] ep,arg,last,input [2:0] op);
  offer_epoch=ep;offer_arg=arg;offer_expected_last=last;offer_op=op;offer_valid=1;
 endtask
 task new_offer(input [63:0] ep,arg,last,input [2:0] op);
  @(negedge clk);offer_valid=0;tick();
  @(negedge clk);set_offer(ep,arg,last,op);#1;
  ck(offer_ready,"fresh offer admitted");
  tick();ck(view_state==1&&last_id==last+1&&view_key=={ep,last+64'd1,arg,op}&&command_valid&&command==view_key,
             "allocated complete key exactly once");
  @(negedge clk);offer_valid=0;
 endtask
 task send_down;
  @(negedge clk);command_ready=1;#1;ck(command_valid&&command==view_key,"downstream key");
  tick();ck(view_state==2&&!command_valid&&response_ready,"one command taken");
  @(negedge clk);command_ready=0;
 endtask
 function automatic [396:0] make_response(input [194:0] key,input [1:0] result);
  return {key[194:131],key[130:67],key[66:3],64'h123456789abcdef0,
          key[2:0],result,8'ha5,64'hfedcba9876543210,64'h89abcdef76543210};
 endfunction
 task answer(input [396:0] payload,input logic good);
  @(negedge clk);response=payload;response_valid=1;#1;ck(response_ready,"real reply accepted");
  tick();
  if(good)ck(view_state==3&&view_response_valid&&view_response==payload,"complete immutable reply retained");
  else ck(view_state==4&&!view_response_valid&&ingress_locked,"bad response fail closed");
  @(negedge clk);response_valid=0;
 endtask
 task retire(input [194:0] key);
  @(negedge clk);retire_valid=0;tick();
  @(negedge clk);retire_key=key;retire_valid=1;#1;ck(retire_ready,"exact retirement admitted");
  tick();ck(view_state==0&&view_response_valid&&view_key==key,"retired history remains readable");
  @(negedge clk);retire_valid=0;
 endtask
 task coord(input [63:0] life);
  @(negedge clk);rst=1;boot_lifetime=life;ingress_fence=1;
  offer_valid=0;retire_valid=0;response_valid=0;command_ready=0;
  repeat(2)tick();ck(last_id==0&&view_state==0&&!view_response_valid&&view_generation==1,"coordinated lifetime clears");
  @(negedge clk);rst=0;ingress_fence=0;access_now();
  repeat(2)tick();
 endtask

 logic [194:0] first_key,second_key;
 logic [396:0] first_rsp,second_rsp, random_rsp;
 logic [63:0] rnd=64'h913bcdef89a12345;
 function automatic [63:0] step(input [63:0] x);
    return ((x<<13)^x) ^ (x>>7) ^ (x<<17);
 endfunction
 initial begin
  repeat(3)tick();ck(view_lifetime==boot_lifetime&&view_generation==1&&!offer_ready,"startup fenced");
  @(negedge clk);rst=0;access_now();ingress_fence=0;
  repeat(2)tick();
  // Read-only discovery has a nonzero owner ID, epoch=0.
  new_offer(0,0,0,0);first_key=view_key;first_rsp=make_response(first_key,2);
  // Fencing before downstream take, including changed stale service fields.
  @(negedge clk);ingress_fence=1;set_offer(9,8,1,5);retire_valid=1;retire_key=first_key;
  red_ready("loss immediately fences ingress");
  repeat(4)begin tick();ck(command_valid&&command==first_key&&last_id==1&&view_generation==2,"held offer retained across fence");end
  send_down();answer(first_rsp,1);
  repeat(3)begin tick();ck(view_response==first_rsp&&view_response_valid&&view_state==3,"reply held during fence");end
  @(negedge clk);ingress_fence=0;
  repeat(2)begin tick();red_ready("old generation cannot retire");end
  @(negedge clk);access_now();
  repeat(2)begin tick();red_ready("held stale valid cannot act after access changes");end
  @(negedge clk);offer_valid=0;retire_valid=0;tick();
  @(negedge clk);access_generation=view_generation-1;retire_valid=1;retire_key=first_key;#1;
  ck(!retire_ready,"fresh valid with old generation still refused");
  tick();ck(view_state==3,"stale generation no retire");
  @(negedge clk);access_now();retire_valid=0;tick();
  @(negedge clk);retire_valid=1;retire_key=first_key^195'd1;#1;
  ck(!retire_ready&&view_state==3,"wrong complete key cannot retire");
  tick();ck(view_state==3&&view_response==first_rsp,"wrong retire no side effect");
  retire(first_key);
  ck(view_response==first_rsp&&last_id==1,"lost retire observation recoverable");
  // Stale expected-last after previous retirement; stale lifetime.
  @(negedge clk);set_offer(0,0,0,0);#1;ck(!offer_ready,"replayed original offer rejected");
  tick();ck(last_id==1&&view_state==0,"replay cannot allocate");
  @(negedge clk);offer_valid=0;tick();
  @(negedge clk);access_lifetime=boot_lifetime^64'h100000000;set_offer(8,9,1,4);#1;ck(!offer_ready,"wrong full lifetime rejected");
  @(negedge clk);offer_valid=0;access_now();tick();
  new_offer(64'hfedcba9876543210,64'h123456789abcdef0,1,4);second_key=view_key;
  second_rsp=make_response(second_key,0);send_down();
  // Fence after CDC take; preserve pending key, no repeat take.
  @(negedge clk);ingress_fence=1;
  repeat(3)begin tick();ck(view_state==2&&!command_valid&&last_id==2&&view_generation==3,"in-flight command survives service loss");end
  @(negedge clk);ingress_fence=0;access_now();repeat(2)tick();
  answer(second_rsp,1);
  @(negedge clk);retire_valid=1;retire_key=first_key;#1;ck(!retire_ready,"old response retire cannot pop new response");
  retire(second_key);ck(view_response==second_rsp&&takes==2&&replies==2,"each accepted offer one wire take and reply");

  // Wrong full-width echoed field locks owner and retains the request.
  new_offer(3,64'hfedcba9876543210,2,5);send_down();
  answer(make_response(view_key^(195'd1<<97),0),0);
  ck(last_id==3&&view_state==4,"fault retains uncertain command");
  @(negedge clk);set_offer(3,0,3,0);retire_valid=1;retire_key=view_key;red_ready("fault cannot retire or allocate");
  coord(64'h1234123412341234);
  new_offer(1,1,0,5);send_down();answer(make_response(view_key,3),0);
  // Lifetime change without system reset is sticky fail-closed.
  coord(64'h2345234523452345);
  @(negedge clk);boot_lifetime=64'hfffffffffffffff0;set_offer(1,1,0,5);
  red_ready("unexpected boot lifetime closes");
  tick();@(negedge clk);boot_lifetime=view_lifetime;offer_valid=0;tick();
  ck(ingress_locked,"lifetime mismatch sticky");
  coord(0);ck(ingress_locked&&!offer_ready,"zero lifetime locked");

  // A stale offer held in IDLE through a fence must see a low-valid
  // edge even if the ingress adapter presents the new generation.
  coord(64'h6543654365436543);
  @(negedge clk);ingress_fence=1;set_offer(1,0,0,0);
  repeat(2)tick();
  @(negedge clk);ingress_fence=0;access_now();
  repeat(2)begin tick();ck(!offer_ready&&last_id==0,"held stale offer needs low-valid rearm");end
  @(negedge clk);offer_valid=0;tick();ck(offer_ready,"fresh low-valid edge rearms ingress");

  // High-entropy round trips exercise every key and reply field and
  // retain committed-but-unretired state across repeated fences.
  coord(64'h7654765476547654);
  for(integer i=0;i<256;i++)begin
    rnd=step(rnd);
    new_offer(rnd,~rnd,last_id,rnd[2:0]);
    random_rsp=make_response(view_key,i%3);
    if(i%4==0)begin
      @(negedge clk);ingress_fence=1;repeat(2)tick();
      ck(command_valid&&command==view_key,"repeated fence before take");
    end
    send_down();
    if(i%4==1)begin
      @(negedge clk);ingress_fence=1;repeat(2)tick();
      ck(view_state==2&&response_ready,"repeated fence after take");
    end
    answer(random_rsp,1);
    if(i%4==2)begin
      @(negedge clk);ingress_fence=1;repeat(2)tick();
      ck(view_state==3&&view_response==random_rsp,"repeated fence after reply");
    end
    @(negedge clk);ingress_fence=0;access_now();repeat(2)tick();
    // Attempt to retire with each of four independently corrupt fields.
    @(negedge clk);retire_valid=1;
    case(i%4)
      0:retire_key=view_key^(195'd1<<194);
      1:retire_key=view_key^(195'd1<<130);
      2:retire_key=view_key^(195'd1<<66);
      3:retire_key=view_key^195'd4;
    endcase
    #1;ck(!retire_ready,"wrong key field refused");tick();
    ck(view_response==random_rsp,"wrong key preserves reply");
    retire(view_key);
    ck(view_response==random_rsp&&last_id==i+1,"exact retired history and monotonic ID");
  end
  // Invalid response in each echoed field independently.
  for(integer j=0;j<4;j++)begin
    coord(64'h8888000000000000+j);
    new_offer(64'habcdef1234567890,64'h0123456789abcdef,0,6);send_down();
    random_rsp=make_response(view_key,0);
    case(j)
      0:random_rsp=random_rsp^(397'd1<<396);
      1:random_rsp=random_rsp^(397'd1<<332);
      2:random_rsp=random_rsp^(397'd1<<268);
      3:random_rsp=random_rsp^(397'd1<<140);
    endcase
    answer(random_rsp,0);
    ck(view_state==4&&last_id==1,"wrong full echo field keeps uncertain command");
  end

  // Full 64-bit allocation boundary. Force used only to reach
  // otherwise impractical counters in simulation.
  coord(64'h3456345634563456);
  @(negedge clk);force dut.last_id=64'hfffffffffffffffe;#1;release dut.last_id;
  new_offer(1,0,64'hfffffffffffffffe,1);send_down();
  answer(make_response(view_key,0),1);retire(view_key);
  @(negedge clk);set_offer(1,0,64'hffffffffffffffff,0);#1;
  ck(!offer_ready&&last_id==64'hffffffffffffffff,"last ID never wraps");
  tick();ck(view_state==0&&last_id==64'hffffffffffffffff,"exhausted ID cannot allocate");
  coord(64'h4567456745674567);
  @(negedge clk);force dut.view_generation=64'hffffffffffffffff;#1;release dut.view_generation;
  access_now();ingress_fence=1;tick();
  ck(view_generation==64'hffffffffffffffff&&ingress_locked,"generation saturation locks");
  @(negedge clk);ingress_fence=0;tick();
  ck(ingress_locked,"no wrap after fence release");
  $display("PASS retained admin owner %0d checks, %0d wire takes, %0d wire replies",checks,takes,replies);$finish;
 end
 initial begin #50000;$fatal(1,"timeout");end
endmodule
