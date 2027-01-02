`timescale 1ns/1ps
module tb_atlas_office_open_offer_window #(parameter integer H=7,C=5);
 logic h_clk=0,c_clk=0;always #H h_clk=~h_clk;always #C c_clk=~c_clk;
 localparam [225:0] CTX={64'd1,64'd88,16'd8,8'd2,8'd2,1'b0,1'b0,32'd1,32'd1};
 localparam [127:0] GRANT={64'd1,32'd1,32'd1};
 logic reset=1,h_access=1,h_live=1,c_live=1,c_ready=1,c_accepted=0,accept_enable=1;
 logic [225:0] hc=CTX,cc=CTX;logic [127:0] hg=GRANT,cg=GRANT;
 logic [3:0] addr=0,be=15;logic rd=0,wr=0;logic [31:0] wd=0;wire [31:0] data;
 wire waitreq,hd,cd,joint,hf,cf,rev,c_offer;wire [225:0] offer_ctx;wire [127:0] offer_grant;
 atlas_office_open_offer_window dut(.h_clk(h_clk),.c_clk(c_clk),.reset(reset),.h_access(h_access),.h_live(h_live),.h_context(hc),.h_grant(hg),.avs_address(addr),.avs_read(rd),.avs_write(wr),.avs_byteenable(be),.avs_writedata(wd),.avs_readdata(data),.avs_waitrequest(waitreq),.h_drained(hd),.c_drained(cd),.h_joint_drained(joint),.h_fenced(hf),.c_fenced(cf),.c_revoke(rev),.c_live(c_live),.c_context(cc),.c_grant(cg),.c_scheduler_ready(c_ready),.c_scheduler_accepted(c_accepted),.c_offer_valid(c_offer),.c_offer_context(offer_ctx),.c_offer_grant(offer_grant));
 int checks=0,offers=0;
 task ck(input bit val,input string msg);if(val!==1'b1)$fatal(1,"%s offers=%0d Hf=%b Cf=%b time=%0t",msg,offers,hf,cf,$time);else checks++;endtask
 always @(posedge c_clk)begin
  if(reset)begin c_accepted<=0;offers<=0;end
  else begin
   c_accepted<=c_offer&&accept_enable;
   if(c_offer)begin ck(offer_ctx==cc&&offer_grant==cg&&c_ready&&c_live&&!cf,"exact CPU offer");offers<=offers+1;end
   else ck(offer_ctx==0&&offer_grant==0,"idle CPU payload masked");
  end
 end
 task ht;begin @(negedge h_clk);#0.1;end endtask
 task put(input int a,input logic[31:0] v,input logic[3:0] b=15);begin ht;addr=a;wd=v;be=b;wr=1;ht;wr=0;be=15;end endtask
 task get(input int a,output logic[31:0] v);begin ht;addr=a;rd=1;#0.1;v=data;ht;rd=0;end endtask
 task drain;int i;begin i=0;while(!joint&&i<150)begin ht;i++;end ck(joint&&hd&&cd,"joint drain");end endtask
 logic [31:0] v;
 task fresh;begin reset=1;rd=0;wr=0;h_access=1;h_live=1;c_live=1;c_ready=1;accept_enable=1;hc=CTX;cc=CTX;hg=GRANT;cg=GRANT;repeat(6)ht;reset=0;drain;get(0,v);ck(v==32'h31474f41,"AOG1 capability");get(1,v);ck(v==1,"fresh status ready");end endtask
 task load_payload(input int corrupt=-1,input int stop=12);logic [383:0] bits;begin bits={30'd0,hc,hg};if(corrupt>=0)bits[corrupt]=~bits[corrupt];for(int i=0;i<stop;i++)put(i+2,bits[i*32+:32]);end endtask
 task result(input bit want,input int n);int i;begin i=0;get(1,v);while(!v[3]&&!v[4]&&i<150)begin get(1,v);i++;end ck(v[3]&&v[2]==want,"result valid and exact acceptance");get(14,v);ck(v==n,"exact echoed nonce");end endtask
 task reject;begin repeat(15)ht;get(1,v);ck(v[4]&&hf&&!v[2]&&offers==0,"bad staged request denied before CPU offer");end endtask
 initial begin
  fresh;load_payload();get(1,v);ck(v[5]&&!v[0],"complete exact staged");put(14,1);result(1,1);repeat(5)ht;get(14,v);ck(v==1&&offers==1,"held historical response");put(15,1);drain;
  hc[31:0]=2;cc=hc;hg[127:64]=2;cg=hg;load_payload();put(14,2);result(1,2);put(15,2);drain;ck(offers==2&&!hf&&!cf,"two jobs without reset");
  load_payload();put(14,2);repeat(20)ht;ck(hf&&offers==2,"stale nonce never repeats offer");
  fresh;load_payload(-1,11);put(14,1);reject;
  fresh;put(3,0);reject;
  fresh;put(2,hg[31:0]);put(2,hg[31:0]);reject;
  fresh;ht;addr=2;wd=hg[31:0];wr=1;rd=1;ht;wr=0;rd=0;reject;
  fresh;put(2,hg[31:0],3);reject;
  fresh;load_payload(383);put(14,1);reject;
  fresh;load_payload(64);put(14,1);reject;
  fresh;load_payload(200);put(14,1);reject;
  fresh;load_payload();hc[31:0]=2;cc=hc;put(14,1);reject;
  fresh;load_payload(-1,2);h_access=0;repeat(3)ht;h_access=1;reject;
  fresh;load_payload();put(14,0);reject;
  fresh;h_access=0;get(0,v);ck(v==0,"cap hidden without access");put(2,99);h_access=1;get(1,v);ck(v==1,"inaccessible writes ignored without staging");
  fresh;load_payload();cg[63:32]=2;put(14,1);repeat(40)ht;ck(hf&&cf&&offers==0,"independent CPU wrong grant fenced");drain;
  fresh;load_payload();put(14,1);result(1,1);put(15,2);repeat(40)ht;ck(hf&&offers==1,"wrong ACK loses historical response");drain;
  fresh;load_payload();put(14,1);result(1,1);h_live=0;repeat(40)ht;ck(hf&&cf&&offers==1,"host loss fences pending admission");drain;
  fresh;load_payload();put(14,1);result(1,1);reset=1;#0.1;ck(data==0&&!c_offer&&!joint,"reset masks result");fresh;ck(offers==0,"reset clears stage");
  $display("PASS staged OPEN window H:C %0d:%0d checks %0d",H,C,checks);$finish;
 end
endmodule
