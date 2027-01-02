`timescale 1ns/1ps
module tb_atlas_native_office_intent_cdc #(parameter integer H=7,C=5);
 logic h_clk=0,c_clk=0,h_run=1,c_run=1,reset=1;
 always #H if(h_run)h_clk=~h_clk;
 always #C if(c_run)c_clk=~c_clk;
 logic h_live=1,c_live=1;
 logic [63:0] h_boot=64'h1122334455667788,h_generation=64'h8877665544332211;
 logic [63:0] c_boot=64'h1122334455667788,c_generation=64'h8877665544332211;
 logic [15:0] h_owner=16'h7788,c_owner=16'h7788,c_notice_owner=16'h7788,c_notice_sequence=16'hffff;
 logic [7:0] h_profile=2,h_mode=1,c_profile=2,c_mode=1,c_notice_profile=2,c_notice_mode=1;
 logic h_bank=1,c_bank=1,c_notice_bank=1,c_notice_save=1,c_notice_pending=1;
 logic h_req_valid=0,h_rsp_ready=0;
 logic [31:0] h_query_serial=0,h_query_nonce=0,c_notice_serial=32'h12345678;
 wire h_req_ready,h_rsp_valid,h_rsp_ok,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh;
 wire [31:0] h_rsp_nonce;wire [209:0] h_rsp_sample;
 atlas_native_office_intent_cdc dut(.*);
 int checks=0,n=0;logic [31:0] nonce=0;
 task ck(input bit okay,input string msg);begin if(okay!==1'b1)$fatal(1,"%s nonce=%h response=%b/%b drained=%b/%b",msg,h_query_nonce,h_rsp_valid,h_rsp_ok,h_drained,c_drained);checks++;end endtask
 task hstep;begin @(posedge h_clk);#0.1;end endtask
 task cstep;begin @(posedge c_clk);#0.1;end endtask
 task drain;integer j;begin j=0;while((!h_drained||!c_drained||!h_req_ready)&&j<200)begin hstep;j++;end ck(j<200,"both drained");end endtask
 task issue(input [31:0] s,input [31:0] q);integer j;begin
  drain;@(negedge h_clk);h_query_serial=s;h_query_nonce=q;h_req_valid=1;
  hstep;@(negedge h_clk);h_req_valid=0;
 end endtask
 task response(input bit okay);integer j;begin
  j=0;while(!h_rsp_valid&&j<200)begin hstep;j++;end
  ck(j<200&&h_rsp_nonce==h_query_nonce,"bounded response + exact nonce");
  ck(h_rsp_ok==okay,"response qualification");
  if(okay)ck(h_rsp_sample=={c_boot,c_generation,c_owner,c_profile,c_mode,c_bank,c_notice_serial,c_notice_sequence,c_notice_save},"exact coherent source");
  else ck(h_rsp_sample==0,"denied sample is zero");
 end endtask
 task consume;begin @(negedge h_clk);h_rsp_ready=1;hstep;@(negedge h_clk);h_rsp_ready=0;drain;end endtask
 task query(input [31:0] s,input bit okay);begin nonce++;issue(s,nonce);response(okay);consume;end endtask
 task quiet(input integer cycles);begin repeat(cycles)hstep;end endtask
 initial begin
  repeat(5)hstep;reset=0;drain;ck(h_nonce_fresh&&c_nonce_fresh,"coordinated initial freshness");
  query(0,1);ck(!h_nonce_fresh&&!c_nonce_fresh,"freshness spent");
  query(c_notice_serial,1);query(c_notice_serial+1,0);
  // Query is observation only: no CPU acknowledgment, same notice remains.
  ck(c_notice_pending&&c_notice_serial==32'h12345678,"read-only");
  issue(0,0);response(0);consume;
  issue(0,nonce);response(0);consume;
  h_generation++;query(0,0);h_generation--;
  c_boot++;query(0,0);c_boot--;
  c_notice_owner++;query(0,0);c_notice_owner--;
  c_notice_profile=1;query(0,0);c_notice_profile=2;
  c_notice_mode=2;query(0,0);c_notice_mode=1;
  c_notice_bank=0;query(0,0);c_notice_bank=1;
  c_notice_serial=0;query(0,0);c_notice_serial=32'h12345678;
  c_notice_pending=0;query(0,0);c_notice_pending=1;
  c_live=0;query(0,0);c_live=1;
  h_live=0;query(0,0);h_live=1;
  // Held immutable sample, then actual source changes or withdraws.
  nonce++;issue(0,nonce);response(1);repeat(8)begin hstep;response(1);end
  c_notice_sequence=0;quiet(10);response(0);c_notice_sequence=16'hffff;quiet(8);response(0);consume;
  nonce++;issue(0,nonce);response(1);c_notice_pending=0;quiet(10);response(0);
  c_notice_pending=1;quiet(8);response(0);consume;
  nonce++;issue(0,nonce);response(1);h_owner++;quiet(2);response(0);h_owner--;quiet(8);response(0);consume;
  nonce++;issue(0,nonce);response(1);c_notice_serial++;quiet(10);response(0);consume;
  query(32'h12345678,0);query(c_notice_serial,1);
  // Stop CPU clock after drain: must not invent an answer.
  @(negedge c_clk);c_run=0;nonce++;issue(0,nonce);quiet(20);ck(!h_rsp_valid&&!h_drained,"stopped CPU no response");
  c_run=1;response(1);consume;
  // Stop HPS clock after request; source can change while it sleeps.
  nonce++;issue(0,nonce);@(negedge h_clk);h_run=0;repeat(20)cstep;
  c_notice_pending=0;repeat(20)cstep;h_run=1;quiet(10);response(0);consume;c_notice_pending=1;
  query(0,1);
  // Reset an outstanding request with stopped CPU: nothing crosses until
  // both independently restart; no response remains from prior generation.
  @(negedge c_clk);c_run=0;nonce++;issue(0,nonce);quiet(5);reset=1;quiet(5);
  ck(!h_rsp_valid&&!h_rsp_ok&&!h_nonce_fresh&&!c_nonce_fresh,"reset masks old epoch");
  reset=0;c_run=1;drain;ck(h_nonce_fresh&&c_nonce_fresh,"fresh generation after both release");
  nonce=0;h_generation++;c_generation++;c_notice_serial=1;query(1,1);
  ck(!h_nonce_fresh&&!c_nonce_fresh,"new epoch consumed");
  $display("PASS Office read-only intent CDC H/C=%0d/%0d: %0d checks",H,C,checks);$finish;
 end
 initial begin #10000000;$fatal(1,"watchdog");end
endmodule
