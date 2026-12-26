// Actual HPS-loaded Hack+/UART IRQ6 with physical RX-pin bit stream.
`timescale 1ns/1ps
module tb_atlas_uart_top;
    reg clk=0;always #10 clk=~clk;
    reg [1:0] key=2'b10;reg [3:0] sw=0;
    reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0,rx=1;
    wire tx;wire [31:0] hr;
    atlas16_top dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(tx),.GPIO_1_UART_RX(rx),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),
        .SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    localparam BIT_NS=434*20;
    integer checks=0,entries=0,returns=0,reads=0,loop_addr=12;
    reg [14:0] resume_pc;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s pc=%h",msg,dut.cpu_pc);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host_write(input[4:0] a,input[31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
    task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end endtask
    task mode_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;end endtask
    task send_byte(input[7:0] value);integer b;begin #7;rx=0;#BIT_NS;for(b=0;b<8;b=b+1)begin rx=value[b];#BIT_NS;end rx=1;#(2*BIT_NS);end endtask
    task install;
        begin
            // vector6=128; mask bit6; global enable; D sentinel; loop
            load_word(0,16'h0080);load_word(1,16'hec10); // @128 D=A
            load_word(2,16'h647e);load_word(3,16'he308); // IRQ_VECTOR6=M
            load_word(4,16'h0040);load_word(5,16'hec10);
            load_word(6,16'h6471);load_word(7,16'he308);
            load_word(8,16'h1234);load_word(9,16'hec10);
            load_word(10,16'h6470);load_word(11,16'hefc8); // M=1
            load_word(12,16'h000c);load_word(13,16'hea87);
            // ISR: retired status then data reads, save to RAM, ACK and return.
            load_word(128,16'h6401);load_word(129,16'hfc10);
            load_word(130,16'h0020);load_word(131,16'he308);
            load_word(132,16'h6400);load_word(133,16'hfc10);
            load_word(134,16'h0021);load_word(135,16'he308);
            load_word(136,16'h0040);load_word(137,16'hec10);
            load_word(138,16'h6473);load_word(139,16'he308);
            load_word(140,16'h6475);load_word(141,16'hefc8);
            host_write(0,1);
        end
    endtask
    always @(posedge clk)if(!dut.rst)begin
        if(!dut.hack_plus)ck(!dut.uart_irq&&tx&&!dut.cpu_irq_accept,"Classic UART and interrupt isolation");
        if(dut.uart_inst.read_data)begin ck(dut.cpu_retire&&dut.cpu_read_intent&&dut.cpu_pc==133&&dut.uart_inst.rx_available,"only retired data access consumes mailbox");reads=reads+1;end
        if(dut.cpu_irq_accept)begin ck(dut.irq_source==6&&dut.cpu_retire,"IRQ6 UART precise acceptance");
            ck(dut.cpu_pc==loop_addr||dut.cpu_pc==loop_addr+1,"accept from loop");resume_pc=dut.cpu_pc==loop_addr?15'(loop_addr+1):15'(loop_addr);entries=entries+1;end
        if(dut.cpu_irq_return_commit)begin returns=returns+1;#1;ck(dut.cpu_pc==resume_pc&&dut.cpu_inst.reg_a==loop_addr&&dut.cpu_inst.reg_d==16'h1234,"precise context return");end
    end
    initial begin
        repeat(5)tick;mode_reset(0);install;repeat(40)tick;send_byte(8'h96);
        ck(entries==0&&reads==0&&dut.irq_ctrl.pending==0&&tx,"Classic RX stream ignored");
        mode_reset(1);repeat(100)tick;ck(dut.irq_ctrl.enable&&dut.irq_ctrl.mask==8'h40,"UART vector/mask configured");
        send_byte(8'ha5);wait(returns==1);repeat(20)tick;
        ck(entries==1&&reads==1&&dut.ram_inst.ram[32]==16'h0003&&dut.ram_inst.ram[33]==16'h00a5,"first real ISR stores status and RX data");
        ck(dut.irq_ctrl.pending==0&&!dut.uart_inst.rx_available,"ISR ACK and read clear");
        send_byte(8'h5c);wait(returns==2);repeat(20)tick;
        ck(entries==2&&reads==2&&dut.ram_inst.ram[33]==16'h005c&&dut.irq_ctrl.pending==0,"second distinct UART ISR");
        $display("PASS actual Hack+ UART top %0d checks ISR entries=%0d returns=%0d reads=%0d",checks,entries,returns,reads);$finish;
    end
    initial begin #2000000;$fatal(1,"UART top timeout");end
endmodule
