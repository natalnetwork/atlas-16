// Actual HPS-loaded PCM playback and IRQ program. The optional XSD
// variant uses the delayed chip-command fixture; default checks
// terminal unavailable-memory audio error. No generated music.
`timescale 1ns/1ps
module tb_atlas_audio_top #(parameter integer USE_XSD=1);
    reg clk=0;always #10 clk=~clk;
    reg[1:0] key=2'b10;reg[3:0] sw=0;
    reg[4:0] ha=0;reg[31:0] hd=0;reg hw=0;
    wire[31:0] hr;
    wire[12:0] sa;tri[15:0] dq;wire[1:0] ba,dqm;
    wire cas_n,ras_n,we_n,cs_n,cke,sclk;
    atlas16_top #(.USE_XSD_V25(USE_XSD)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(sa),.SDRAM_DQ(dq),.SDRAM_BA(ba),.SDRAM_CAS_N(cas_n),.SDRAM_RAS_N(ras_n),.SDRAM_WE_N(we_n),
        .SDRAM_CS_N(cs_n),.SDRAM_CKE(cke),.SDRAM_CLK(sclk),.SDRAM_DQM(dqm),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    generate if(USE_XSD)begin: memory
        wire[15:0] device;wire valid;
        assign #(5.4,5.4,5.4) dq=valid ? device : 16'hzzzz;
        xsd_command_model model(.clk(sclk),.rst(dut.ext_rst),.cmd({ras_n,cas_n,we_n}),.chip(cs_n),.addr(sa),
            .bank(ba),.dq_oe(dut.xsd_enabled.phy.oe_q),.dq_out(dq),.dq_sample(device),.dq_read_valid(valid));
    end endgenerate
    integer checks=0,loop_addr,entries=0,returns=0,samples=0,i,last_tick=0,tick_count=0;
    reg[14:0] resume_pc;
    reg[7:0] expected[0:3];
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s pc=%h",msg,dut.cpu_pc);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host_write(input[4:0] a,input[31:0] d);begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end endtask
    task load_word(input[14:0] a,input[15:0] w);begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end endtask
    task mode_reset(input logic plus);begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;@(negedge clk);key[0]=1;repeat(8)tick;end endtask
    always@(posedge clk)if(!dut.rst)begin
        tick_count=tick_count+1;
        if(!dut.hack_plus)ck(!dut.snd_sdram_req&&!dut.cpu_irq_accept,"Classic sound/IRQ inert");
        if(dut.cpu_irq_accept)begin
            ck(dut.irq_source==(USE_XSD?3'd1:3'd0)&&dut.cpu_retire,"correct audio IRQ source");
            ck(dut.cpu_pc==loop_addr||dut.cpu_pc==loop_addr+1,"precise audio IRQ retirement");
            resume_pc=dut.cpu_pc==loop_addr?15'(loop_addr+1):15'(loop_addr);
            entries=entries+1;
        end
        if(dut.cpu_irq_return_commit)begin
            returns=returns+1;#1;ck(dut.cpu_pc==resume_pc&&dut.cpu_inst.reg_a==loop_addr&&dut.cpu_inst.reg_d==16'h1234,"audio ISR exact context restore");
        end else #1;
        if(dut.snd_inst.voice_strobe[0])begin
            ck(USE_XSD&&samples<4&&dut.snd_inst.voice_sample[0]===expected[samples],"PCM byte from actual CPU-written XSD");
            if(samples>0)ck(tick_count-last_tick==1000,"actual PCM rate");
            ck($signed(dut.snd_mix_left)==(((int'(expected[samples])-128)*255)>>>3),"actual signed PCM mix");
            last_tick=tick_count;samples=samples+1;
        end
    end
    task install;
        begin
            if(!USE_XSD) begin
                loop_addr=40;
                load_word(143,16'hefc8);
                load_word(142,16'h6475);
                load_word(141,16'hefc8);
                load_word(140,16'h0020);
                load_word(139,16'he308);
                load_word(138,16'h6473);
                load_word(137,16'hec10);
                load_word(136,16'h0001);
                load_word(135,16'he308);
                load_word(134,16'h632c);
                load_word(133,16'hec10);
                load_word(132,16'h0001);
                load_word(131,16'he308);
                load_word(130,16'h0021);
                load_word(129,16'hfc10);
                load_word(128,16'h6328);
                load_word(41,16'hea87);
                load_word(40,16'h0028);
                load_word(39,16'hefc8);
                load_word(38,16'h6470);
                load_word(37,16'hec10);
                load_word(36,16'h1234);
                load_word(35,16'he308);
                load_word(34,16'h6315);
                load_word(33,16'hec10);
                load_word(32,16'h0001);
                load_word(31,16'he308);
                load_word(30,16'h6471);
                load_word(29,16'hec10);
                load_word(28,16'h0001);
                load_word(27,16'he308);
                load_word(26,16'h6478);
                load_word(25,16'hec10);
                load_word(24,16'h0080);
                load_word(23,16'he308);
                load_word(22,16'h6314);
                load_word(21,16'hec10);
                load_word(20,16'h00ff);
                load_word(19,16'he308);
                load_word(18,16'h6313);
                load_word(17,16'hec10);
                load_word(16,16'h03e8);
                load_word(15,16'he308);
                load_word(14,16'h6312);
                load_word(13,16'hec10);
                load_word(12,16'h0004);
                load_word(11,16'he308);
                load_word(10,16'h6311);
                load_word(9,16'hec10);
                load_word(8,16'h0000);
                load_word(7,16'he308);
                load_word(6,16'h6310);
                load_word(5,16'hec10);
                load_word(4,16'h0400);
                load_word(3,16'hea88);
                load_word(2,16'h0021);
                load_word(1,16'hea88);
                load_word(0,16'h0020);
            end
            else begin
                loop_addr=52;
                load_word(143,16'hefc8);
                load_word(142,16'h6475);
                load_word(141,16'hefc8);
                load_word(140,16'h0020);
                load_word(139,16'he308);
                load_word(138,16'h6473);
                load_word(137,16'hec10);
                load_word(136,16'h0002);
                load_word(135,16'he308);
                load_word(134,16'h632c);
                load_word(133,16'hec10);
                load_word(132,16'h0001);
                load_word(131,16'he308);
                load_word(130,16'h0021);
                load_word(129,16'hfc10);
                load_word(128,16'h6328);
                load_word(53,16'hea87);
                load_word(52,16'h0034);
                load_word(51,16'hefc8);
                load_word(50,16'h6470);
                load_word(49,16'hec10);
                load_word(48,16'h1234);
                load_word(47,16'he308);
                load_word(46,16'h6315);
                load_word(45,16'hec10);
                load_word(44,16'h0001);
                load_word(43,16'he308);
                load_word(42,16'h6471);
                load_word(41,16'hec10);
                load_word(40,16'h0002);
                load_word(39,16'he308);
                load_word(38,16'h6479);
                load_word(37,16'hec10);
                load_word(36,16'h0080);
                load_word(35,16'he308);
                load_word(34,16'h6314);
                load_word(33,16'hec10);
                load_word(32,16'h00ff);
                load_word(31,16'he308);
                load_word(30,16'h6313);
                load_word(29,16'hec10);
                load_word(28,16'h03e8);
                load_word(27,16'he308);
                load_word(26,16'h6312);
                load_word(25,16'hec10);
                load_word(24,16'h0004);
                load_word(23,16'he308);
                load_word(22,16'h6311);
                load_word(21,16'hec10);
                load_word(20,16'h0000);
                load_word(19,16'he308);
                load_word(18,16'h6310);
                load_word(17,16'hec10);
                load_word(16,16'h0400);
                load_word(15,16'he308);
                load_word(14,16'h7401);
                load_word(13,16'hec10);
                load_word(12,16'h5678);
                load_word(11,16'he308);
                load_word(10,16'h7400);
                load_word(9,16'hec10);
                load_word(8,16'h1234);
                load_word(7,16'he308);
                load_word(6,16'h6430);
                load_word(5,16'hec10);
                load_word(4,16'h0000);
                load_word(3,16'hea88);
                load_word(2,16'h0021);
                load_word(1,16'hea88);
                load_word(0,16'h0020);
            end
            host_write(0,1);
        end
    endtask
    initial begin
        expected[0]=8'h12;expected[1]=8'h34;expected[2]=8'h56;expected[3]=8'h78;
        repeat(4)tick;mode_reset(0);install;repeat(60)tick;ck(entries==0&&returns==0&&samples==0,"Classic no audio events");
        mode_reset(1);i=0;while(returns<1&&i<22000)begin tick;i=i+1;end
        ck(i<22000&&entries==1&&returns==1&&dut.ram_inst.ram[32]===1,"actual audio IRQ served");
        ck(dut.ram_inst.ram[33]==(USE_XSD?4:8)&&samples==(USE_XSD?4:0),"IRQ status logs done versus fault");
        repeat(100)tick;ck(entries==1&&!dut.irq_in_service&&!dut.snd_inst.voice_busy[0],"no duplicate audio event");
        $display("PASS actual audio IRQ top XSD=%0d %0d checks samples=%0d entries=%0d returns=%0d",USE_XSD,checks,samples,entries,returns);$finish;
    end
    initial begin #2000000;$fatal(1,"audio top timeout");end
endmodule
