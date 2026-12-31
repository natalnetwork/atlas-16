`timescale 1ns/1ps
// Source-only routing test; CPU held and ROM untrusted. No board mapping.
module tb_atlas_document_top_candidate #(parameter integer ENABLE=1,DOCUMENT=1,BAD=0,ADW_ACCESS=1);
 logic clk=0,hclk=0,reset=1,owner_admission=0;always #10 clk=~clk;always #7 hclk=~hclk;
 logic [7:0] a=0;
 logic ar=0,gr=0,dr=0;
 wire [31:0] ard,grd,drd;
 wire aw,gw,dw;
 wire owner_ok,grant,armed,service,echo,aq,gq,dhq,dcq,dquiet,ready;
 wire h_nonce_fresh,c_nonce_fresh,reset_fresh;
 tri [15:0] dq;
 atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.OVERLAY_SELECTOR_FIXTURE(BAD?16'h66c8:16'h64a0),
  .FILE_SERVICE_CANDIDATE(ENABLE),.FILE_DOCUMENT_CANDIDATE(DOCUMENT)) dut(
  .CLOCK_50(clk),.KEY({1'b1,!reset}),.SW(4'd1),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),.SDRAM_DQ(dq),
  .HPS_LW_ADDR(5'd0),.HPS_LW_WDATA(32'd0),.HPS_LW_WRITE(1'b0),.HPS_LW_READ(1'b0),
  .OVERLAY_HOST_HOLD(1'b1),.OVERLAY_LOAD_CMD(5'd0),.OVERLAY_LOAD_PAGES(4'd8),.OVERLAY_LOAD_ADDR(17'd0),.OVERLAY_LOAD_DATA(16'd0),
  .FILE_H_CLK(hclk),.FILE_H_ACCESS(1'b1),.FILE_ROM_TRUSTED(1'b0),
  .FILE_OWNER_ENABLED(owner_admission),.FILE_OWNER_RECOVERED(1'b0),.FILE_OWNER_BOOT(64'd0),.FILE_OWNER_LEASE(64'd0),.FILE_OWNER_ID(16'd0),
  .FILE_AFSB_ADDR(a),.FILE_AFSB_READ(ar),.FILE_AFSB_WRITE(1'b0),.FILE_AFSB_BE(4'hf),.FILE_AFSB_WDATA(32'd0),.FILE_AFSB_RDATA(ard),.FILE_AFSB_WAIT(aw),
  .FILE_AFGE_ADDR(a[4:0]),.FILE_AFGE_READ(gr),.FILE_AFGE_WRITE(1'b0),.FILE_AFGE_BE(4'hf),.FILE_AFGE_WDATA(32'd0),.FILE_AFGE_RDATA(grd),.FILE_AFGE_WAIT(gw),
  .FILE_DOC_CODE_PROTECTED(1'b0),.FILE_ADW_H_ACCESS(ADW_ACCESS!=0),
  .FILE_ADW_ADDR(a[4:0]),.FILE_ADW_READ(dr),.FILE_ADW_WRITE(1'b0),.FILE_ADW_BE(4'hf),.FILE_ADW_WDATA(32'd0),.FILE_ADW_RDATA(drd),.FILE_ADW_WAIT(dw),
  .FILE_OWNER_LIVE(owner_ok),.FILE_GRANT_ACTIVE(grant),.FILE_ARMED(armed),.FILE_SERVICE_ACTIVE(service),.FILE_ECHO_SCOPE(echo),
  .FILE_AFSB_QUIESCENT(aq),.FILE_AFGE_QUIESCENT(gq),.FILE_ADW_H_QUIESCENT(dhq),.FILE_ADW_C_QUIESCENT_HOST(dcq),.FILE_DOCUMENT_QUIESCENT(dquiet),.FILE_MODE_READY(ready),
  .FILE_ADW_H_NONCE_FRESH(h_nonce_fresh),.FILE_ADW_C_NONCE_FRESH_HOST(c_nonce_fresh),.FILE_DOCUMENT_RESET_FRESH(reset_fresh));
 localparam bit valid_profile=ENABLE!=0&&BAD==0&&(DOCUMENT==0||DOCUMENT==1);
 localparam bit valid_doc=valid_profile&&DOCUMENT!=0;
 reg [31:0] x,y,z;
 task check(input logic condition,input string msg);if(condition!==1'b1)$fatal(1,"%s",msg);endtask
 initial begin
  repeat(10)@(posedge clk);@(negedge clk);reset=0;repeat(40)@(posedge clk);
  @(negedge hclk);a=0;ar=1;gr=1;dr=1;#1;x=ard;y=grd;z=drd;
  check(x==(valid_profile?32'h41465342:0),"AFSB capability only correct profile");
  check(y==(valid_profile?32'h41464745:0),"AFGE capability only correct profile");
  check(z==((valid_doc&&ADW_ACCESS!=0)?32'h31574441:0),"ADW capability only document profile");
  @(negedge hclk);a=30;#1;check(ard==(valid_doc?32'h31534e57:0),"WNS1 only document profile");
  check(!owner_ok&&!grant&&!armed&&!service&&!echo,"no untrusted ROM or owner service");
  check(ready==valid_profile,"mode ready only valid file profile");
  if(!valid_doc)check(!dhq&&!dcq&&!dquiet,"disabled ADW drains not fabricated");
  ar=0;gr=0;dr=0;
  check(h_nonce_fresh==valid_doc&&c_nonce_fresh==valid_doc&&reset_fresh==valid_doc,"actual independent freshness, no disabled fabrication");
  @(negedge hclk);owner_admission=1;#1;check(!reset_fresh,"independent owner consumes aggregate immediately");
  repeat(4)@(posedge hclk);@(negedge hclk);owner_admission=0;#1;
  check(!reset_fresh&&h_nonce_fresh==valid_doc&&c_nonce_fresh==valid_doc,"withdrawal does not revive reset proof");
  @(negedge clk);reset=1;repeat(5)@(posedge clk);#1;
  check(!h_nonce_fresh&&!c_nonce_fresh&&!reset_fresh,"physical common reset removes observations");
  @(negedge clk);reset=0;repeat(40)@(posedge clk);#1;
  check(h_nonce_fresh==valid_doc&&c_nonce_fresh==valid_doc&&reset_fresh==valid_doc,"new common reset only restores valid document proof");
  $display("PASS document top source profile enable=%0d doc=%0d bad=%0d adw_access=%0d",ENABLE,DOCUMENT,BAD,ADW_ACCESS);
  $finish;
 end
endmodule
