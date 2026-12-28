`timescale 1ns/1ps
// Real guest CPU, timer IRQ and PSG, accelerated timer fixture only.
// No physical output or music; HDMI serialization covered separately.
module tb_atlas_beep_top #(parameter ROM_WORDS=250);
 reg clk=0;always #10 clk=~clk;
 reg[1:0] key=2'b10;reg[3:0] sw=1;
 reg[4:0] ha=0;reg[31:0] hd=0;reg hw=0;wire[31:0] hr;
 wire[15:0] left,right;
 atlas16_top #(.HPS_BOOT_HALT(1)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
     .GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
     .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
     .AUDIO_PCM_LEFT(left),.AUDIO_PCM_RIGHT(right));
 reg[15:0] rom[0:ROM_WORDS-1];integer cycles=0,checks=0,transitions=0,last_change=0,irq_count=0;
 reg[15:0] previous=0;
 task ck(input logic ok,input string why);if(ok!==1'b1)$fatal(1,"%s PC=%h",why,dut.cpu_pc);else checks=checks+1;endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input[4:0] a,input[31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick();@(negedge clk);hw=0;end endtask
 task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick();end endtask
 always @(negedge clk)if(!dut.rst)begin
    cycles=cycles+1;
    if(dut.cpu_irq_accept)begin ck(dut.irq_source==2,"timer IRQ only");irq_count=irq_count+1;end
    ck(left===right&&!dut.snd_sdram_req,"centered stereo duplicate, no PCM fetch");
    if(dut.snd_inst.regs[0]!=0)begin
      ck(dut.snd_inst.regs[0]==25000&&dut.snd_inst.regs[1]==3,"exact guest divider and volume");
      ck(left===16'h0300||left===16'hfd00,"bounded signed tone");
      if(left!=previous)begin
        if(transitions>=2)ck(cycles-last_change==25000,"real oscillator half-period");
        transitions=transitions+1;last_change=cycles;
      end
    end else ck(left===0,"silent outside test");
    previous=left;
 end
 initial begin
    $readmemh("beep.hex",rom);
    repeat(4)tick();@(negedge clk);key[0]=1;repeat(8)tick();
    for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
    host_write(0,6);
    wait(dut.ram_inst.ram[14097]===1||dut.ram_inst.ram[14097]===16'hffff);#1;
    ck(dut.ram_inst.ram[14097]===1&&dut.snd_inst.regs[0]==0&&dut.snd_inst.regs[1]==0,"guest terminated BEEP, both registers silent");
    ck(transitions>=8&&dut.ram_inst.ram[21]>=200&&dut.ram_inst.ram[21]<=201,"200 actual timer ticks, oscillator transitions");
    $display("PASS actual CPU/IRQ/PSG BEEP %0d checks %0d oscillator transitions, %0d timer ticks (accelerated timer fixture)",checks,transitions,dut.ram_inst.ram[21]);$finish;
 end
 initial begin #12000000;$fatal(1,"beep timeout ticks=%0d",dut.ram_inst.ram[21]);end
endmodule
