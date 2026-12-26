// HPS-loaded real Hack+ ISR program. No physical FPGA or pin claim.
// Timer expiry is real; VBlank event uses a forced representative
// raster boundary while the actual CDC and CPU/controller are exercised.
`timescale 1ns/1ps
module tb_atlas_irq_top #(parameter integer USE_XSD=0);
    reg clk=0;always #10 clk=~clk;
    reg [1:0] key=2'b10;
    reg [3:0] sw=0;
    reg [4:0] ha=0;
    reg [31:0] hd=0;
    reg hw=0;
    wire [31:0] hr;
    wire [12:0] sdram_a; wire [1:0] sdram_ba; tri [15:0] sdram_dq;
    wire sdram_clk,sdram_cs,sdram_ras,sdram_cas,sdram_we;
    atlas16_top #(.USE_XSD_V25(USE_XSD)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(sdram_a),.SDRAM_DQ(sdram_dq),.SDRAM_BA(sdram_ba),.SDRAM_CAS_N(sdram_cas),.SDRAM_RAS_N(sdram_ras),.SDRAM_WE_N(sdram_we),
        .SDRAM_CS_N(sdram_cs),.SDRAM_CKE(),.SDRAM_CLK(sdram_clk),.SDRAM_DQM(),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    generate if(USE_XSD) begin : memory
        wire [15:0] device_data;
        wire device_valid;
        assign #(5.4,5.4,5.4) sdram_dq=device_valid ? device_data : 16'hzzzz;
        xsd_command_model model(.clk(sdram_clk),.rst(dut.ext_rst),.cmd({sdram_ras,sdram_cas,sdram_we}),
            .chip(sdram_cs),.addr(sdram_a),.bank(sdram_ba),.dq_oe(dut.xsd_enabled.phy.oe_q),
            .dq_out(sdram_dq),.dq_sample(device_data),.dq_read_valid(device_valid));
    end endgenerate
    integer checks=0,entries=0,returns=0,i,loop_addr;
    reg [2:0] expected_source=2;
    reg [14:0] resume_pc;
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s PC=%h A=%h D=%h",msg,dut.cpu_pc,dut.cpu_inst.reg_a,dut.cpu_inst.reg_d);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host_write(input[4:0]a,input[31:0]d);
        begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end
    endtask
    task load_word(input[14:0]a,input[15:0]w);
        begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end
    endtask
    task mode_reset(input logic plus);
        begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;
            @(negedge clk);key[0]=1;repeat(8)tick;ck(dut.hack_plus==plus&&!dut.rst,"mode reset");end
    endtask
    always @(posedge clk)if(!dut.rst)begin
        if(!dut.hack_plus)ck(!dut.cpu_irq_accept&&!dut.cpu_irq_return_commit&&!dut.cpu_irq_context_valid,"Classic IRQ isolated");
        if(dut.cpu_irq_accept)begin
            entries=entries+1;
            ck(dut.irq_source==expected_source&&dut.cpu_retire&&!dut.cpu_hold&&!dut.cpu_irq_context_valid,"precise interrupt source and retirement");
            ck(dut.cpu_pc==loop_addr||dut.cpu_pc==loop_addr+1,"only loop retirement interrupted");
            resume_pc=dut.cpu_pc==loop_addr ? 15'(loop_addr+1) : 15'(loop_addr);
            #1;ck(dut.cpu_pc==128&&dut.cpu_inst.reg_a==loop_addr&&dut.cpu_inst.reg_d==16'h1234&&dut.cpu_irq_context_valid,"handler entry with exact postretire state");
        end
        if(dut.cpu_irq_return_commit)begin
            returns=returns+1;
            #1;ck(dut.cpu_pc==resume_pc&&dut.cpu_inst.reg_a==loop_addr&&dut.cpu_inst.reg_d==16'h1234&&!dut.cpu_irq_context_valid,"return resumes exact interrupted loop");
        end
    end
    task install(input [2:0] source);
        begin
            if(source==2) begin
                loop_addr=24;
                load_word(139,16'hefc8);
                load_word(138,16'h6475);
                load_word(137,16'hefc8);
                load_word(136,16'h0020);
                load_word(135,16'he308);
                load_word(134,16'h6473);
                load_word(133,16'hec10);
                load_word(132,16'h0004);
                load_word(131,16'hefc8);
                load_word(130,16'h6423);
                load_word(129,16'hea88);
                load_word(128,16'h6422);
                load_word(25,16'hea87);
                load_word(24,16'h0018);
                load_word(23,16'hec10);
                load_word(22,16'h1234);
                load_word(21,16'he308);
                load_word(20,16'h6470);
                load_word(19,16'hec10);
                load_word(18,16'h0001);
                load_word(17,16'he308);
                load_word(16,16'h6422);
                load_word(15,16'hec10);
                load_word(14,16'h0001);
                load_word(13,16'he308);
                load_word(12,16'h6421);
                load_word(11,16'hec10);
                load_word(10,16'h03e8);
                load_word(9,16'he308);
                load_word(8,16'h6471);
                load_word(7,16'hec10);
                load_word(6,16'h0004);
                load_word(5,16'he308);
                load_word(4,16'h647a);
                load_word(3,16'hec10);
                load_word(2,16'h0080);
                load_word(1,16'hea88);
                load_word(0,16'h0020);
            end
            else if(source==3) begin
                loop_addr=16;
                load_word(135,16'hefc8);
                load_word(134,16'h6475);
                load_word(133,16'hefc8);
                load_word(132,16'h0020);
                load_word(131,16'he308);
                load_word(130,16'h6473);
                load_word(129,16'hec10);
                load_word(128,16'h0008);
                load_word(17,16'hea87);
                load_word(16,16'h0010);
                load_word(15,16'hec10);
                load_word(14,16'h1234);
                load_word(13,16'he308);
                load_word(12,16'h6470);
                load_word(11,16'hec10);
                load_word(10,16'h0001);
                load_word(9,16'he308);
                load_word(8,16'h6471);
                load_word(7,16'hec10);
                load_word(6,16'h0008);
                load_word(5,16'he308);
                load_word(4,16'h647b);
                load_word(3,16'hec10);
                load_word(2,16'h0080);
                load_word(1,16'hea88);
                load_word(0,16'h0020);
            end
            else if(source==4) begin
                loop_addr=34;
                load_word(135,16'hefc8);
                load_word(134,16'h6475);
                load_word(133,16'hefc8);
                load_word(132,16'h0020);
                load_word(131,16'he308);
                load_word(130,16'h6473);
                load_word(129,16'hec10);
                load_word(128,16'h0010);
                load_word(35,16'hea87);
                load_word(34,16'h0022);
                load_word(33,16'hefc8);
                load_word(32,16'h6470);
                load_word(31,16'hec10);
                load_word(30,16'h1234);
                load_word(29,16'he308);
                load_word(28,16'h6209);
                load_word(27,16'hec10);
                load_word(26,16'h0001);
                load_word(25,16'he308);
                load_word(24,16'h6208);
                load_word(23,16'hec10);
                load_word(22,16'h0001);
                load_word(21,16'he308);
                load_word(20,16'h6206);
                load_word(19,16'hec10);
                load_word(18,16'h00a5);
                load_word(17,16'he308);
                load_word(16,16'h6205);
                load_word(15,16'hec10);
                load_word(14,16'h0001);
                load_word(13,16'he308);
                load_word(12,16'h6204);
                load_word(11,16'hec10);
                load_word(10,16'h0002);
                load_word(9,16'he308);
                load_word(8,16'h6471);
                load_word(7,16'hec10);
                load_word(6,16'h0010);
                load_word(5,16'he308);
                load_word(4,16'h647c);
                load_word(3,16'hec10);
                load_word(2,16'h0080);
                load_word(1,16'hea88);
                load_word(0,16'h0020);
            end
            else if(source==5) begin
                loop_addr=34;
                load_word(135,16'hefc8);
                load_word(134,16'h6475);
                load_word(133,16'hefc8);
                load_word(132,16'h0020);
                load_word(131,16'he308);
                load_word(130,16'h6473);
                load_word(129,16'hec10);
                load_word(128,16'h0020);
                load_word(35,16'hea87);
                load_word(34,16'h0022);
                load_word(33,16'hefc8);
                load_word(32,16'h6470);
                load_word(31,16'hec10);
                load_word(30,16'h1234);
                load_word(29,16'he308);
                load_word(28,16'h6209);
                load_word(27,16'hec10);
                load_word(26,16'h0001);
                load_word(25,16'he308);
                load_word(24,16'h6208);
                load_word(23,16'hec10);
                load_word(22,16'h0001);
                load_word(21,16'he308);
                load_word(20,16'h6206);
                load_word(19,16'hec10);
                load_word(18,16'h00a5);
                load_word(17,16'he308);
                load_word(16,16'h6205);
                load_word(15,16'hec10);
                load_word(14,16'h0001);
                load_word(13,16'he308);
                load_word(12,16'h6204);
                load_word(11,16'hec10);
                load_word(10,16'h0002);
                load_word(9,16'he308);
                load_word(8,16'h6471);
                load_word(7,16'hec10);
                load_word(6,16'h0020);
                load_word(5,16'he308);
                load_word(4,16'h647d);
                load_word(3,16'hec10);
                load_word(2,16'h0080);
                load_word(1,16'hea88);
                load_word(0,16'h0020);
            end
            host_write(0,1);
        end
    endtask
    initial begin
        repeat(4)tick;mode_reset(0);install(2);
        repeat(200)tick;ck(entries==0&&returns==0&&dut.ram_inst.ram[32]===0,"Classic ISR program inert");
        mode_reset(1);i=0;
        while(returns<1&&i<80000)begin tick;i=i+1;end
        ck(i<80000&&entries==1&&returns==1&&dut.ram_inst.ram[32]===1,"real timer ISR served once");
        ck(!dut.irq_in_service&&!dut.cpu_irq_context_valid,"context/controller both clear");
        repeat(100)tick;ck(entries==1,"ack/disable no spurious reentry");
        mode_reset(0);expected_source=3;install(3);mode_reset(1);
        // Wait until VBlank handler configured and main loop running.
        i=0;while(dut.cpu_pc!=loop_addr&&i<300)begin tick;i=i+1;end
        ck(i<300,"VBlank setup complete");
        @(negedge dut.clk_25mhz);force dut.vga_inst.h_cnt=10'd0;force dut.vga_inst.v_cnt=10'd480;
        @(posedge dut.clk_25mhz);#1;release dut.vga_inst.h_cnt;release dut.vga_inst.v_cnt;
        i=0;while(returns<2&&i<300)begin tick;i=i+1;end
        ck(entries==2&&returns==2&&dut.ram_inst.ram[32]===1,"actual VBlank CDC to CPU ISR");
        repeat(100)tick;ck(entries==2&&!dut.irq_in_service,"no repeated VBlank event");
        mode_reset(0);expected_source=USE_XSD ? 3'd5 : 3'd4;
        install(expected_source);mode_reset(1);
        i=0;while(returns<3&&i<15000)begin tick;i=i+1;end
        ck(i<15000&&entries==3&&returns==3&&dut.ram_inst.ram[32]===1,"actual blitter completion/error IRQ");
        ck(dut.blit_inst.failed==!USE_XSD&&!dut.blit_inst.busy,"blitter status matches backend");
        repeat(100)tick;ck(entries==3&&!dut.irq_in_service,"no duplicate blitter event");
        host_write(0,1);repeat(5)tick;
        ck(!dut.cpu_irq_context_valid&&!dut.irq_in_service,"CPU reset and controller reset coherent");
        $display("PASS actual Hack+ IRQ top XSD=%0d %0d checks entries=%0d returns=%0d",USE_XSD,checks,entries,returns);$finish;
    end
    initial begin #6000000;$fatal(1,"IRQ top timeout");end
endmodule
