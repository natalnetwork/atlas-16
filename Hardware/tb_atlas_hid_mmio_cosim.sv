`timescale 1ns/1ps
// Test only: independent authority and accept/read/write stimulus.
module tb_atlas_hid_mmio_cosim;
 reg clk=0,rst=1,permit=0,accept=0,read_en=0,write_en=0;always #10 clk=~clk;
 reg [4:0] address=0;reg [3:0] byteenable=15;reg [31:0] wdata=0;wire [31:0] rdata;
 wire [15:0] key;wire [31:0] mouse_packed;wire [13:0] mouse_sequence;wire mouse_valid;
 atlas_hid_mmio dut(.*);
 integer rc;reg [31:0] op,a,b,v;
 initial begin
  repeat(4)@(posedge clk);@(negedge clk);rst=0;
  rc=$fscanf(32'h80000000,"%h %h %h",op,a,b);
  while(rc==3)begin
    @(negedge clk);v=0;case(op)
      0:begin address=a;accept=1;read_en=1;#1;v=rdata;end
      1:begin address=a;accept=1;write_en=1;wdata=b;end
      2:begin permit=a[0];repeat(5)@(posedge clk);end
      3:begin rst=1;repeat(3)@(posedge clk);@(negedge clk);rst=0;permit=0;end
      default:$fatal(1,"unknown fixture op");
    endcase
    @(posedge clk);#1;$display("R %h %h %h %h %h",v,key,mouse_packed,mouse_sequence,mouse_valid);$fflush();
    accept=0;read_en=0;write_en=0;
    rc=$fscanf(32'h80000000,"%h %h %h",op,a,b);
  end
  $finish;
 end
endmodule
