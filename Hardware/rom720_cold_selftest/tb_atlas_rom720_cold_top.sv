`timescale 1ns/1ps
module tb_atlas_rom720_cold_top;
 reg CLOCK_50=0;always #10 CLOCK_50=~CLOCK_50;
 reg KEY0=0,KEY1=1,SW0=1;
 wire [5:0] LED;wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE;wire [23:0] HDMI_TX_D;
 tri1 HDMI_I2C_SCL,HDMI_I2C_SDA;reg slave_low=0;
 assign HDMI_I2C_SDA=slave_low?1'b0:1'bz;
 atlas_rom720_top #(.I2C_HALF_PERIOD(8),.I2C_WAIT_TICKS(24),.DEBOUNCE_CYCLES(4),.HDMI_POWER_SETTLE(10),.HDMI_POLL_CYCLES(10000000)) dut(.*);
 integer checks=0,transfers=0,configs=0;
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s at %t",msg,$time);else checks++;endtask
 task startbit;begin @(negedge HDMI_I2C_SDA);ck(HDMI_I2C_SCL===1,"START while SCL high");end endtask
 task rx(input [7:0] want);reg [7:0] b;begin
   for(integer i=7;i>=0;i--)begin @(posedge HDMI_I2C_SCL);#1;b[i]=HDMI_I2C_SDA;end
   ck(b==want,$sformatf("address/data received %h expected %h",b,want));@(negedge HDMI_I2C_SCL);#1;slave_low=1;
   @(posedge HDMI_I2C_SCL);#1;ck(HDMI_I2C_SDA==0,"slave ACK slot");@(negedge HDMI_I2C_SCL);#1;slave_low=0;
 end endtask
 task tx(input [7:0] v);begin
   slave_low=~v[7];for(integer i=7;i>=0;i--)begin @(posedge HDMI_I2C_SCL);#1;ck(HDMI_I2C_SDA==v[i],"read data bit");
    @(negedge HDMI_I2C_SCL);#1;slave_low=i>0?~v[i-1]:0;end
   @(posedge HDMI_I2C_SCL);#1;ck(HDMI_I2C_SDA==1,"master NACK");@(negedge HDMI_I2C_SCL);#1;
 end endtask
 task stopbit;begin @(posedge HDMI_I2C_SDA);ck(HDMI_I2C_SCL===1,"STOP while SCL high");transfers++;end endtask
 task readreg(input [7:0] a,v);begin startbit;rx(8'h72);rx(a);startbit;rx(8'h73);tx(v);stopbit;end endtask
 task writereg(input [7:0] a,v);begin startbit;rx(8'h72);rx(a);rx(v);stopbit;end endtask
 // Independently pinned legacy register sequence, after explicit power-up.
 reg [15:0] regs[0:36];
 initial begin
   regs[0]=16'h4401;regs[1]=16'h9803;regs[2]=16'h0100;regs[3]=16'h0218;regs[4]=16'h0300;regs[5]=16'h1470;regs[6]=16'h1520;regs[7]=16'h1630;regs[8]=16'h1846;regs[9]=16'h4080;regs[10]=16'h4110;regs[11]=16'h49a8;regs[12]=16'h5510;regs[13]=16'h5628;regs[14]=16'h96f6;regs[15]=16'h7307;regs[16]=16'h761f;regs[17]=16'h9803;regs[18]=16'h9902;regs[19]=16'h9ae0;regs[20]=16'h9c30;regs[21]=16'h9d61;regs[22]=16'ha2a4;regs[23]=16'ha3a4;regs[24]=16'ha504;regs[25]=16'hab40;regs[26]=16'haf16;regs[27]=16'hba60;regs[28]=16'hd1ff;regs[29]=16'hde10;regs[30]=16'he460;regs[31]=16'hfa7d;regs[32]=16'h1702;regs[33]=16'h3b80;regs[34]=16'h5708;regs[35]=16'h4a80;regs[36]=16'h4411;
   wait(KEY0);
   readreg(8'h42,8'he0);writereg(8'h41,8'h10);readreg(8'h41,8'h10);
   for(integer i=0;i<37;i++)writereg(regs[i][15:8],regs[i][7:0]);
   ck(!LED[2],"legacy ACKs not enough");
   readreg(8'h41,8'h10);readreg(8'h42,8'he0);readreg(8'h9e,8'h10);
 end
 task textword(input integer index,input [7:0] ch);reg [15:0] w;begin
   w=dut.core.front_bank?dut.core.text_plane.text1[index]:dut.core.text_plane.text0[index];
   ck(w[7:0]==ch,"published native text");end endtask
 initial begin
   repeat(10)@(posedge CLOCK_50);#1;ck(!LED[1]&&!LED[2]&&!LED[5]&&HDMI_TX_D==0&&!HDMI_TX_DE,"cold reset black");
   @(negedge CLOCK_50);KEY0=1;wait(LED[1]&&LED[2]);#1;ck(transfers==43&&!LED[3],"verified transmitter readiness");
   wait(LED[4]&&LED[5]&&!dut.core.pending&&dut.core.ram_inst.ram[13619]==0);
   textword(0,"A");textword(1,"T");textword(106,"A");wait(HDMI_TX_DE&&HDMI_TX_D==24'hffff00);
   @(negedge CLOCK_50);KEY1=0;repeat(20)@(negedge CLOCK_50);KEY1=1;
   wait(dut.core.demo_done&&!dut.core.pending&&dut.core.ram_inst.ram[13619]==0);
   textword(106+7,"V");textword(212,"A");textword(212+6,"O");
   ck(!LED[3]&&LED[4]&&LED[5],"front panel command complete");
   @(negedge CLOCK_50);#1;dut.pll.sim_force_unlock=1;#1;
   ck(dut.sys_rst&&!HDMI_TX_DE&&HDMI_TX_D==0&&!LED[1],"short lock loss immediately blanks output");
   $display("PASS cold-qualified ROM720 actual top %0d checks, %0d actual I2C transfers, KEY1 VERSION",checks,transfers);$finish;
 end
 initial begin #180000000;$fatal(1,"board watchdog LED=%b pc=%d",LED,dut.core.pc);end
endmodule
