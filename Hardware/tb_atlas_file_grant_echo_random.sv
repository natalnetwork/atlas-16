`timescale 1ns/1ps
module tb_atlas_file_grant_echo_random;
 logic clk=0,rst,cpu_rst,live,armed,fenced,install;
 logic [63:0] transport_boot,transport_lease,offer_boot,offer_lease;
 logic [15:0] transport_owner,offer_owner;
 logic [31:0] offer_epoch;
 logic hack_plus,native_scope,irq_context,cpu_select,cpu_read_intent,cpu_write_intent;
 logic [2:0] cpu_offset;
 wire [15:0] cpu_rdata;wire install_ready,active;
 reg [1023:0] vectors;integer f,i,n,checks=0;
 reg [17:0] pre,post;reg [14:0] ctl;
 atlas_file_grant_echo dut(.*);
 task tick;begin #1;clk=1;#1;clk=0;#1;end endtask
 task cmp(input [17:0] want);begin checks++;if({install_ready,active,cpu_rdata}!==want)$fatal(1,"row %d expected=%h got=%h",i,want,{install_ready,active,cpu_rdata});end endtask
 initial begin
  if(!$value$plusargs("vectors=%s",vectors))$fatal(1,"vectors");
  f=$fopen(vectors,"r");if(!f||$fscanf(f,"%d",n)!=1)$fatal(1,"header");
  rst=1;cpu_rst=0;live=0;armed=0;fenced=0;install=0;transport_boot=0;transport_lease=0;transport_owner=0;offer_boot=0;offer_lease=0;offer_owner=0;offer_epoch=0;hack_plus=0;native_scope=0;irq_context=0;cpu_select=0;cpu_read_intent=0;cpu_write_intent=0;cpu_offset=0;tick;
  for(i=0;i<n;i++)begin
   if($fscanf(f,"%h %h %h %h %h %h %h %h %h %h",
     ctl,
     transport_boot,transport_lease,transport_owner,offer_boot,offer_lease,offer_owner,offer_epoch,pre,post)!=10)$fatal(1,"row parse");
   {rst,cpu_rst,live,armed,fenced,install,hack_plus,native_scope,irq_context,cpu_select,cpu_read_intent,cpu_write_intent,cpu_offset}=ctl; #1;cmp(pre);tick;cmp(post);
  end
  $display("PASS DOS2v random %0d edges %0d checks",n,checks);$finish;
 end
endmodule
