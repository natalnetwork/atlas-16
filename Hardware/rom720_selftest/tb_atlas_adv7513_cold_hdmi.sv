`timescale 1ns/1ps
module tb_atlas_adv7513_cold_hdmi;
 reg clk=0,rst=1;always #10 clk=~clk;
 wire scl_low,sda_low,ready,failed,hpd_detected,sink_detected,powered,pll_locked;
 tri1 scl_in,sda_in;reg slave_low=0;
 assign scl_in=scl_low?1'b0:1'bz;
 assign sda_in=sda_low||slave_low?1'b0:1'bz;
 atlas_adv7513_cold_hdmi #(.HALF_PERIOD(8),.WAIT_TICKS(24),.POWER_SETTLE_CYCLES(10),.POLL_CYCLES(100)) dut(.*);
 integer checks=0,transfers=0,configs=0;
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s at %t",msg,$time);else checks++;endtask
 task startbit;begin @(negedge sda_in);ck(scl_in===1,"START while SCL high");end endtask
 task rx(input [7:0] want);reg [7:0] b;begin
   for(integer i=7;i>=0;i--)begin @(posedge scl_in);#1;b[i]=sda_in;end
   ck(b==want,$sformatf("address/data received %h expected %h",b,want));@(negedge scl_in);#1;slave_low=1;
   @(posedge scl_in);#1;ck(sda_in==0,"slave ACK slot");@(negedge scl_in);#1;slave_low=0;
 end endtask
 task tx(input [7:0] v);begin
   slave_low=~v[7];for(integer i=7;i>=0;i--)begin @(posedge scl_in);#1;ck(sda_in==v[i],"read data bit");
    @(negedge scl_in);#1;slave_low=i>0?~v[i-1]:0;end
   @(posedge scl_in);#1;ck(sda_in==1,"master NACK");@(negedge scl_in);#1;
 end endtask
 task stopbit;begin @(posedge sda_in);ck(scl_in===1,"STOP while SCL high");transfers++;end endtask
 task readreg(input [7:0] a,v);begin startbit;rx(8'h72);rx(a);startbit;rx(8'h73);tx(v);stopbit;end endtask
 task writereg(input [7:0] a,v);begin startbit;rx(8'h72);rx(a);rx(v);stopbit;end endtask
 // Independently pinned legacy register sequence, after explicit power-up.
 reg [15:0] regs[0:36];
 initial begin
   regs[0]=16'h4401;regs[1]=16'h9803;regs[2]=16'h0100;regs[3]=16'h0218;regs[4]=16'h0300;regs[5]=16'h1470;regs[6]=16'h1520;regs[7]=16'h1630;regs[8]=16'h1846;regs[9]=16'h4080;regs[10]=16'h4110;regs[11]=16'h49a8;regs[12]=16'h5510;regs[13]=16'h5628;regs[14]=16'h96f6;regs[15]=16'h7307;regs[16]=16'h761f;regs[17]=16'h9803;regs[18]=16'h9902;regs[19]=16'h9ae0;regs[20]=16'h9c30;regs[21]=16'h9d61;regs[22]=16'ha2a4;regs[23]=16'ha3a4;regs[24]=16'ha504;regs[25]=16'hab40;regs[26]=16'haf16;regs[27]=16'hba60;regs[28]=16'hd1ff;regs[29]=16'hde10;regs[30]=16'he460;regs[31]=16'hfa7d;regs[32]=16'h1702;regs[33]=16'h3b80;regs[34]=16'h5708;regs[35]=16'h4a80;regs[36]=16'h4411;
   repeat(10)@(negedge clk);rst=0;
   readreg(8'h42,8'h80);ck(!ready,"not ready without HPD");
   readreg(8'h42,8'he0);writereg(8'h41,8'h10);readreg(8'h41,8'h10);
   for(integer i=0;i<37;i++)writereg(regs[i][15:8],regs[i][7:0]);
   configs++;ck(!ready,"I2C ACKs alone not ready");
   readreg(8'h41,8'h10);readreg(8'h42,8'he0);readreg(8'h9e,8'h00);ck(!ready,"no transmitter PLL lock");
   readreg(8'h41,8'h10);readreg(8'h42,8'he0);readreg(8'h9e,8'h10);wait(ready);#1;ck(hpd_detected&&sink_detected&&powered&&pll_locked&&!failed,"first verified ready");
   readreg(8'h41,8'h50);wait(!ready);#1;ck(failed,"power down invalidates ready");
   readreg(8'h42,8'h80);readreg(8'h42,8'he0);writereg(8'h41,8'h10);readreg(8'h41,8'h10);
   for(integer i=0;i<37;i++)writereg(regs[i][15:8],regs[i][7:0]);
   configs++;
   readreg(8'h41,8'h10);readreg(8'h42,8'he0);readreg(8'h9e,8'h10);wait(ready);#1;ck(configs==2&&ready,"full reconfiguration after hotplug");
   @(negedge clk);rst=1;#1;ck(!scl_low&&!sda_low,"reset releases I2C bus");
   $display("PASS cold HDMI actual I2C wiring %0d checks, %0d transfers, %0d complete configs",checks,transfers,configs);$finish;
 end
 initial begin #20000000;$fatal(1,"timeout policy=%d legacy=%d access=%d ready=%b",dut.policy.state,dut.config_writer.state,dut.access.state,ready);end
endmodule
