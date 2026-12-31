`timescale 1ns/1ps
// DOS2v isolated host-to-native echo, no actual HPS/physical aperture.
module tb_atlas_file_grant_echo;
 logic clk=0,rst=1,cpu_rst=0,live=0,armed=0,fenced=0,install=0;
 logic [63:0] transport_boot=0,transport_lease=0,offer_boot=0,offer_lease=0;
 logic [15:0] transport_owner=0,offer_owner=0;
 logic [31:0] offer_epoch=0;
 logic hack_plus=1,native_scope=1,irq_context=0,cpu_select=1,cpu_read_intent=1,cpu_write_intent=0;
 logic [2:0] cpu_offset=0;
 wire [15:0] cpu_rdata;
 wire install_ready,active;
 integer checks=0;
 atlas_file_grant_echo dut(.*);
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task ck(input logic ok,input string what);checks++;if(ok!==1'b1)$fatal(1,"%s",what);endtask
 task rd(input [2:0] a,input [15:0] wanted);begin cpu_offset=a;#1;ck(cpu_rdata===wanted,"exact scoped echo word");end endtask
 task pulse;begin install=1;tick;install=0;#1;end endtask
 task tag(input [63:0] boot,lease,input [15:0] owner,input [31:0] epoch);
  begin transport_boot=boot;transport_lease=lease;transport_owner=owner;
   offer_boot=boot;offer_lease=lease;offer_owner=owner;offer_epoch=epoch;end
 endtask
 task hidden;begin for(integer i=0;i<8;i++)rd(i,0);end endtask
 task echo;begin rd(0,1);rd(1,offer_owner);rd(2,offer_boot[15:0]);rd(3,offer_boot[31:16]);rd(4,offer_boot[47:32]);rd(5,offer_boot[63:48]);rd(6,offer_epoch[15:0]);rd(7,offer_epoch[31:16]);end endtask
 initial begin
  tick;rst=0;tag(64'h0123456789abcdef,64'hfedcba9876543210,16'h1234,32'h87654321);
  hidden();pulse;ck(!active,"no live transport");live=1;hidden();pulse;ck(!active,"unarmed cannot offer");
  armed=1;fenced=1;pulse;ck(!active,"fenced cannot offer");fenced=0;
  offer_boot^=1;#1;ck(!install_ready,"foreign boot must not be latched");pulse;ck(!active,"foreign boot");offer_boot^=1;
  offer_lease^=1;#1;ck(!install_ready,"foreign lease must not be latched");pulse;ck(!active,"foreign lease");offer_lease^=1;
  offer_owner^=1;#1;ck(!install_ready,"foreign owner must not be latched");pulse;ck(!active,"foreign owner");offer_owner^=1;
  offer_epoch=0;pulse;ck(!active,"zero epoch");
  tag(0,64'hfedcba9876543210,16'h1234,32'h87654321);pulse;ck(!active,"zero boot");
  tag(64'h0123456789abcdef,0,16'h1234,32'h87654321);pulse;ck(!active,"zero lease");
  tag(64'h0123456789abcdef,64'hfedcba9876543210,0,32'h87654321);pulse;ck(!active,"zero owner");
  tag(64'h0123456789abcdef,64'hfedcba9876543210,16'h1234,32'h87654321);
  #1;ck(install_ready,"current bound and armed tuple eligible");pulse;ck(active&&!install_ready,"coherent grant latched");echo();
  native_scope=0;hidden();native_scope=1;irq_context=1;hidden();irq_context=0;
  hack_plus=0;hidden();hack_plus=1;cpu_select=0;hidden();cpu_select=1;
  cpu_read_intent=0;hidden();cpu_write_intent=1;hidden();cpu_read_intent=1;hidden();cpu_write_intent=0;echo();
  // Host inputs may move; frozen snapshot is immutable while current
  // independently witnessed transport tuple remains unchanged.
  offer_epoch=32'hffffffff;#1;ck(!install_ready,"cannot replace live grant");pulse;rd(7,16'h8765);offer_boot=0;offer_owner=0;pulse;
  rd(1,16'h1234);rd(2,16'hcdef);rd(6,16'h4321);rd(7,16'h8765);
  tag(64'h0123456789abcdef,64'hfedcba9876543210,16'h1234,32'h87654321);
  transport_owner^=1;#1;hidden();ck(!active,"owner mismatch hides immediately");tick;transport_owner^=1;
  hidden();pulse;ck(!active,"same grant replay denied after owner mismatch");
  tag(64'h0123456789abcdef,64'h1111222233334444,16'h1235,32'h87654322);pulse;ck(active,"fresh epoch");echo();
  cpu_rst=1;#1;hidden();tick;cpu_rst=0;pulse;ck(!active,"CPU reset cannot replay old epoch");hidden();
  offer_epoch=32'h87654321;pulse;ck(!active,"older epoch refused");
  offer_epoch=32'h87654323;pulse;ck(active,"newer epoch accepted");echo();
  live=0;#1;hidden();install=1;tick;install=0;live=1;hidden();pulse;ck(!active,"revoked epoch cannot reload");
  tag(64'h123456789abcdef0,64'h2222333344445555,16'h3456,1);pulse;ck(active,"new trusted boot");echo();
  armed=0;#1;hidden();tick;armed=1;pulse;ck(!active,"transport drain revokes echo");
  offer_epoch=2;pulse;ck(active,"fresh offer after independent new grant");echo();
  fenced=1;#1;hidden();tick;fenced=0;hidden();pulse;ck(!active,"fence revokes and blocks replay");
  $display("PASS DOS2v grant echo %0d checks",checks);$finish;
 end
endmodule
