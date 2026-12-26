// Actual HPS mailbox datetime and legacy time writes, read by real Hack CPU.
`timescale 1ns/1ps
module tb_atlas_rtc_top;
    reg clk=0;always #10 clk=~clk;
    reg [1:0] key=2'b10;reg [3:0] sw=0;
    reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;
    wire [31:0] hr;
    atlas16_top dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),
        .SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b1),.HPS_LW_RDATA(hr));
    integer checks=0,pulses=0,date_pulses=0,i;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s pc=%h",msg,dut.cpu_pc);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host_write(input[4:0] a,input[31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
    task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end endtask
    task mode_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;end endtask
    always @(posedge clk) if(dut.hps_rtc_update)begin pulses=pulses+1;if(dut.hps_rtc_update_date)date_pulses=date_pulses+1;end
    task install;begin
        // Read all six words and save to RAM in a continuous loop.
        for(i=0;i<6;i=i+1)begin
            load_word(15'(i*4),16'(16'h6410+i));load_word(15'(i*4+1),16'hfc10);
            load_word(15'(i*4+2),16'(32+i));load_word(15'(i*4+3),16'he308);
        end
        load_word(24,0);load_word(25,16'hea87);host_write(0,1);
    end endtask
    task check_regs(input[15:0] s,m,h,d,mo,y);begin repeat(100)tick;
        ck(dut.ram_inst.ram[32]==s&&dut.ram_inst.ram[33]==m&&dut.ram_inst.ram[34]==h&&
            dut.ram_inst.ram[35]==d&&dut.ram_inst.ram[36]==mo&&dut.ram_inst.ram[37]==y,"actual CPU six MMIO reads");end endtask
    initial begin
        repeat(5)tick;mode_reset(0);install;check_regs(0,0,0,0,0,0);
        mode_reset(1);check_regs(0,0,0,1,1,2026);
        host_write(13,{16'd2028,8'd2,8'd29});#1;ck(hr=={16'd2028,8'd2,8'd29},"HPS date staging readback");
        host_write(4,{8'b0,8'd23,8'd42,8'd11});host_write(0,5);
        check_regs(11,42,23,29,2,2028);ck(pulses==1&&date_pulses==1,"one atomic datetime pulse");
        host_write(4,{8'b0,8'd6,8'd8,8'd10});host_write(0,3);
        check_regs(10,8,6,29,2,2028);ck(pulses==2&&date_pulses==1,"legacy time pulse preserves date");
        host_write(13,{16'd1900,8'd2,8'd29});host_write(0,5);
        check_regs(10,8,6,29,2,2028);ck(pulses==3&&date_pulses==2,"invalid date rejected atomically");
        // Continuous Avalon writes: commit old staging, then adjacent
        // write of a different time while hw remains asserted. Exactly
        // one pulse, and the later staging mutation cannot change it.
        host_write(13,{16'd2027,8'd12,8'd31});host_write(4,{8'b0,8'd21,8'd22,8'd23});
        @(negedge clk);ha=0;hd=5;hw=1;tick;
        @(negedge clk);ha=4;hd={8'b0,8'd1,8'd2,8'd3};tick;
        @(negedge clk);hw=0;
        check_regs(23,22,21,31,12,2027);ck(pulses==4&&date_pulses==3,"adjacent staging write cannot repeat or alter commit");
        host_write(0,3);check_regs(3,2,1,31,12,2027);ck(pulses==5&&date_pulses==3,"later explicit time-only commit");
        $display("PASS real HPS RTC top %0d checks %0d update pulses",checks,pulses);$finish;
    end
    initial begin #2000000;$fatal(1,"RTC top timeout");end
endmodule
