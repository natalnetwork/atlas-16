`timescale 1ns/1ps
// Real Atlas core HPS-loaded tiny square-wave register exercise; generic
// digital test values, not music. Transport fault is a synchronous pulse.
module tb_atlas_hdmi_pcm_port;
 reg clk=0;always #10 clk=~clk;
 reg [1:0] key=2'b10;reg [3:0] sw=0;reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;wire [31:0] hr;
 reg audio_fault=0;wire [15:0] pcm_left,pcm_right;wire audio_enable;
 atlas16_top #(.HDMI_AUDIO_IRQ(1)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
 .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
 .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
 .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
 .AUDIO_PCM_LEFT(pcm_left),.AUDIO_PCM_RIGHT(pcm_right),.AUDIO_PCM_ENABLE(audio_enable),.HDMI_AUDIO_FAULT_EVENT(audio_fault));
 integer checks=0,positive=0,negative=0;
 task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s PC=%h",msg,dut.cpu_pc);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task host_write(input[4:0] a,input[31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
 task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end endtask
 task mode_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;end endtask
 task inject;begin @(negedge clk);audio_fault=1;tick;@(negedge clk);audio_fault=0;repeat(4)tick;end endtask
 task load;begin
  // @4;D=A;@0x6300;M=D; @1;D=A;@0x6301;M=D; @8;0;JMP
  host_write(0,4);load_word(0,4);load_word(1,16'hec10);load_word(2,16'h6300);load_word(3,16'he308);
  load_word(4,1);load_word(5,16'hec10);load_word(6,16'h6301);load_word(7,16'he308);load_word(8,8);load_word(9,16'hea87);
  host_write(0,1);host_write(0,6);
 end endtask
 always@(posedge clk)begin #1;
  if(!dut.rst&&dut.hack_plus&&audio_enable)begin
   ck(pcm_left===dut.snd_mix_left&&pcm_right===dut.snd_mix_right,"actual signed mix reaches core output");
   if(pcm_left==16'h0100)positive=positive+1;
   if(pcm_left==16'hff00)negative=negative+1;
  end else ck(pcm_left===0&&pcm_right===0&&!audio_enable,"Classic and reset PCM silence");
 end
 initial begin
  repeat(4)tick;mode_reset(0);load;repeat(40)tick;inject;
  ck(!dut.irq_ctrl.pending[0],"Classic ignores HDMI transport faults");
  mode_reset(1);load;repeat(80)tick;
  ck(positive>0&&negative>0,"actual tiny square-register exercise");
  inject;ck(dut.irq_ctrl.pending[0],"HDMI fault maps to audio fault IRQ source zero");
  mode_reset(0);ck(!dut.irq_ctrl.pending[0],"mode reset clears audio fault");
  $display("PASS real Atlas signed PCM export and transport IRQ %0d checks",checks);$finish;
 end
 initial begin #200000;$fatal(1,"PCM port timeout");end
endmodule
