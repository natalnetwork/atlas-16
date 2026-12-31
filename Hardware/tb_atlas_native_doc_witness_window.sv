`timescale 1ns/1ps
module tb_atlas_native_doc_witness_window #(parameter integer H_HALF=7,C_HALF=5);
 logic h_clk=0,c_clk=0,reset=1,h_access=1,h_grant_live=1;
 always #H_HALF h_clk=~h_clk;
 always #C_HALF c_clk=~c_clk;
 logic [63:0] h_boot=64'h1111222233334444,h_lease=64'h5555666677778888;
 logic [15:0] h_owner=8;logic [31:0] h_request_id=9;
 logic [4:0] avs_address=0;logic avs_read=0,avs_write=0;
 logic [3:0] avs_byteenable=15;logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;wire avs_waitrequest,h_drained,c_drained,h_nonce_fresh,c_nonce_fresh;
 logic c_grant_live=1,c_mailbox_armed=1,c_mailbox_fenced=0;
 logic [63:0] c_boot=64'h1111222233334444,c_lease=64'h5555666677778888;
 logic [15:0] c_owner=8,c_native_owner=8;
 logic [31:0] c_request_id=9,c_witness_request_id=9,c_version=7,c_delivered_id=0;
 logic [2:0] c_state=3,c_scope=1;
 logic [15:0] c_mode=1,c_bank=0,c_snapshot_owner=8,c_snapshot_mode=1,c_snapshot_bank=0,c_length=513;
 logic c_marker=1,c_frozen=1,c_exclusive=1,c_scrubbed=0;
 atlas_native_doc_witness_window dut(.*);
 wire [351:0] expected={6'd0,c_boot,c_lease,c_owner,c_request_id,c_version,c_scope,c_mode,c_bank,
 c_marker,c_frozen,c_exclusive,c_scrubbed,c_snapshot_owner,c_snapshot_mode,c_snapshot_bank,c_length,c_delivered_id,c_state};
 integer checks=0,i;
 reg [31:0] rdval;
 task ck(input bit yes,input string why);begin if(yes!==1'b1)begin $display("FAIL %s addr=%d result=%h",why,avs_address,avs_readdata);$fatal(1);end checks=checks+1;end endtask
 task idle_bus;begin avs_read=0;avs_write=0;avs_byteenable=15;end endtask
 task read_word(input integer addr,output [31:0] val);begin
 @(negedge h_clk);#0.1;avs_address=addr;avs_read=1;avs_write=0;avs_byteenable=15;#0.1;
 ck(!avs_waitrequest,"bounded register read");val=avs_readdata;@(posedge h_clk);#0.1;idle_bus;
 end endtask
 task write_word(input integer addr,input [31:0] val);begin
 @(negedge h_clk);#0.1;avs_address=addr;avs_writedata=val;avs_write=1;avs_read=0;avs_byteenable=15;#0.1;
 ck(!avs_waitrequest,"bounded register write");@(posedge h_clk);#0.1;idle_bus;
 end endtask
 task wait_status(input [31:0] mask,value);integer n;begin
 n=0;rdval=0;while((rdval&mask)!==value&&n<1000)begin read_word(1,rdval);n=n+1;end
 ck((rdval&mask)==value,"expected status");
 end endtask
 task drain;integer n;begin n=0;while(!h_drained&&n<1000)begin @(negedge h_clk);#0.1;n=n+1;end ck(h_drained,"bounded drained witness");end endtask
 task ready;begin wait_status(32'h31,32'h21);end endtask
 task result(input bit ok);begin wait_status(32'h1c,ok?32'hc:32'h4);end endtask
 task reset_now;begin reset=1;h_access=1;h_grant_live=1;c_grant_live=1;repeat(3)@(posedge c_clk);repeat(4)@(posedge h_clk);#0.1;reset=0;ready;end endtask
 task baseline(input [31:0] nonce,input bit ok,input [351:0] sample);begin
 ready;write_word(2,nonce);result(ok);read_word(3,rdval);ck(rdval==nonce,"exact response nonce");
 for(i=0;i<11;i=i+1)begin read_word(4+i,rdval);ck(rdval==(ok?sample[32*i+:32]:0),"actual word or zero deny");end
 write_word(15,nonce);ready;
 end endtask
 initial begin
 reset_now;drain;repeat(5)@(posedge c_clk);#0.1;ck(h_nonce_fresh&&c_nonce_fresh,"both actual nonce domains fresh after reset");read_word(0,rdval);ck(rdval==32'h31574441,"ADW1 capability");
 read_word(4,rdval);ck(rdval==0,"no sample before query");read_word(3,rdval);ck(rdval==0,"no echo before query");
 baseline(1,1,expected);ck(!h_nonce_fresh&&!c_nonce_fresh,"actual first accepted query consumes both freshness bits");baseline(1,0,0);baseline(2,1,expected);
 c_lease^=1;baseline(3,0,0);c_lease=h_lease;
 c_scope=3;c_state=0;c_marker=0;c_frozen=0;c_exclusive=0;c_scrubbed=1;
 c_snapshot_owner=0;c_snapshot_mode=0;c_snapshot_bank=0;c_length=0;c_delivered_id=c_request_id;
 baseline(4,1,expected);
 // While stalled, a sampled result is held by the actual CDC and no
 // live raw CPU bits may replace the captured sample. Revoke masks all.
 begin reg [351:0] prior;prior=expected;write_word(2,5);result(1);c_version=8;
 for(i=0;i<11;i=i+1)begin read_word(4+i,rdval);ck(rdval==prior[32*i+:32],"held response sample");end
 h_grant_live=0;read_word(1,rdval);ck((rdval&12)==4,"host revoke denies cached result");
 read_word(4,rdval);ck(rdval==0,"host revoke zeroes metadata");
 h_grant_live=1;read_word(1,rdval);ck((rdval&12)==4,"no host result resurrection");
 write_word(15,5);ready;ck(!h_nonce_fresh&&!c_nonce_fresh,"owner revoke/return cannot refresh either nonce domain");
 end
 // A CPU-domain loss while a result is held is synchronized and cannot
 // restore stale sample when the source signal bounces.
 write_word(2,6);result(1);c_grant_live=0;repeat(2)@(posedge c_clk);#0.1;c_grant_live=1;
 repeat(5)@(posedge h_clk);#0.1;result(0);read_word(4,rdval);ck(rdval==0,"CPU poison masks held result");
 write_word(15,6);ready;baseline(7,1,expected);
 // Wrong ACK and concurrent GO latch fault and drain, not a second query.
 write_word(2,8);result(1);write_word(15,9);wait_status(16,16);read_word(4,rdval);ck(rdval==0,"wrong ACK cannot expose result");
 drain;
 reset_now;write_word(2,1);write_word(2,2);wait_status(16,16);drain;
 // Access denial never discloses a capability or payload; losing
 // privilege during an outstanding request drains without resurrection.
 reset_now;write_word(2,1);result(1);h_access=0;read_word(0,rdval);ck(rdval==0,"access denied capability");
 read_word(4,rdval);ck(rdval==0,"access denied sample");repeat(5)@(posedge h_clk);h_access=1;
 wait_status(16,16);read_word(4,rdval);ck(rdval==0,"access recovery cannot expose old response");
 drain;
 reset_now;h_access=0;write_word(2,1);h_access=1;ready;baseline(1,1,expected);
 // Malformed byte enables and dual reads/writes never start a query.
 reset_now;@(negedge h_clk);#0.1;avs_address=2;avs_writedata=9;avs_write=1;avs_byteenable=3;
 @(posedge h_clk);#0.1;idle_bus;wait_status(16,16);ck(h_drained,"partial GO denied");repeat(5)@(posedge c_clk);#0.1;ck(!h_nonce_fresh&&c_nonce_fresh,"malformed host write spoils host freshness without CPU query");
 reset_now;@(negedge h_clk);#0.1;avs_address=2;avs_writedata=9;avs_write=1;avs_read=1;
 @(posedge h_clk);#0.1;idle_bus;wait_status(16,16);ck(h_drained,"dual GO denied");
 reset_now;write_word(2,0);wait_status(16,16);ck(h_drained,"zero nonce denied");repeat(5)@(posedge c_clk);#0.1;ck(!h_nonce_fresh&&c_nonce_fresh,"denied zero nonce is not fresh");
 reset_now;write_word(2,1);result(1);reset=1;#0.1;ck(!h_nonce_fresh&&!c_nonce_fresh,"reset masks both freshness levels immediately");
 read_word(4,rdval);ck(rdval==0,"reset masks pending payload");reset=0;ready;baseline(1,1,expected);
 $display("PASS %0d relative witness window checks H=%0d C=%0d",checks,H_HALF,C_HALF);$finish;
 end
 initial begin #2000000;$fatal(1,"timeout");end
endmodule
