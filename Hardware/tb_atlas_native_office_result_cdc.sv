`timescale 1ns/1ps
module tb_atlas_native_office_result_cdc #(parameter integer H=7,C=5);
 logic h_clk=0,c_clk=0,h_run=1,c_run=1,reset=1;
 always #H if(h_run)h_clk=~h_clk;
 always #C if(c_run)c_clk=~c_clk;
 localparam [225:0] CTX={64'h123456789abcde01,64'h89abcdef01234567,16'h8123,8'd2,8'd2,1'b1,1'b0,32'd11,32'd22};
 logic [225:0] h_context=CTX,c_context=CTX,c_result_context=CTX;
 logic h_live=1,c_live=1,c_notice_pending=1,c_result_pending=1,c_native_clean=1,c_gate_free=1;
 logic c_canceled=0;logic [8:0] c_index=9'd17;
 logic h_req_valid=0,h_rsp_ready=0;logic [31:0] h_query_nonce=0;
 wire h_req_ready,h_rsp_valid,h_rsp_ok,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh;
 wire [31:0] h_rsp_nonce;wire [235:0] h_rsp_sample;
 atlas_native_office_result_cdc dut(.*);
 int checks=0;logic [31:0] nonce=0;
 task ck(input bit ok,input string msg);begin if(ok!==1'b1)$fatal(1,"%s nonce=%h valid=%b ok=%b drains=%b/%b",msg,h_query_nonce,h_rsp_valid,h_rsp_ok,h_drained,c_drained);checks++;end endtask
 task hstep;begin @(posedge h_clk);#0.1;end endtask
 task cstep;begin @(posedge c_clk);#0.1;end endtask
 task drain;integer j;begin j=0;while((!h_drained||!c_drained||!h_req_ready)&&j<250)begin hstep;j++;end ck(j<250,"joint drain");end endtask
 task issue(input [31:0] q);begin drain;@(negedge h_clk);h_query_nonce=q;h_req_valid=1;hstep;@(negedge h_clk);h_req_valid=0;end endtask
 task response(input bit ok);integer j;begin j=0;while(!h_rsp_valid&&j<250)begin hstep;j++;end
  ck(j<250&&h_rsp_nonce==h_query_nonce,"bounded exact nonce");ck(h_rsp_ok==ok,"qualified response");
  if(ok)ck(h_rsp_sample=={c_result_context,c_canceled,c_index},"exact result sample");else ck(h_rsp_sample==0,"masked denial");
 end endtask
 task consume;begin @(negedge h_clk);h_rsp_ready=1;hstep;@(negedge h_clk);h_rsp_ready=0;drain;end endtask
 task query(input bit ok);begin nonce++;issue(nonce);response(ok);consume;end endtask
 task quiet(input integer n);repeat(n)hstep;endtask
 initial begin
  repeat(5)hstep;reset=0;drain;ck(h_nonce_fresh&&c_nonce_fresh,"fresh only on reset");
  query(1);query(1);ck(!h_nonce_fresh&&!c_nonce_fresh&&c_result_pending,"read-only same result");
  issue(0);response(0);consume;issue(nonce);response(0);consume;
  // Defense in depth: CPU admission itself refuses mismatched actual
  // or requested context, even if the independent HPS comparison would
  // also mask the same response. Observe this internal invariant once.
  c_result_context=CTX^226'd1;nonce++;issue(nonce);response(0);ck(!dut.c_active,"CPU rejects foreign actual result");consume;c_result_context=CTX;
  h_context=CTX^226'd1;nonce++;issue(nonce);response(0);ck(!dut.c_active,"CPU rejects foreign query");consume;h_context=CTX;
  // Every one of the exact context bits must independently agree.
  for(integer b=0;b<226;b++)begin
   h_context=CTX^(226'd1<<b);query(0);h_context=CTX;
   c_context=CTX^(226'd1<<b);query(0);c_context=CTX;
   c_result_context=CTX^(226'd1<<b);query(0);c_result_context=CTX;
  end
  h_context[31:0]=0;c_context=h_context;c_result_context=h_context;query(0);
  h_context=CTX;h_context[63:32]=0;c_context=h_context;c_result_context=h_context;query(0);
  for(integer n=0;n<6;n++)begin
   h_context=CTX;
   case(n)0:h_context[225:162]=0;1:h_context[161:98]=0;2:h_context[97:82]=0;3:h_context[81:74]=0;4:h_context[81:74]=4;5:h_context[73:66]=1;endcase
   c_context=h_context;c_result_context=h_context;query(0);
  end
  h_context=CTX;c_context=CTX;c_result_context=CTX;
  issue(nonce);response(0);consume; // prior malformed-context nonce spent
  h_live=0;query(0);h_live=1;c_live=0;query(0);c_live=1;
  c_notice_pending=0;query(0);c_notice_pending=1;c_result_pending=0;query(0);c_result_pending=1;
  c_native_clean=0;query(0);c_native_clean=1;c_gate_free=0;query(0);c_gate_free=1;
  c_index=255;query(1);c_index=256;query(0);c_index=511;query(0);
  c_canceled=1;c_index=511;query(1);c_index=0;query(0);c_canceled=0;c_index=17;
  // Held response changes invalidate it, and restoration cannot revive it.
  nonce++;issue(nonce);response(1);repeat(6)begin hstep;response(1);end
  c_index=18;quiet(16);response(0);c_index=17;quiet(16);response(0);consume;
  nonce++;issue(nonce);response(1);c_gate_free=0;quiet(16);response(0);c_gate_free=1;quiet(16);response(0);consume;
  nonce++;issue(nonce);response(1);h_context[0]=~h_context[0];quiet(2);response(0);h_context=CTX;quiet(8);response(0);consume;
  // New exact result, no reset of the two nonce high-water marks.
  h_context[63:32]=12;h_context[31:0]=23;c_context=h_context;c_result_context=h_context;c_index=4;query(1);
  // No artificial response if CPU clock stops. Lost proof while HPS stops.
  @(negedge c_clk);c_run=0;nonce++;issue(nonce);quiet(20);ck(!h_rsp_valid&&!h_drained,"stopped CPU");
  c_run=1;response(1);consume;
  nonce++;issue(nonce);@(negedge h_clk);h_run=0;repeat(20)cstep;
  c_result_pending=0;repeat(20)cstep;h_run=1;quiet(16);response(0);consume;c_result_pending=1;
  query(1);
  @(negedge c_clk);c_run=0;nonce++;issue(nonce);quiet(5);reset=1;quiet(5);
  ck(!h_rsp_valid&&!h_rsp_ok&&h_rsp_sample==0&&!h_nonce_fresh&&!c_nonce_fresh,"reset masks old results");
  reset=0;c_run=1;drain;ck(h_nonce_fresh&&c_nonce_fresh,"fresh after common reset");
  nonce=0;h_context[161:98]=64'd2;c_context=h_context;c_result_context=h_context;query(1);
  issue(32'hffffffff);response(1);consume;issue(1);response(0);consume;issue(0);response(0);consume;
  $display("PASS AOR1 result CDC H/C=%0d/%0d: %0d checks",H,C,checks);$finish;
 end
 initial begin #30000000;$fatal(1,"watchdog");end
endmodule
