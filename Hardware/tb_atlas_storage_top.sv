// Actual HPS-loaded Hack+ CPU, indexed storage MMIO and independent host service.
`timescale 1ns/1ps
module tb_atlas_storage_top;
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
    integer checks=0,i;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s pc=%h",msg,dut.cpu_pc);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host_write(input[4:0] a,input[31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
    task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;ck(dut.hps_cpu_halt&&dut.cpu_pc==0,"CPU held during every ROM word load");end endtask
    task mode_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;end endtask
    task host_read(input[4:0] a,input[31:0] d);begin
        @(negedge clk);ha=a;#1;ck(hr===d,"host register readback");
    end endtask
    task install;begin
        host_write(0,4);repeat(4)tick;ck(dut.hps_cpu_halt,"loader hold persistent");
        // Program: wait for armed, request LBA 0x1234, wait for done,
        // select first/last read words and save in RAM 32/33.
        load_word(0,16'h6481);load_word(1,16'hfc10); // D=M
        load_word(2,1);load_word(3,16'he010); // D=D&A
        load_word(4,0);load_word(5,16'he302); // D;JEQ
        load_word(6,16'h1234);load_word(7,16'hec10); // D=A
        load_word(8,16'h6482);load_word(9,16'he308); // M=D
        load_word(10,2);load_word(11,16'hec10);
        load_word(12,16'h6480);load_word(13,16'he308);
        load_word(14,16'h6481);load_word(15,16'hfc10);
        load_word(16,4);load_word(17,16'he010);
        load_word(18,14);load_word(19,16'he302);
        load_word(20,16'h6484);load_word(21,16'hea88); // M=0
        load_word(22,16'h6485);load_word(23,16'hfc10);
        load_word(24,32);load_word(25,16'he308);
        load_word(26,255);load_word(27,16'hec10);
        load_word(28,16'h6484);load_word(29,16'he308);
        load_word(30,16'h6485);load_word(31,16'hfc10);
        load_word(32,33);load_word(33,16'he308);
        load_word(34,34);load_word(35,16'hea87); // 0;JMP
        host_write(0,6);repeat(2)tick;ck(!dut.hps_cpu_halt,"RUN after complete image");
    end endtask
    initial begin
        repeat(5)tick;mode_reset(0);install;
        host_write(5,16'h0041);host_read(5,16'h0041); // legacy remains accessible
        host_write(20,32'h12345678);host_write(22,0);host_read(16,0);
        repeat(100)tick;ck(dut.cpu_pc<6,"Classic never sees storage arm");
        mode_reset(1);host_write(20,32'h12345678);host_write(22,0);
        @(negedge clk);ha=16;
        for(i=0;i<200 && !(hr&1);i=i+1)tick;
        ck((hr&7)==5,"real CPU read request queued");
        host_read(17,32'h12345678);host_read(18,1);host_read(19,32'h1234);
        host_write(21,1);host_write(22,1);
        for(i=0;i<256;i=i+1)begin
            host_write(23,i);host_write(24,16'hb500^i);
        end
        host_write(22,2);
        repeat(160)tick;
        ck(dut.ram_inst.ram[32]===16'hb500&&dut.ram_inst.ram[33]===16'hb5ff,
           "actual CPU indexed data readback first and last");
        ck(dut.cpu_pc==34||dut.cpu_pc==35,"CPU completed");
        // CPU reset revokes the host session. Stale action after reset rejected.
        host_write(0,1);repeat(4)tick;host_read(16,0);
        host_write(20,32'h12345678);host_write(21,1);host_write(22,2);
        host_read(16,0);host_read(25,2);
        $display("PASS real HPS storage top %0d checks",checks);$finish;
    end
    initial begin #2000000;$fatal(1,"storage top timeout");end
endmodule
