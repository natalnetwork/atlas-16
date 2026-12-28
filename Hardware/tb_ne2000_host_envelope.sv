`timescale 1ns/1ps
module tb_ne2000_host_envelope;
logic clk=0,rst=1,active=0,open=0; always #5 clk=~clk;
logic [63:0] epoch=0,next_epoch=0;
logic req_valid=0,req_ready; logic [2:0] req_lane=0;
logic [63:0] req_session=0,req_token=0; logic [3:0] req_op=0;
logic [15:0] req_index=0; logic [31:0] req_data=0;
logic rsp_valid,rsp_ready=0,rsp_accepted,fault,drained;
logic [2:0] rsp_lane; logic [63:0] rsp_session,rsp_token;
logic [3:0] rsp_op; logic [15:0] rsp_index;
logic [31:0] rsp_data; logic [1:0] rsp_result;
logic [4:0] p_valid,p_ready=0,p_rvalid=0,p_rready,p_ok=0;
logic [319:0] p_session,p_token,p_rs=0,p_rt=0;
logic [14:0] p_op,p_ro=0; logic [79:0] p_index; logic [159:0] p_data,p_rd=0;
logic [1:0] result_valid=0; logic [127:0] result_session=0,result_token=0;
logic [3:0] result_code=0;
atlas_ne2000_host_envelope dut(.*);
int checks=0;
task ck(input logic ok,input string msg);
  checks++; if(ok!==1'b1) $fatal(1,"check %0d: %s",checks,msg);
endtask
task tick;
  @(posedge clk); #1; @(negedge clk); #1;
endtask
task start(input logic [63:0] e);
  next_epoch=e;open=1;tick();open=0;epoch=e;active=1;#1;
  ck(req_ready&&drained,"fresh active drained");
endtask
task begin_req(input int l,input logic [63:0] s,t,input int o,input int i,input logic [31:0] d);
  req_lane=l;req_session=s;req_token=t;req_op=o;req_index=i;req_data=d;req_valid=1;#1;
  ck(req_ready,"accept envelope");tick();req_valid=0;#1;
endtask
task check_rsp(input int l,input logic [63:0] s,t,input int o,i,input bit ok,input logic [31:0] d,input int code);
  ck(rsp_valid&&rsp_lane==l&&rsp_session==s&&rsp_token==t&&rsp_op==o&&rsp_index==i&&
     rsp_accepted==ok&&rsp_data==d&&rsp_result==code,"full response identity/verdict");
  ck(!req_ready&&!drained&&p_valid==0&&p_rready==0,"held response blocks all new work");
  repeat(3)begin tick();ck(rsp_valid&&rsp_lane==l&&rsp_session==s&&rsp_token==t&&rsp_op==o&&rsp_index==i&&
     rsp_accepted==ok&&rsp_data==d&&rsp_result==code,"response stable"); end
  rsp_ready=1;tick();rsp_ready=0;#1;ck(!rsp_valid,"one response only");
endtask
localparam logic [63:0] E=64'hf123456789abcdef,T=64'h8877665544332211;
task offer(input int l,input logic [63:0] t,input int o,i,input logic [31:0] d);
  repeat(4)begin
    ck(p_valid==(5'b1<<l)&&p_session[l*64+:64]==epoch&&p_token[l*64+:64]==t&&
       p_op[l*3+:3]==o&&p_index[l*16+:16]==i&&p_data[l*32+:32]==d,"exact immutable selected offer");
    ck(!req_ready&&!drained&&p_rready==0,"no early response");
    req_lane=7;req_session=0;req_data=~d;req_token=~t;req_index=16'hffff;req_op=15;tick();
  end
  p_ready=5'b11111;tick();p_ready=0;#1;
  ck(p_valid==0&&p_rready==(5'b1<<l),"only selected response ready");
endtask
task peer_reply(input int l,input logic [63:0] s,t,input int o,input bit ok,input logic [31:0] d);
  p_rvalid=5'b11111;p_rs[l*64+:64]=s;p_rt[l*64+:64]=t;
  p_ro[l*3+:3]=o;p_ok[l]=ok;p_rd[l*32+:32]=d;tick();p_rvalid=0;#1;
endtask
task revoke;
  active=0;#1;
  ck(!req_ready&&!rsp_valid&&p_valid==0&&p_rready==0,"asynchronous output masking");
  tick();ck(drained&&!fault,"drain after edge");
endtask
initial begin
  tick();rst=0;#1;ck(drained&&!req_ready,"inactive");
  start(E);
  for(int l=0;l<5;l++)for(int n=0;n<16;n++)begin
    begin_req(l,E,T+n,1,16'h100+n,32'hfeed1234+n);
    offer(l,T+n,1,16'h100+n,32'hfeed1234+n);
    peer_reply(l,E,T+n,1,n[0],32'ha5ff1234+n);
    check_rsp(l,E,T+n,1,16'h100+n,n[0],l>=2&&n[0]?32'ha5ff1234+n:0,0);
    ck(req_ready&&drained,"normal retire");
  end
  // Unselected responses cannot retire a request. Non-READ payload never leaks.
  begin_req(4,E,T,2,16'hfe01,32'h55aaee66);offer(4,T,2,16'hfe01,32'h55aaee66);
  p_rvalid=5'b01111;repeat(5)begin tick();ck(!rsp_valid&&p_rready==5'b10000,"unselected replies ignored");end
  p_rvalid=0;peer_reply(4,E,T,2,1,32'hdeadbeef);
  check_rsp(4,E,T,2,16'hfe01,1,0,0);
  // Never consume a valid response offered before the actual peer request edge.
  begin_req(2,E,T,1,0,0);p_rvalid=5'b00100;
  repeat(3)begin tick();ck(p_rready==0&&!rsp_valid,"early peer response ignored");end
  p_rvalid=0;offer(2,T,1,0,0);peer_reply(2,E,T,1,1,32'h1234);
  check_rsp(2,E,T,1,0,1,32'h1234,0);
  begin_req(7,E,T,0,32,17);check_rsp(7,E,T,0,32,0,0,0);
  begin_req(0,E^64'h100000000,T,0,3,0);check_rsp(0,E^64'h100000000,T,0,3,0,0,0);
  begin_req(1,E,0,0,3,0);check_rsp(1,E,0,0,3,0,0,0);
  begin_req(4,E,T,8,3,0);check_rsp(4,E,T,8,3,0,0,0);
  begin_req(1,E,T,15,3,0);check_rsp(1,E,T,15,3,0,0,0);
  for(int l=0;l<2;l++)begin
    result_valid[l]=1;result_session[l*64+:64]=E;result_token[l*64+:64]=T;result_code[l*2+:2]=0;
    begin_req(l,E,T,8,0,0);check_rsp(l,E,T,8,0,0,0,0);
    for(int c=1;c<4;c++)begin
      result_code[l*2+:2]=c;
      begin_req(l,E,T,8,0,0);
      result_code[l*2+:2]=0; // stored historical response must survive change
      check_rsp(l,E,T,8,0,1,0,c);
    end
    result_code[l*2+:2]=2;
    begin_req(l,E,T^64'h100000000,8,0,0);check_rsp(l,E,T^64'h100000000,8,0,0,0,0);
    result_session[l*64+:64]=E^64'h100000000;
    begin_req(l,E,T,8,0,0);check_rsp(l,E,T,8,0,0,0,0);
  end
  // Faults in high session, high token and opcode must prevent next offer.
  for(int k=0;k<3;k++)begin
    begin_req(4,epoch,T,2,0,0);offer(4,T,2,0,0);
    peer_reply(4,epoch^(k==0?64'h100000000:0),T^(k==1?64'h100000000:0),k==2?3:2,1,32'h12345678);
    check_rsp(4,epoch,T,2,0,0,0,0);
    ck(fault&&!req_ready&&!drained,"fault persists after verdict retirement");
    revoke();start(E+1+k);
  end
  // Revoke during registered request, waiting peer result, held response.
  begin_req(3,epoch,T,1,0,0);revoke();start(E+4);
  begin_req(2,epoch,T,1,0,0);offer(2,T,1,0,0);revoke();start(E+5);
  begin_req(4,epoch,T,2,0,0);offer(4,T,2,0,0);peer_reply(4,epoch,T,2,1,0);
  ck(rsp_valid&&rsp_accepted,"accepted effect precedes lost verdict");revoke();start(E+6);
  begin_req(4,E+5,T,2,0,0);check_rsp(4,E+5,T,2,0,0,0,0);
  // Unexpected epoch cannot activate, reset must mask an in-flight offer.
  epoch=E+77;#1;ck(!req_ready,"unannounced epoch rejected");active=0;tick();start(E+7);
  begin_req(0,epoch,T,0,0,0);rst=1;#1;
  ck(!rsp_valid&&!req_ready&&!drained&&p_valid==0&&p_rready==0,"reset masks");tick();rst=0;active=0;tick();start(E+8);
  $display("PASS envelope %0d checks",checks);$finish;
end
initial begin #200000;$fatal(1,"timeout");end
endmodule
