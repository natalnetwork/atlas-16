`timescale 1ns/1ps
// Independent I2C ACK target + I2S receiver. PCM test constants are
// generic digital values, not music or a hardware/sink assertion.
module tb_atlas_hdmi_av_transport #(parameter HD_720P=0);
 reg sys_clk=0,pll_mclk=0,osc=1,board_rst=1,pll_locked=0,audio_enable=1;
 reg video_ready=!HD_720P,reconfiguring=0;
 localparam WRITES=HD_720P?50:47;
 always #10 sys_clk=~sys_clk;
 always #41 if(osc)pll_mclk=~pll_mclk;
 reg [15:0] pcm_left=16'h1234,pcm_right=16'hfedc;
 wire hdmi_mclk,hdmi_sclk,hdmi_lrclk,hdmi_i2s0,scl_low,sda_low,ready,config_ready,clock_ready,fault_sticky,fault_event;
 tri1 scl,sda;wire scl_in=scl,sda_in=sda;reg ack_drive=0,active=0,ack_enable=1;
 assign scl=scl_low?1'b0:1'bz;assign sda=(sda_low||ack_drive)?1'b0:1'bz;
 atlas_hdmi_av_transport #(.I2C_HALF(8),.I2C_WAIT(20),.HD_720P(HD_720P)) dut(.*);
 integer transactions=0,count=0,checks=0,silent_slots=0,left_slots=0,right_slots=0,events=0,slots=0,pos=0;
 reg [15:0] word=0;reg start=0,last_lr=1;
 task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s at %t slot=%d",msg,$time,slots);end endtask
 always @(negedge sda) if(scl&&!board_rst)begin active=1;count=0;end
 always @(posedge sda) if(scl&&active&&!board_rst)begin active=0;transactions=transactions+1;end
 always @(posedge scl) if(active&&!board_rst)count=count+1;
 always @(negedge scl) if(active&&!board_rst)ack_drive=ack_enable&&count<27&&count%9==8;
 always @(negedge clock_ready)begin start=0;last_lr=1;pos=0;word=0;end
 always @(posedge sys_clk)if(fault_event)events=events+1;
 always @(posedge hdmi_sclk)if(clock_ready&&!board_rst)begin
  if(!start)begin if(!hdmi_lrclk)begin start=1;last_lr=0;pos=0;end end
  else if(hdmi_lrclk!=last_lr)begin ck(pos==32,"32 BCLK periods");last_lr=hdmi_lrclk;pos=0;word=0;end
  if(start)begin
   if(pos==0||pos>16)ck(hdmi_i2s0==0,"I2S one-bit delay and padding");
   else word={word[14:0],hdmi_i2s0};
   if(pos==16)begin
    slots=slots+1;
    if(word===0)silent_slots=silent_slots+1;
    else if(!hdmi_lrclk)begin ck(word===pcm_left,"left PCM preserved");left_slots=left_slots+1;end
    else begin ck(word===pcm_right,"right PCM preserved");right_slots=right_slots+1;end
    if(word!==0&&!reconfiguring)ck(config_ready,"data is gated by transmitter configuration");
   end
   pos=pos+1;
  end
 end
 integer old_slots,old_nonzero,expected_configs=1;
 initial begin
  repeat(5)@(negedge sys_clk);board_rst=0;
  repeat(10)@(negedge sys_clk);ck(!ready&&!clock_ready&&!config_ready&&transactions==0,"no PLL, no configuration");
  pll_locked=1;
  if(HD_720P)begin
   wait(clock_ready);repeat(120)begin @(negedge sys_clk);ck(!scl_low&&!sda_low,"I2C held idle without qualified native video");end
   ck(!config_ready&&!ready&&transactions==0,"native video lock gates I2C");
   video_ready=1;
  end
  wait(ready);#1;ck(config_ready&&transactions==WRITES&&!fault_sticky,"one successful AV I2C profile");wait(left_slots>0&&right_slots>0);
  if(HD_720P)begin
   @(negedge sys_clk);reconfiguring=1;video_ready=0;#1;
   ck(!config_ready&&!ready&&clock_ready&&!fault_sticky,"pixel loss withdraws AV without audio PLL reset");
   old_slots=slots;wait(slots>=old_slots+6);old_nonzero=left_slots+right_slots;
   old_slots=slots;wait(slots>=old_slots+6);ck(left_slots+right_slots==old_nonzero&&transactions==WRITES,"pixel loss mutes after drain, no I2C");
   reconfiguring=0;@(negedge sys_clk);video_ready=1;
   wait(ready);#1;expected_configs=2;
   ck(transactions==expected_configs*WRITES,"full AV reconfiguration on video relock");wait(left_slots+right_slots>old_nonzero);
  end
  @(negedge sys_clk);audio_enable=0;old_slots=slots;wait(slots>=old_slots+4);old_nonzero=left_slots+right_slots;
  old_slots=slots;wait(slots>=old_slots+6);ck(left_slots+right_slots==old_nonzero,"PCM mute drains then silence");
  @(negedge sys_clk);audio_enable=1;wait(left_slots+right_slots>old_nonzero);
  #7;pll_locked=0;osc=0;repeat(10)@(negedge sys_clk);ck(fault_sticky&&!ready&&!hdmi_sclk&&!hdmi_i2s0&&events==1,"PLL fault sticky, one event and idle pins");
  pll_locked=1;osc=1;wait(config_ready);#1;ck(!ready&&fault_sticky&&transactions==(expected_configs+1)*WRITES,"no unsafe audio restart");
  old_nonzero=left_slots+right_slots;old_slots=slots;wait(slots>=old_slots+6);ck(left_slots+right_slots==old_nonzero&&events==1,"fault mute after restart");
  @(negedge sys_clk);board_rst=1;active=0;ack_drive=0;ack_enable=0;repeat(5)@(negedge sys_clk);board_rst=0;
  wait(fault_sticky);repeat(5)@(negedge sys_clk);ck(!ready&&events==2&&!scl_low&&!sda_low,"NACK causes one fresh event and releases I2C");
  $display("PASS core PCM to HDMI AV owner HD=%0d %0d checks, %0d slots, %0d fault events",HD_720P,checks,slots,events);$finish;
 end
 initial begin #4000000;$fatal(1,"AV transport timeout");end
endmodule
