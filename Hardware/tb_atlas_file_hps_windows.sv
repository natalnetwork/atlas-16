`timescale 1ns/1ps
module tb_atlas_file_hps_windows;
 reg h_clk=0,reset;
 always #5 h_clk=~h_clk;
 reg [7:0] h_afsb_address;
 reg [4:0] h_afge_address;
 reg h_afsb_read,h_afsb_write,h_afge_read,h_afge_write;
 reg [3:0] h_afsb_byteenable,h_afge_byteenable;
 reg [31:0] h_afsb_writedata,h_afge_writedata,d_afsb_readdata,d_afge_readdata;
 reg d_afsb_waitrequest,d_afge_waitrequest;
 wire [7:0] d_afsb_address;
 wire [4:0] d_afge_address;
 wire d_afsb_read,d_afsb_write,d_afge_read,d_afge_write;
 wire [3:0] d_afsb_byteenable,d_afge_byteenable;
 wire [31:0] d_afsb_writedata,d_afge_writedata,h_afsb_readdata,h_afge_readdata;
 wire h_afsb_waitrequest,h_afge_waitrequest;
 atlas_file_hps_windows dut(.*);
 integer seed=32'h4a5300bc,i,passes=0;
 initial begin
  for(i=0;i<4096;i=i+1)begin
   @(negedge h_clk);reset=(i%19==0);
   h_afsb_address=$random(seed);h_afge_address=$random(seed);
   {h_afsb_read,h_afsb_write,h_afge_read,h_afge_write}=$random(seed);
   h_afsb_byteenable=$random(seed);h_afge_byteenable=$random(seed);
   h_afsb_writedata=$random(seed);h_afge_writedata=$random(seed);
   d_afsb_readdata=$random(seed);d_afge_readdata=$random(seed);
   {d_afsb_waitrequest,d_afge_waitrequest}=$random(seed);
   #1;
   if(reset)begin
    if({d_afsb_address,d_afsb_read,d_afsb_write,d_afsb_byteenable,d_afsb_writedata,h_afsb_readdata,h_afsb_waitrequest,
        d_afge_address,d_afge_read,d_afge_write,d_afge_byteenable,d_afge_writedata,h_afge_readdata,h_afge_waitrequest}!=='0)
     $fatal(1,"reset forwards access");
   end else begin
    if({d_afsb_address,d_afsb_read,d_afsb_write,d_afsb_byteenable,d_afsb_writedata,h_afsb_readdata,h_afsb_waitrequest}
       !=={h_afsb_address,h_afsb_read,h_afsb_write,h_afsb_byteenable,h_afsb_writedata,d_afsb_readdata,d_afsb_waitrequest})
     $fatal(1,"AFSB mapping failed");
    if({d_afge_address,d_afge_read,d_afge_write,d_afge_byteenable,d_afge_writedata,h_afge_readdata,h_afge_waitrequest}
       !=={h_afge_address,h_afge_read,h_afge_write,h_afge_byteenable,h_afge_writedata,d_afge_readdata,d_afge_waitrequest})
     $fatal(1,"AFGE mapping failed");
   end
   passes=passes+1;
  end
  $display("PASS %0d simultaneous AFSB/AFGE routing/reset checks",passes);$finish;
 end
endmodule
