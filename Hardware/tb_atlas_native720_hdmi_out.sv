`timescale 1ns/1ps
// Independent source and sink sample edges: entire 27-signal video bus
// must register together, with no color until transmitter ready.
module tb_atlas_native720_hdmi_out;
 reg pixel_clk=0,invalid=1,config_ready=0,run_pixel=1;
 always #6.734 if(run_pixel) pixel_clk=~pixel_clk;
 reg hs=0,vs=0,de=0;reg [23:0] rgb=0;
 wire tx_hs,tx_vs,tx_de,tx_clk;wire [23:0] tx_rgb;
 atlas_native720_hdmi_out dut(.*);
 integer checks=0;
 task ck(input logic yes,input string msg);
  if(yes!==1'b1)$fatal(1,"%s time=%t",msg,$time);else checks=checks+1;
 endtask
 task sink(input [26:0] want);
  @(posedge tx_clk);#0.001;ck({tx_hs,tx_vs,tx_de,tx_rgb}===want,"coherent sampled bus");
 endtask
 initial begin
  repeat(4)@(negedge pixel_clk);ck({tx_hs,tx_vs,tx_de,tx_rgb}===0,"reset blank");
  invalid=0;
  repeat(4)@(negedge pixel_clk);
  for(integer i=0;i<10;i=i+1)begin
   #1;{hs,vs,de,rgb}={i[0],i[1],i[2],24'h574321};
   sink({hs,vs,de,24'd0});
  end
  #1;config_ready=1;
  repeat(3)@(negedge pixel_clk);
  for(integer i=0;i<200;i=i+1)begin
   #1;{hs,vs,de,rgb}={i[0],i[1],i[2],24'(i*17321)};
   sink({hs,vs,de,rgb});
   #1;{hs,vs,de,rgb}=~{hs,vs,de,rgb};#1;
   ck({tx_hs,tx_vs,tx_de,tx_rgb}===~{hs,vs,de,rgb},"no combinational pin changes between source edges");
  end
  #1;invalid=1;#0.001;ck({tx_hs,tx_vs,tx_de,tx_rgb}===0,"async lock loss blanks bus");
  config_ready=0;invalid=0;
  repeat(4)@(negedge pixel_clk);
  #1;{hs,vs,de,rgb}=27'h7ffffff;sink({hs,vs,de,24'd0});
  // Loss with the pixel clock stopped: reset must assert immediately
  // and remain high until two actual receiving clock edges after release.
  @(negedge pixel_clk);run_pixel=0;#1;invalid=1;#0.001;
  ck(dut.pixel_reset_pipe==2'b11&&{tx_hs,tx_vs,tx_de,tx_rgb}===0,"stopped-clock asynchronous assertion");
  invalid=0;#40;ck(dut.pixel_reset_pipe==2'b11,"no asynchronous release while clock stopped");
  run_pixel=1;@(posedge pixel_clk);#0.001;
  ck(dut.pixel_reset_pipe==2'b10&&{tx_hs,tx_vs,tx_de,tx_rgb}===0,"first receiving edge holds reset");
  @(posedge pixel_clk);#0.001;
  ck(dut.pixel_reset_pipe==2'b00&&{tx_hs,tx_vs,tx_de,tx_rgb}===0,"second edge releases conditioner only");
  @(posedge pixel_clk);#0.001;
  ck({tx_hs,tx_vs,tx_de,tx_rgb}==={hs,vs,de,24'd0},"third edge resumes aligned black output");
  $display("PASS native HDMI output launch %0d checks",checks);$finish;
 end
 initial begin #50000;$fatal(1,"output launch timeout");end
endmodule
