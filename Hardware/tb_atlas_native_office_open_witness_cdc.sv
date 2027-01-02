`timescale 1ns/1ps
// Source-only CDC transaction test. Trusted HPS and CPU contexts are
// independent fixture inputs; physical clock constraints are separate.
module tb_atlas_native_office_open_witness_cdc #(
 parameter integer H_HALF=7, C_HALF=5
);
 logic h_clk=0,c_clk=0,reset=1,h_run=1,c_run=1;
 always #H_HALF if(h_run)h_clk=~h_clk;
 always #C_HALF if(c_run)c_clk=~c_clk;
 logic h_grant_live=1,h_req_valid=0,h_rsp_ready=0;
 logic [63:0] h_boot=64'h1111222233334444,h_lease=64'h5555666677778888;
 logic [15:0] h_owner=8;
 logic [31:0] h_request_id=32'h103,h_epoch=3;
 logic [63:0] query_boot,query_lease;
 logic [15:0] query_owner;
 logic [31:0] query_request_id,query_nonce=0;
 wire h_req_ready,h_rsp_valid,h_rsp_ok,h_drained,c_drained;
 wire h_nonce_fresh,c_nonce_fresh;
 wire [31:0] h_rsp_nonce;
 wire [409:0] h_rsp_sample;
 logic c_grant_live=1,c_mailbox_armed=1,c_mailbox_fenced=0;
 logic [63:0] c_boot=64'h1111222233334444,c_lease=64'h5555666677778888;
 logic [15:0] c_owner=8;
 logic [31:0] c_request_id=32'h103,c_witness_request_id=32'h103,c_version=9,c_delivered_id=0,c_epoch=3;
 logic [2:0] c_state=2,c_scope=1;
 logic [7:0] c_flags=13,c_profile=1;
 logic [15:0] c_session=6,c_freeze=6,c_total=260,c_offset=0,c_count=60;
 logic [31:0] c_candidate_crc=0;
 logic c_receiving=1,c_verified=0,c_exclusive=1,c_scrubbed=0;
 atlas_native_office_open_witness_cdc dut(.*);
 integer checks=0,i;
 wire [409:0] expected_sample={c_boot,c_lease,c_owner,c_request_id,c_epoch,c_version,c_scope,c_flags,c_profile,c_session,c_freeze,c_total,c_offset,c_count,
 c_receiving,c_verified,c_exclusive,c_scrubbed,c_delivered_id,c_state,c_candidate_crc};
 task ck(input bit v,input string why);begin if(v!==1'b1)begin
 $display("FAIL %s nonce=%h valid=%b ok=%b sample=%h",why,query_nonce,h_rsp_valid,h_rsp_ok,h_rsp_sample);$fatal(1);end checks=checks+1;end endtask
 task h_tick;begin @(posedge h_clk);#0.1;@(negedge h_clk);#0.1;end endtask
 task c_tick;begin @(posedge c_clk);#0.1;@(negedge c_clk);#0.1;end endtask
 task wait_ready;integer n;begin n=0;while(!h_req_ready&&n<1000)begin h_tick;n=n+1;end ck(h_req_ready,"mailbox ready");end endtask
 task wait_reply;integer n;begin n=0;while(!h_rsp_valid&&n<1000)begin h_tick;n=n+1;end ck(h_rsp_valid,"bounded reply");end endtask
 task query_defaults;begin query_boot=h_boot;query_lease=h_lease;query_owner=h_owner;query_request_id=h_request_id;end endtask
 task submit(input [31:0] nonce);begin
 wait_ready;@(negedge h_clk);#0.1;query_nonce=nonce;h_req_valid=1;#0.1;
 @(posedge h_clk);#0.1;h_req_valid=0;#0.1;
 end endtask
 task take(input bit ok,input [31:0] nonce,input [409:0] sample);begin
 wait_reply;ck(h_rsp_nonce==nonce,"exact request nonce");
 ck(h_rsp_ok==ok,"expected reply admission");
 ck(h_rsp_sample==(ok?sample:410'd0),"coherent response or no metadata on denial");
 @(negedge h_clk);#0.1;h_rsp_ready=1;h_tick;h_rsp_ready=0;#0.1;
 end endtask
 task see(input [31:0] nonce,input bit ok);reg [409:0] samp;begin
 samp=expected_sample;submit(nonce);take(ok,nonce,samp);
 end endtask
 task role(input integer s);begin
 c_scope=s;c_receiving=(s==1||s==2);c_verified=(s==2||s==3||s==4);c_scrubbed=(s==3);
 c_exclusive=(s==1||s==2||s==4);c_candidate_crc=(s==1)?0:32'haf841d5e;
 c_flags[3]=s==3?!c_flags[2]:c_flags[2];
 c_offset=(s==1)?0:c_total;c_count=(s==1)?60:0;
 c_delivered_id=(s==3)?c_request_id:0;c_state=(s==1||s==2)?3:0;
 end endtask
 task restart;begin reset=1;#(H_HALF+C_HALF+2);reset=0;query_defaults;wait_ready;end endtask
 initial begin
 query_defaults;#(H_HALF+C_HALF+3);reset=0;wait_ready;repeat(5)c_tick;repeat(5)h_tick;
 ck(h_nonce_fresh&&c_nonce_fresh,"both actual nonce domains reset and idle");
 see(0,0);repeat(5)c_tick;repeat(5)h_tick;
 ck(dut.h_last_nonce==0&&dut.c_last_nonce==0,"rejected zero never advances numeric high-water");
 ck(!h_nonce_fresh&&!c_nonce_fresh,"a denied zero query still destroys virgin status");
 restart;repeat(5)c_tick;repeat(5)h_tick;ck(h_nonce_fresh&&c_nonce_fresh,"only coordinated reset requalifies virgin state");
 see(1,1);see(1,0);see(0,0);see(2,1); // nonzero, monotonic nonce
 // Fault injection: a corrupted HPS high-water must not bypass the independent CPU high-water.
 force dut.h_last_nonce=0;see(2,0);release dut.h_last_nonce;
 query_boot^=1;see(3,0);query_defaults;see(3,1); // mismatched host context cannot advance highwater
 c_lease^=1;see(4,0);c_lease=h_lease;see(4,0);see(5,1); // independent CPU context, not HPS arguments
 c_owner=9;see(6,0);c_owner=8;
 c_request_id++;see(7,0);c_request_id=h_request_id;
 c_witness_request_id++;see(8,0);c_witness_request_id=c_request_id;
 c_epoch=4;see(9,0);c_epoch=h_epoch;
 c_version=0;see(10,0);c_version=9;
 c_flags=3;see(11,0);c_flags=13;c_profile=4;see(12,0);c_profile=1;
 c_count=61;see(13,0);c_count=60;
 c_verified=1;see(14,0);c_verified=0;
 c_receiving=0;see(15,0);c_receiving=1;
 c_exclusive=0;see(16,0);c_exclusive=1;
 c_scrubbed=1;see(17,0);c_scrubbed=0;
 c_offset=1;see(18,0);c_offset=0;
 c_state=0;see(19,0);c_state=3;
 c_delivered_id=1;see(20,0);c_delivered_id=0;
 role(2);see(21,1);c_count=1;see(22,0);c_count=0;
 c_exclusive=0;see(23,0);c_exclusive=1;role(4);see(24,1);
 c_exclusive=0;see(25,0);c_exclusive=1;role(3);see(26,1);c_delivered_id++;see(27,0);c_delivered_id=c_request_id;
 c_exclusive=1;see(28,0);c_exclusive=0;c_state=5;see(29,0);c_state=0;
 role(0);see(30,0);role(1);c_mailbox_fenced=1;see(31,0);c_mailbox_fenced=0;
 c_mailbox_armed=0;see(32,0);c_mailbox_armed=1;c_grant_live=0;see(33,0);c_grant_live=1;
 h_grant_live=0;see(34,0);h_grant_live=1;see(34,1);
 // HPS should never receive mutable/torn payload after a CPU snapshot
 // launches. Scope transitions without identity changes are legitimate.
 begin reg [409:0] saved; saved=expected_sample;submit(35);wait_reply;
  role(2);c_version=10;repeat(5)h_tick;
  take(1,35,saved);
 end
 // HPS revoke or identity change during backpressure invalidates even
 // the cached response and cannot reanimate it with a bounce.
 submit(36);wait_reply;h_grant_live=0;#0.1;ck(!h_rsp_ok&&h_rsp_sample==0,"host revoke masks held payload");
 h_tick;h_grant_live=1;#0.1;take(0,36,0);see(37,1);
 submit(38);wait_reply;h_request_id++;#0.1;ck(!h_rsp_ok&&h_rsp_sample==0,"host request id mismatch immediately masks");
 h_tick;h_request_id--;#0.1;take(0,38,0);see(39,1);
 // CPU grant loss is sticky in CPU domain, synchronized to HPS;
 // it must not resurrect a held sample if the source signal bounces.
 submit(40);wait_reply;c_grant_live=0;c_tick;c_grant_live=1;repeat(5)h_tick;take(0,40,0);see(41,1);
 submit(42);wait_reply;c_request_id++;c_tick;c_request_id--;repeat(5)h_tick;take(0,42,0);see(43,1);
 // Alter metadata before the actual response launch: sample the current
 // coherent record, not the values present at HPS query submission.
 submit(44);wait(dut.d_req_valid);@(negedge c_clk);#0.1;role(3);c_version=91;take(1,44,expected_sample);
 // Check exact actual receipt-like states under many alternating
 // unrelated clock phases and boundary lengths.
 for(i=0;i<64;i=i+1)begin
  role(1+(i%4));c_version=100+i;c_flags=1+(i%2)+4*(i%2)+8*((c_scope==3)?1-(i%2):(i%2));
  if(c_scope==1)begin c_offset=60*(i%5);c_count=c_total-c_offset>60?60:c_total-c_offset;end
  see(45+i,1);
 end
 // Stop destination while request in flight. Common reset withdraws
 // both sides, even if a clock was stopped at reset assertion.
 role(1);c_session=0;see(109,0);c_session=6;c_freeze=16'h8000;see(110,0);c_freeze=6;
 c_total=298;see(111,0);c_total=260;c_offset=240;c_count=20;see(112,1);c_offset=0;c_count=60;
 submit(113);wait_reply;h_epoch++;#0.1;ck(!h_rsp_ok&&h_rsp_sample==0,"host epoch loss masks held payload");
 h_tick;h_epoch--;take(0,113,0);see(114,1);
 submit(115);wait_reply;c_epoch++;c_tick;c_epoch--;repeat(5)h_tick;take(0,115,0);see(116,1);
 c_candidate_crc=1;see(117,0);c_candidate_crc=0;
 c_flags[3]=!c_flags[2];see(118,0);c_flags[3]=c_flags[2];
 submit(119);wait_reply;c_scope=0;c_tick;role(1);repeat(5)h_tick;take(0,119,0);see(120,1);
 see(32'hffffffff,1);see(0,0);see(1,0);
 wait_ready;c_run=0;submit(117);repeat(4)h_tick;ck(!h_rsp_valid,"stopped CPU cannot invent reply");
 h_req_valid=1;reset=1;#2;ck(!h_rsp_valid&&!h_req_ready&&h_rsp_sample==0,"reset masks both directions");
 repeat(4)h_tick;reset=0;repeat(4)h_tick;ck(!h_req_ready&&!c_nonce_fresh,"no fresh request or CPU nonce proof until stopped CPU resets/releases");
 h_req_valid=1;c_run=1;repeat(12)c_tick;repeat(10)h_tick;ck(!h_req_ready&&!h_rsp_valid,"held pre-reset strobe cannot submit");
 h_req_valid=0;wait_ready;ck(!h_rsp_valid,"old pending request discarded");repeat(5)c_tick;repeat(5)h_tick;ck(h_nonce_fresh&&c_nonce_fresh,"both reset domains independently requalified after stopped CPU");role(1);see(1,1);
 // Stop HPS while an actual sample is held, reset source and both CDC
 // endpoints, then return host clock: old reply must not emerge.
 submit(2);wait_reply;h_run=0;reset=1;#2;ck(!h_rsp_valid&&h_rsp_sample==0,"reset masks stopped host cached reply");
 repeat(5)c_tick;reset=0;repeat(5)c_tick;h_run=1;wait_ready;ck(!h_rsp_valid,"no old held reply after resume");see(1,1);
 ck(h_drained,"host drained after last response");repeat(5)c_tick;ck(c_drained,"CPU drained after last response");
 $display("PASS %0d independent witness CDC checks H=%0d C=%0d",checks,H_HALF,C_HALF);$finish;
 end
 initial begin #2000000;$fatal(1,"timeout");end
endmodule
