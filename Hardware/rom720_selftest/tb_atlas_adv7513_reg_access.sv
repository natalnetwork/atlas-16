`timescale 1ns/1ps
module tb_atlas_adv7513_reg_access;
 reg clk=0,rst=1,start=0,read_reg=0;always #10 clk=~clk;
 reg [7:0] address=0,write_data=0;
 wire scl_low,sda_low,busy,done,error;wire [7:0] read_data;
 tri1 scl_in,sda_in;reg slave_low=0,stretch=0;
 assign scl_in=scl_low||stretch?1'b0:1'bz;
 assign sda_in=sda_low||slave_low?1'b0:1'bz;
 atlas_adv7513_reg_access #(.HALF_PERIOD(8),.WAIT_TICKS(24)) dut(.*);
 integer checks=0;
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s at %t",msg,$time);else checks++;endtask
 task startbit;begin @(negedge sda_in);ck(scl_in===1,"START while SCL high");end endtask
 task rx(input [7:0] want,input bit nack);reg [7:0] b;begin
   for(integer i=7;i>=0;i--)begin @(posedge scl_in);#1;b[i]=sda_in;end
   ck(b==want,"address/data received");@(negedge scl_in);#1;slave_low=!nack;
   @(posedge scl_in);#1;ck(sda_in==nack,"slave ACK slot");@(negedge scl_in);#1;slave_low=0;
 end endtask
 task tx(input [7:0] v);begin
   slave_low=~v[7];
   for(integer i=7;i>=0;i--)begin @(posedge scl_in);#1;ck(sda_in==v[i],"read data bit");
    @(negedge scl_in);#1;slave_low=i>0?~v[i-1]:0;end
   @(posedge scl_in);#1;ck(sda_in==1,"master NACK");@(negedge scl_in);#1;
 end endtask
 task stopbit;begin @(posedge sda_in);ck(scl_in===1,"STOP while SCL high");end endtask
 task request(input bit read_,input [7:0] reg_,input [7:0] value);begin @(negedge clk);read_reg=read_;address=reg_;write_data=value;start=1;@(negedge clk);start=0;end endtask
 task result(input bit err,input [7:0] expect_data,input bit compare);begin wait(done);#1;ck(error==err,"terminal result");if(compare)ck(read_data==expect_data,"read data exact");end endtask
 initial begin
   repeat(10)@(negedge clk);rst=0;
   fork begin request(0,8'h41,8'h10);result(0,0,0);end begin startbit;rx(8'h72,0);rx(8'h41,0);rx(8'h10,0);stopbit;end join
   fork begin request(1,8'h42,0);result(0,8'h60,1);end begin startbit;rx(8'h72,0);rx(8'h42,0);startbit;rx(8'h73,0);tx(8'h60);stopbit;end join
   fork begin request(1,8'h9e,0);result(0,8'h10,1);end begin startbit;rx(8'h72,0);rx(8'h9e,0);startbit;rx(8'h73,0);tx(8'h10);stopbit;end join
   fork begin request(0,8'h41,8'h10);result(1,0,0);end begin startbit;rx(8'h72,1);stopbit;end join
   stretch=1;request(1,8'h42,0);result(1,0,0);stretch=0;
   $display("PASS ADV7513 independent I2C register read/write %0d checks",checks);$finish;
 end
 initial begin #2000000;$fatal(1,"timeout state=%d",dut.state);end
endmodule
