`timescale 1ns/1ps
// Optional physical-wrapper boot safety: no instruction retirement until
// HPS explicitly loads and releases the CPU. Classic default unchanged.
module tb_atlas_boot_hold;
 reg clk=0;always #10 clk=~clk;
 reg [1:0] key=2'b10;reg [3:0] sw=0;reg [4:0] addr=0;reg [31:0] data=0;reg wr=0;wire [31:0] rdata;
 integer checks=0,retired=0;
 atlas16_top #(.HPS_BOOT_HALT(1)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
 .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),.GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
 .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
 .HPS_LW_ADDR(addr),.HPS_LW_WDATA(data),.HPS_LW_WRITE(wr),.HPS_LW_READ(1'b1),.HPS_LW_RDATA(rdata));
 task ck(input logic ok,input string msg);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s pc=%h",msg,dut.cpu_pc);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task host_write(input [4:0] a,input[31:0] d);begin @(negedge clk);addr=a;data=d;wr=1;tick;@(negedge clk);wr=0;repeat(2)tick;end endtask
 task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);ck(dut.hps_cpu_halt&&dut.cpu_pc==0,"load while held");end endtask
 always @(posedge clk)if(dut.cpu_retire)retired=retired+1;
 initial begin
  repeat(4)tick;@(negedge clk);key[0]=1;repeat(16)tick;ck(!dut.rst&&dut.hps_cpu_halt&&dut.cpu_pc==0&&retired==0,"power-up hold prevents execution of undefined ROM");
  @(negedge clk);addr=1;#1;ck(rdata[1:0]==2'b11,"host observes initial HALT");
  load_word(0,42);load_word(1,16'hec10);load_word(2,123);load_word(3,16'he308);load_word(4,4);load_word(5,16'hea87);
  host_write(0,1);repeat(10)tick;ck(dut.hps_cpu_halt&&retired==0,"RESET does not release boot hold");
  host_write(0,6);repeat(40)tick;ck(!dut.hps_cpu_halt&&retired>0&&dut.ram_inst.ram[123]===16'd42,"explicit run executes known image");
  @(negedge clk);key[0]=0;repeat(4)tick;@(negedge clk);key[0]=1;repeat(12)tick;ck(dut.hps_cpu_halt&&dut.cpu_pc==0,"board reset re-arms boot hold");
  $display("PASS actual Atlas optional power-up loader hold %0d checks",checks);$finish;
 end
 initial begin #200000;$fatal(1,"timeout");end
endmodule
