`timescale 1ns/1ps
module tb_atlas_office_open_offer_cdc #(parameter integer H=7,C=5);
 logic h_clk=0,c_clk=0;always #H h_clk=~h_clk;always #C c_clk=~c_clk;
 localparam [225:0] CTX={64'd1,64'd88,16'd8,8'd2,8'd2,1'b0,1'b0,32'd1,32'd1};
 localparam [127:0] GRANT={64'd1,32'd1,32'd1};
 logic reset=1,h_live=1,c_live=1,h_valid=0,h_take=0,c_ready=1,c_accepted=0,accept_enable=1;
 logic [225:0] hc=CTX,cc=CTX;logic [127:0] hg=GRANT,cg=GRANT;logic [31:0] nonce=1;
 wire h_ready,h_denied,h_valid_rsp,h_ok,h_drained,c_drained,joint,h_fenced,c_fenced,c_revoke,c_offer;
 wire [31:0] reply_nonce;wire [225:0] offer_ctx;wire [127:0] offer_grant;
 atlas_office_open_offer_cdc dut(.h_clk(h_clk),.c_clk(c_clk),.reset(reset),
   .h_live(h_live),.h_context(hc),.h_grant(hg),.h_req_valid(h_valid),.h_req_ready(h_ready),.h_req_denied(h_denied),.h_nonce(nonce),
   .h_rsp_valid(h_valid_rsp),.h_rsp_ok(h_ok),.h_rsp_ready(h_take),.h_rsp_nonce(reply_nonce),
   .h_drained(h_drained),.c_drained(c_drained),.h_joint_drained(joint),.h_fenced(h_fenced),.c_fenced(c_fenced),.c_revoke(c_revoke),
   .c_live(c_live),.c_context(cc),.c_grant(cg),.c_scheduler_ready(c_ready),.c_scheduler_accepted(c_accepted),
   .c_offer_valid(c_offer),.c_offer_context(offer_ctx),.c_offer_grant(offer_grant));
 int checks=0,offers=0;
 task ck(input bit val,input string msg);if(val!==1'b1)$fatal(1,"%s offers=%0d Hf=%b Cf=%b time=%0t",msg,offers,h_fenced,c_fenced,$time);else checks++;endtask
 always @(posedge c_clk)begin
  if(reset)begin c_accepted<=0;offers<=0;end
  else begin
   c_accepted<=c_offer&&accept_enable;
   if(c_offer)begin ck(offer_ctx==cc&&offer_grant==cg&&c_ready&&c_live&&!c_fenced,"exact independently matched coherent offer");offers<=offers+1;end
   else ck(offer_ctx==0&&offer_grant==0,"no payload when no CPU offer");
  end
 end
 task ht;begin @(negedge h_clk);#0.1;end endtask
 task ct;begin @(negedge c_clk);#0.1;end endtask
 task wait_joint;int i;begin i=0;while(!joint&&i<100)begin ht;i++;end ck(joint&&h_drained&&c_drained,"joint drain bounded");end endtask
 task fresh;begin
  reset=1;h_valid=0;h_take=0;nonce=1;h_live=1;c_live=1;c_ready=1;accept_enable=1;hc=CTX;cc=CTX;hg=GRANT;cg=GRANT;repeat(6)ht;reset=0;
  wait_joint;ck(!h_fenced&&!c_fenced&&!h_valid_rsp&&!c_revoke&&offers==0,"common fresh reset");
 end endtask
 task send(input int non);int i;begin
  ht;nonce=non;#0.1;i=0;while(!h_ready&&i<100)begin ht;i++;end ck(h_ready,"bounded HPS ready");
  h_valid=1;ht;h_valid=0;ck(!h_drained,"offer pending");
 end endtask
 task response(input bit want,input int non);int i;begin
  i=0;while(!h_valid_rsp&&i<100)begin ht;i++;end
  ck(h_valid_rsp&&h_ok==want&&reply_nonce==non,"exact coherent result");
 end endtask
 task take;begin ht;h_take=1;ht;h_take=0;wait_joint;end endtask
 task wait_fence;int i;begin i=0;while(!(h_fenced&&c_fenced&&c_revoke)&&i<100)begin ht;i++;end ck(h_fenced&&c_fenced&&c_revoke,"two-sided fence");end endtask
 initial begin
  fresh;send(1);response(1,1);repeat(5)begin ht;ck(h_ok&&reply_nonce==1&&offers==1,"held accepted reply");end take;
  hc[31:0]=2;cc=hc;hg[127:64]=2;cg=hg;send(2);response(1,2);take;ck(offers==2&&!h_fenced,"two distinct exact jobs without reset");
  ht;nonce=2;h_valid=1;#0.1;ck(h_denied&&!h_ready,"stale host nonce denied before crossing");ht;h_valid=0;wait_fence;ck(offers==2,"no duplicate offer");
  fresh;ht;hc[64]=1;cc=hc;h_valid=1;#0.1;ck(h_denied&&!h_ready,"SAVE denied before crossing");ht;h_valid=0;wait_fence;ck(offers==0,"no SAVE offer");
  fresh;send(1);h_live=0;response(0,1);take;wait_fence;ck(offers<=1,"host loss in flight cannot report admission");
  fresh;cc[97:82]=9;send(1);response(0,1);take;wait_fence;ck(offers==0,"wrong CPU context fenced without offer");
  fresh;cg[63:32]=2;send(1);response(0,1);take;wait_fence;ck(offers==0,"wrong CPU grant fenced");
  fresh;c_ready=0;send(1);response(0,1);take;wait_fence;ck(offers==0,"scheduler not ready");
  fresh;accept_enable=0;send(1);response(0,1);take;wait_fence;ck(offers==1,"actual scheduler rejection");
  fresh;send(1);c_live=0;response(0,1);take;wait_fence;ck(offers==0,"independent CPU loss before offer");
  fresh;send(1);wait(offers==1);ct;c_live=0;response(0,1);take;wait_fence;ck(offers==1,"loss after actual acceptance before reply");
  fresh;send(1);response(1,1);ht;h_live=0;#0.1;ck(!h_ok&&h_fenced,"held historical reply loss masked");take;wait_fence;ck(offers==1,"host loss fenced");
  fresh;send(1);response(1,1);ht;hg[0]=0;#0.1;ck(!h_ok&&h_fenced,"held grant drift masked");take;wait_fence;ck(offers==1,"host drift fenced");
  fresh;send(1);response(1,1);reset=1;#0.1;ck(!h_valid_rsp&&!h_ok&&!c_offer&&!joint,"coordinated reset masks outstanding reply");fresh;send(1);response(1,1);take;ck(offers==1,"only fresh offer after reset");
  $display("PASS offer CDC protocol H:C %0d:%0d checks %0d",H,C,checks);$finish;
 end
endmodule
