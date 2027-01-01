`timescale 1ns/1ps
module tb_atlas_hid_mmio;
 reg clk=0,rst=1,permit=0,accept=0,read_en=0,write_en=0;always #10 clk=~clk;
 reg [4:0] address=0;reg [3:0] byteenable=15;reg [31:0] wdata=0;wire [31:0] rdata;
 wire [15:0] key;wire [31:0] mouse_packed;wire [13:0] mouse_sequence;wire mouse_valid;
 atlas_hid_mmio dut(.*);
 integer checks=0;
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s r=%h key=%h",msg,rdata,key);else checks++;endtask
 task tick;@(posedge clk);#1;endtask
 task wr(input [4:0] a,input [31:0] v,input [3:0] be=15);@(negedge clk);address=a;wdata=v;byteenable=be;accept=1;write_en=1;tick;@(negedge clk);accept=0;write_en=0;byteenable=15;endtask
 task rd(input [4:0] a,input [31:0] expected,input [31:0] mask=32'hffffffff);@(negedge clk);address=a;accept=1;read_en=1;#1;ck((rdata&mask)==expected,$sformatf("read %d expected %h mask %h",a,expected,mask));tick;@(negedge clk);accept=0;read_en=0;endtask
 task reset_case;@(negedge clk);rst=1;permit=0;repeat(3)tick;@(negedge clk);rst=0;repeat(2)tick;endtask
 task qualify;@(negedge clk);permit=1;repeat(5)tick;endtask
 function automatic [31:0] mp(input [9:0] x,input [8:0] y,input [3:0] b,input bit connected);return {8'ha6,connected,b,y,x};endfunction
 initial begin
  reset_case;rd(23,32'h35444948);rd(24,0);wr(25,65);rd(30,2);ck(key==0,"not yet authorized");
  qualify;rd(24,1);rd(28,1);rd(29,0);wr(25,65);rd(24,5);ck(key==0,"stage never writes actual key");wr(27,32'h101);rd(30,1);rd(29,1);rd(28,2);ck(key==65,"first committed key");
  wr(26,mp(853,479,1,1));ck(!mouse_valid,"stage is not visible");wr(27,32'h202);rd(30,1);ck(mouse_valid&&mouse_packed==mp(853,479,1,1)&&mouse_sequence==1,"atomic connected pointer");
  wr(25,0);wr(27,32'h301);ck(key==0,"neutral key");
  wr(25,90);#2;permit=0;#1;ck(key==0&&!mouse_valid,"revoked immediately");#2;permit=1;#1;ck(key==0&&!mouse_valid,"subcycle revoke no replay");repeat(5)tick;rd(24,2);rd(30,4);wr(27,32'h401);ck(key==0,"staged command cannot be replayed after lost authority");
  // Fault cases: duplicate stage, wrong command type, sequence replay,
  // reserved bits, partial byte-enable, invalid key/mouse and no-stage.
  for(integer n=0;n<9;n++)begin
    reset_case;qualify;
    case(n)
       0:begin wr(25,65);wr(25,66);end
       1:begin wr(25,65);wr(27,32'h102);end
       2:begin wr(25,65);wr(27,32'h101);wr(25,66);wr(27,32'h101);end
       3:begin wr(25,32'h10041);wr(27,32'h101);end
       4:wr(25,65,4'b0011);
       5:begin wr(26,mp(854,10,1,1));wr(27,32'h102);end
       6:wr(27,32'h101);
       7:wr(23,0);
       8:begin wr(26,mp(1,1,1,0));wr(27,32'h102);end
    endcase
    rd(24,2);rd(30,3);ck(!mouse_valid&&key==0,"bad command neutralizes HID");wr(25,66);wr(27,32'h301);ck(key==0,"sticky no retry");
  end
  $display("PASS HID5 typed stage/command %0d checks including 9 fault classes and subcycle revoke",checks);$finish;
 end
 initial begin #2000000;$fatal(1,"watchdog");end
endmodule
