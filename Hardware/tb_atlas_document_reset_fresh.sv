`timescale 1ns/1ps
// Source-only independent observation. No durable reset identity is invented.
module tb_atlas_document_reset_fresh;
 logic h_clk=0,cpu_clk=0,reset=1,cpu_rst=0,c_run=1,owner=0;
 always #5 h_clk=~h_clk;
 always #7 if(c_run)cpu_clk=~cpu_clk;
 wire h_fresh,c_fresh,fresh;
 atlas_native_doc_hps_service dut(
  .h_clk(h_clk),.cpu_clk(cpu_clk),.reset(reset),.cpu_rst(cpu_rst),.h_access(1'b1),.adw_access(1'b1),
  .rom_trusted(1'b1),.code_protected(1'b1),.trusted_owner_enabled(owner),.native_owner_live(1'b0),.owner_recovered(1'b0),
  .owner_boot(64'd1),.owner_lease(64'd1),.owner_id(16'd7),
  .afsb_address(8'd0),.afsb_read(1'b0),.afsb_write(1'b0),.afsb_byteenable(4'hf),.afsb_writedata(32'd0),
  .afge_address(5'd0),.afge_read(1'b0),.afge_write(1'b0),.afge_byteenable(4'hf),.afge_writedata(32'd0),
  .adw_address(5'd0),.adw_read(1'b0),.adw_write(1'b0),.adw_byteenable(4'hf),.adw_writedata(32'd0),
  .hack_plus(1'b1),.irq_context(1'b0),.cpu_select_file(1'b0),.cpu_select_echo(1'b0),.cpu_retire(1'b0),
  .cpu_read_intent(1'b0),.cpu_write_intent(1'b0),.cpu_mem_write(1'b0),.bank_owned(1'b0),
  .cpu_addr(16'd0),.cpu_wdata(16'd0),.cpu_file_wdata(16'd0),.cpu_rdata(16'd0),.cpu_pc(15'd0),.selected_page(3'd0),
  .adw_h_nonce_fresh(h_fresh),.adw_c_nonce_fresh_host(c_fresh),.document_reset_fresh(fresh));
 integer checks=0;
 task ck(input logic ok,input string msg);
   if(ok!==1'b1)$fatal(1,"FAIL %s h=%b c=%b fresh=%b",msg,h_fresh,c_fresh,fresh);checks++;
 endtask
 task ticks(input integer n);repeat(n)@(posedge h_clk);#1;endtask
 initial begin
  ticks(10);ck(!fresh&&!h_fresh&&!c_fresh,"common reset hides all bits");
  @(negedge h_clk);reset=0;ticks(30);ck(h_fresh&&c_fresh&&fresh,"both actual nonce reset domains fresh");
  force dut.c_fresh_sync=2'b00;#1;ck(h_fresh&&!c_fresh&&!fresh,"independent CPU reset observation cannot be omitted");release dut.c_fresh_sync;ticks(10);ck(fresh,"actual combined fresh restored from both observations before admission");
  @(negedge h_clk);owner=1;#1;ck(!fresh,"actual owner immediately consumes aggregate freshness before query");
  ticks(3);ck(h_fresh&&c_fresh&&!fresh,"raw nonce-zero not enough after owner");
  @(negedge h_clk);owner=0;ticks(20);ck(h_fresh&&c_fresh&&!fresh,"withdrawal cannot restore the reset proof");
  @(negedge h_clk);cpu_rst=1;ticks(5);cpu_rst=0;ticks(10);ck(!fresh,"partial CPU reset cannot restore proof");
  @(negedge h_clk);c_run=0;reset=1;#1;ck(!fresh&&!h_fresh&&!c_fresh,"common reset dominates stopped CPU");
  ticks(5);@(negedge h_clk);reset=0;ticks(30);ck(!c_fresh&&!fresh,"stopped CPU cannot attest fresh nonce");
  @(negedge h_clk);c_run=1;ticks(30);ck(h_fresh&&c_fresh&&fresh,"both real clocks must process reset before fresh proof");
  @(negedge h_clk);owner=1;ticks(2);owner=0;ticks(10);ck(!fresh,"second unqueried owner still consumes proof");
  $display("PASS %0d actual independent service reset freshness checks",checks);$finish;
 end
 initial begin #200000;$fatal;end
endmodule
