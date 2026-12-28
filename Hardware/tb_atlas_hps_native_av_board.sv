`timescale 1ns/1ps
// Exact board top, real Atlas HPS agent/control/guard/core; behavioral
// clocks and bounded native-memory + I2C/HDMI sink fixtures only.
module tb_atlas_hps_native_av_board #(parameter ROM_WORDS=82);
 reg CLOCK_50=0;always #10 CLOCK_50=~CLOCK_50;
 reg [1:0] KEY=2'b10;reg [3:0] SW=1;
 wire [5:0] LED;wire [1:0] GPIO_0_AUDIO;
 wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE;
 wire [23:0] HDMI_TX_D;
 wire HDMI_MCLK,HDMI_SCLK,HDMI_LRCLK,HDMI_I2S0;
 tri1 HDMI_I2C_SCL,HDMI_I2C_SDA;
 reg ack_drive=0,active=0;
 integer transactions=0,i2c_count=0;
 assign HDMI_I2C_SDA=ack_drive?1'b0:1'bz;
 atlas_hps_ddr_board_top #(.NATIVE_720P(1),.ENABLE_HDMI_AUDIO(1),.I2C_HALF(8),.I2C_WAIT(20)) dut(
  .CLOCK_50(CLOCK_50),.KEY(KEY),.SW(SW),.LED(LED),.GPIO_0_AUDIO(GPIO_0_AUDIO),
  .GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
  .HDMI_TX_CLK(HDMI_TX_CLK),.HDMI_TX_HS(HDMI_TX_HS),.HDMI_TX_VS(HDMI_TX_VS),.HDMI_TX_DE(HDMI_TX_DE),.HDMI_TX_D(HDMI_TX_D),
  .HDMI_I2C_SCL(HDMI_I2C_SCL),.HDMI_I2C_SDA(HDMI_I2C_SDA),
  .HDMI_MCLK(HDMI_MCLK),.HDMI_SCLK(HDMI_SCLK),.HDMI_LRCLK(HDMI_LRCLK),.HDMI_I2S0(HDMI_I2S0));
 integer checks=0,pos=0,left_nonzero=0,right_nonzero=0,audio_slots=0;
 reg [15:0] word=0;reg last_lr=1,started=0;
 reg [23:0] i2c_word=0;
 task ck(input logic yes,input string msg);
  if(yes!==1'b1)$fatal(1,"%s time=%t",msg,$time);else checks=checks+1;
 endtask
 always @(negedge HDMI_I2C_SDA)if(HDMI_I2C_SCL&&KEY[0])begin active=1;i2c_count=0;i2c_word=0;end
 always @(posedge HDMI_I2C_SCL)if(active)begin
  if(i2c_count<27&&i2c_count%9!=8)i2c_word={i2c_word[22:0],HDMI_I2C_SDA};
  i2c_count=i2c_count+1;
 end
 always @(negedge HDMI_I2C_SCL)if(active)ack_drive=i2c_count<27&&i2c_count%9==8;
 always @(posedge HDMI_I2C_SDA)if(HDMI_I2C_SCL&&active)begin
  active=0;ck(i2c_count==28&&i2c_word[23:16]==8'h72,"board I2C write");
  case(transactions%50)
   0:ck(i2c_word[15:0]==16'h4401,"packets disabled first");
   13:ck(i2c_word[15:0]==16'h5628,"native aspect");
   32:ck(i2c_word[15:0]==16'h1702,"native input aspect");
   34:ck(i2c_word[15:0]==16'h5708,"RGB range");
   49:ck(i2c_word[15:0]==16'h4479,"AV enabled last");
   default:;
  endcase
  transactions=transactions+1;
 end
 always @(posedge HDMI_SCLK)if(KEY[0]&&dut.av.clock_ready)begin
  if(!started)begin if(!HDMI_LRCLK)begin started=1;last_lr=0;pos=0;end end
  else if(HDMI_LRCLK!=last_lr)begin ck(pos==32,"I2S slot length");last_lr=HDMI_LRCLK;pos=0;word=0;end
  if(started)begin
   if(pos==0||pos>16)ck(HDMI_I2S0==0,"I2S delay/pad");
   else word={word[14:0],HDMI_I2S0};
   if(pos==16)begin
    audio_slots=audio_slots+1;
    if(word!=0)begin
     ck(word==16'h0100||word==16'hff00,"real guest square signed PCM");
     if(!HDMI_LRCLK)left_nonzero=left_nonzero+1;else right_nonzero=right_nonzero+1;
    end
   end
   pos=pos+1;
  end
 end
 task tick;begin @(posedge CLOCK_50);#1;end endtask
 task host(input bit wr,input [4:0] addr,input [31:0] data,output reg [31:0] result);
  begin @(negedge CLOCK_50);while(dut.hps_sys.avs_wait)@(negedge CLOCK_50);
   dut.hps_sys.avs_addr=addr;dut.hps_sys.avs_wdata=data;dut.hps_sys.avs_read=!wr;dut.hps_sys.avs_write=wr;
   tick();@(negedge CLOCK_50);dut.hps_sys.avs_read=0;dut.hps_sys.avs_write=0;
   wait(dut.hps_sys.avs_rv||dut.hps_sys.avs_wv);#1;
   ck(dut.hps_sys.avs_response==0&&dut.hps_sys.avs_wv==wr&&!dut.protocol_fault,"actual Avalon response");
   result=dut.hps_sys.avs_rdata;tick();
  end
 endtask
 reg [31:0] r;
 task write_host(input [4:0] addr,input [31:0] data);host(1,addr,data,r);endtask
 task load_word(input [14:0] addr,input [15:0] word);
  begin write_host(2,addr);write_host(3,word);write_host(0,2);repeat(2)tick();end
 endtask
 reg [15:0] rom[0:ROM_WORDS-1];
 integer x,y;
 reg [11:0] font[0:8191];
 integer old_reads;
 initial begin
  $readmemh("probe.hex",rom);$readmemh("atlas_native12x21.hex",font);
  repeat(4)tick();@(negedge CLOCK_50);KEY[0]=1;
  wait(dut.pixel_clock_ready&&dut.guard_quiescent&&dut.client_drained);
  ck(dut.client_hold&&GPIO_0_AUDIO===2'bzz,"initial hold and no GPIO drive");
  write_host(3,32'h08000000);write_host(0,32'ha716dd11);
  wait(dut.guard_enabled);ck(dut.client_hold,"capability arm not run");
  write_host(0,32'ha716dd13);wait(!dut.client_hold);repeat(8)tick();
  ck(dut.core.hack_plus&&dut.core.hps_cpu_halt,"actual board native core boot halt");
  for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
  write_host(0,6);wait(dut.audio_ready);ck(transactions==50&&!dut.audio_fault_sticky,"actual combined board AV init");
  wait(dut.core.ram_inst.ram[23]===16'h1);wait(left_nonzero>0&&right_nonzero>0);
  // External rising edge is inverted source falling edge. The bank
  // adds one more cycle to the observed core native text pipeline.
  wait(dut.core.native_display.path.text_h==0&&dut.core.native_display.path.text_v==0);
  for(y=0;y<21;y=y+1)for(x=0;x<12;x=x+1)begin
    wait(dut.core.native_display.path.text_h==x+8&&dut.core.native_display.path.text_v==y+3);
    @(posedge HDMI_TX_CLK);#0.001;
    ck(HDMI_TX_DE&&HDMI_TX_D===(font[65*32+y][11-x]?24'hffff00:24'h0000aa),"actual board native font");
  end
  write_host(5,65);wait(dut.core.ram_inst.ram[24]===16'h1);
  wait(dut.core.native_display.path.hcount==104&&dut.core.native_display.path.vcount==100);
  @(posedge HDMI_TX_CLK);#0.001;
  ck(HDMI_TX_DE&&HDMI_TX_D===24'h00ff00&&dut.hps_sys.reads>0&&!dut.core.vga_scanout_underflow,
      "native actual guarded DDR graphics at HDMI pins");
  ck(left_nonzero>0&&right_nonzero>0&&!dut.audio_fault_sticky,"real audio concurrently delivered");
  // Raw short PLL fault must blank pins immediately, revoke capability
  // and never allow automatic DDR regrant on relock.
  @(negedge CLOCK_50);dut.hps_sys.service_stall=1;
  wait(dut.hps_sys.av_read&&dut.hps_sys.guard.pending&&!dut.client_drained);
  #2;dut.native_pixel.pll.sim_force_unlock=1;#0.001;
  ck({HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,HDMI_TX_D}===0,"native raw lock loss blanks pins");
  #4;dut.native_pixel.pll.sim_force_unlock=0;
  wait(dut.client_hold);repeat(4)tick();
  ck(!dut.guard_quiescent&&!dut.client_drained&&dut.hps_sys.av_read,"accepted read remains owned during native lock-loss drain");
  @(negedge CLOCK_50);dut.hps_sys.service_stall=0;
  wait(dut.guard_quiescent&&dut.client_drained);
  old_reads=dut.hps_sys.reads;
  wait(dut.pixel_clock_ready);repeat(12)tick();ck(!dut.guard_enabled&&dut.client_hold&&dut.hps_sys.reads==old_reads,
      "relock cannot restore DDR lease");
  wait(dut.audio_ready);ck(transactions==100&&!dut.audio_fault_sticky,"native relock reconfigures AV owner");
  ck(!dut.guard_enabled&&dut.client_hold&&dut.hps_sys.reads==old_reads,"reconfigured HDMI is not a memory grant");
  $display("PASS actual HPS native AV board %0d checks, %0d native reads, %0d stereo slots, %0d nonzero L/R, %0d I2C writes",checks,old_reads,audio_slots,left_nonzero+right_nonzero,transactions);
  $finish;
 end
 initial begin #80000000;$fatal(1,"native AV board timeout");end
endmodule
