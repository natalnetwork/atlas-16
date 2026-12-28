`timescale 1ns/1ps
// Real board wrapper and synchronous native CPU, with behavioral PLL and
// open-drain target only in simulation. No forced memory or guest writes.
module tb_atlas_text720_native_top;
 reg CLOCK_50=0;always #10 CLOCK_50=~CLOCK_50;
 reg KEY0=0;
 wire [5:0] LED;wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE;wire [23:0] HDMI_TX_D;
 tri1 HDMI_I2C_SCL,HDMI_I2C_SDA;
 reg ack=0,ack_enable=1;
 assign HDMI_I2C_SDA=ack?1'b0:1'bz;
 atlas_text720_diag_top #(.I2C_HALF_PERIOD(8),.I2C_WAIT_TICKS(20)) dut(.*);
 integer checks=0,transfers=0,count=0,pixels=0,bytes=0;
 reg active=0;
 reg [23:0] rx=0;
 task ck(input logic condition,input string msg);
   begin checks=checks+1;if(condition!==1'b1)$fatal(1,"%s t=%t",msg,$time);end
 endtask
 always @(negedge HDMI_I2C_SDA)if(HDMI_I2C_SCL&&!dut.sys_rst)begin active=1;count=0;rx=0;end
 always @(posedge HDMI_I2C_SCL)if(active&&!dut.sys_rst)begin
   if(count<27&&count%9!=8)rx={rx[22:0],HDMI_I2C_SDA};count=count+1;
 end
 always @(negedge HDMI_I2C_SCL)if(active&&!dut.sys_rst)ack=ack_enable&&count<27&&count%9==8;
 always @(posedge HDMI_I2C_SDA)if(active&&HDMI_I2C_SCL&&!dut.sys_rst)begin
   active=0;if(ack_enable)begin
      ck(count==28&&rx[23:16]==8'h72,"I2C bus transaction, qualified, exact target");
      if(transfers==0)ck(rx[15:0]==16'h4401,"packets disabled first");
      if(transfers==36)ck(rx[15:0]==16'h4411,"AVI only enabled last");
      transfers=transfers+1;
   end
 end
 reg [15:0] expected_a[0:3603],expected_b[0:3603];
 reg [11:0] font[0:8191];
 reg [26:0] exp0=0,exp1=0,exp2=0,exp3=0;
 integer eh,ev,x,y,index,fh;
 reg [15:0] cw;reg [11:0] glyph;reg [7:0] color;
 function automatic [7:0] pal(input integer k);begin
   case(k)
     0:pal=0;1:pal=8'h02;2:pal=8'h10;3:pal=8'h12;4:pal=8'h80;5:pal=8'h82;6:pal=8'h94;7:pal=8'hb6;
     8:pal=8'h49;9:pal=8'h03;10:pal=8'h1c;11:pal=8'h1f;12:pal=8'he0;13:pal=8'he3;14:pal=8'hfc;15:pal=8'hff;
     default:pal=0;
   endcase
 end endfunction
 integer commits=0,puts=0;
 always @(posedge CLOCK_50)if(!dut.sys_rst)begin
   if(dut.core.stage_put)begin
     ck(dut.core.put_ready&&puts<3604,"native CPU complete ordered cells");
     ck(dut.core.stage_data===(commits==0?expected_a[puts]:expected_b[puts]),"exact native staged word");
     puts=puts+1;
   end
   if(dut.core.stage_commit)begin ck(puts==3604,"complete before commit");commits=commits+1;puts=0;end
   ck(!dut.core.reject&&!dut.core.stage_abort,"native transfer no rejection");
 end
 initial begin
   $readmemh("expected-a.hex",expected_a);$readmemh("expected-b.hex",expected_b);$readmemh("atlas_native12x21.hex",font);
   repeat(10)@(posedge CLOCK_50);#1;
   ck(!LED[1]&&!LED[2]&&!LED[5]&&HDMI_TX_D==0&&!HDMI_TX_DE,"cold reset blanks and inhibits");
   @(negedge CLOCK_50);KEY0=1;
   wait(LED[1]);ck(transfers==0,"no I2C transaction before lock qualification");
   wait(LED[2]);ck(transfers==37&&!LED[3],"complete HDMI init");
   wait(LED[5]);ck(commits==2&&puts==0&&LED[4]&&!LED[3],"two native frames completely published");
   ck(dut.core.front_valid&&!dut.core.front_bank,"second bank is front");
   for(integer j=0;j<3604;j=j+1)ck(dut.core.text_plane.text0[j]===expected_b[j],"actual front word");
   wait(dut.core.hcount==0&&dut.core.vcount==0);
   fh=$fopen("720p-native-board-frame.ppm","wb");ck(fh!=0,"frame file");
   $fwrite(fh,"P6\n1280 720\n255\n");
   for(ev=0;ev<750;ev=ev+1)for(eh=0;eh<1650;eh=eh+1)begin
     @(posedge dut.pix_clk);
     ck(dut.core.hcount==eh&&dut.core.vcount==ev,"raster counters");
     x=eh;y=ev;color=0;
     if(eh<1280&&ev<720)begin
       color=8'h02;
       if(x>=4&&x<1276&&y>=3&&y<717)begin
          index=((y-3)/21)*106+(x-4)/12;cw=expected_b[index];
          glyph=font[cw[7:0]*32+(y-3)%21];color=glyph[11-((x-4)%12)]?pal(cw[11:8]):pal(cw[15:12]);
       end
     end
     exp3=exp2;exp2=exp1;exp1=exp0;exp0={eh>=1390&&eh<1430,ev>=725&&ev<730,eh<1280&&ev<720,
       color[7:5],color[7:5],color[7:6],color[4:2],color[4:2],color[4:3],{4{color[1:0]}}};
     #0.001;
     ck({HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,HDMI_TX_D}===exp3,"registered HDMI RGB/sync pixel");
     ck(HDMI_TX_CLK===1'b0,"forward clock opposite launch edge");
     if(HDMI_TX_DE)begin $fwrite(fh,"%c%c%c",HDMI_TX_D[23:16],HDMI_TX_D[15:8],HDMI_TX_D[7:0]);pixels=pixels+1;end
   end
   $fclose(fh);ck(pixels==921600,"full visible output");
   wait(dut.core.hcount==100&&dut.core.vcount==100);#0.001;
   ck(HDMI_TX_DE,"active before lock loss");
   // Deliberately sub-system-clock pulse: assertion must not be missed.
   @(negedge CLOCK_50);#1;dut.pll.sim_force_unlock=1;#1;
   ck(dut.sys_rst&&dut.pixel_rst&&!HDMI_TX_DE&&HDMI_TX_D==0&&!LED[1],"short loss blanks immediately");
   #1;dut.pll.sim_force_unlock=0;
   repeat(2)@(posedge CLOCK_50);#1;ck(dut.sys_rst&&!LED[5],"loss holds native reset");
   ack_enable=0;transfers=0;active=0;ack=0;commits=0;puts=0;
   wait(LED[1]);wait(LED[3]);#1;ck(!LED[2]&&HDMI_TX_D==0,"NACK after requalification remains black");
   $display("PASS standalone real unscaled native text720 board %0d checks, %0d HDMI pixels, qualified lock/loss/NACK",checks,pixels);
   $finish;
 end
 initial begin #110000000;$fatal(1,"text 720p top timeout");end
endmodule
