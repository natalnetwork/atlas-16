// Actual Hack+ top with opt-in XSD PHY and HPS-loaded CPU program.
// Logical/PHY fixture only; no real FPGA pins or timing signoff.
`timescale 1ns/1ps
module tb_atlas_xsd_top;
    reg clk=0; always #10 clk=~clk;
    reg [1:0] key=2'b10;
    reg [3:0] sw=0;
    reg expect_fault=0;
    reg [4:0] ha=0;
    reg [31:0] hd=0;
    reg hw=0;
    wire [31:0] hr;
    wire [12:0] sa;
    tri [15:0] dq;
    wire [1:0] ba,dqm;
    wire cas_n,ras_n,we_n,cs_n,cke,sclk;
    wire [15:0] device_data;
    wire device_valid;
    wire [1:0] legacy_audio;
    atlas16_top #(.USE_XSD_V25(1)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(legacy_audio),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(sa),.SDRAM_DQ(dq),.SDRAM_BA(ba),.SDRAM_CAS_N(cas_n),
        .SDRAM_RAS_N(ras_n),.SDRAM_WE_N(we_n),.SDRAM_CS_N(cs_n),
        .SDRAM_CKE(cke),.SDRAM_CLK(sclk),.SDRAM_DQM(dqm),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    assign #(5.4,5.4,5.4) dq=device_valid ? device_data : 16'hzzzz;
    xsd_command_model model(.clk(sclk),.rst(dut.ext_rst),.cmd({ras_n,cas_n,we_n}),.chip(cs_n),
        .addr(sa),.bank(ba),.dq_oe(dut.xsd_enabled.phy.oe_q),.dq_out(dq),.dq_sample(device_data),.dq_read_valid(device_valid));
    integer checks=0,bank_accepts=0,blit_accepts=0,video_beats=0,i;
    task ck(input logic yes,input string message);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s PC=%h",message,dut.cpu_pc);end
    endtask
    task tick;begin @(posedge clk);#1;end endtask
    task host_write(input [4:0] a,input [31:0] d);
        begin @(negedge clk);ha=a;hd=d;hw=1;tick;@(negedge clk);hw=0;end
    endtask
    task load_word(input [14:0] a,input [15:0] w);
        begin host_write(2,a);host_write(3,w);host_write(0,2);repeat(2)tick;end
    endtask
    task board_reset(input logic plus);
        begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(4)tick;
            @(negedge clk);key[0]=1;repeat(8)tick;ck(dut.hack_plus==plus&&!dut.rst,"mode");end
    endtask
    always @(posedge clk) if(!dut.rst) begin
        ck(legacy_audio==0,"XSD cannot drive legacy GPIO0 audio");
        ck(!dut.memory_protocol_fault,"bus framing");
        if(!dut.hack_plus) ck(!dut.shared_req_valid&&!dut.bank_mem_req_valid&&!dut.video_mem_req_valid,"Classic no SDRAM requests");
        if(dut.bank_mem_req_valid&&dut.bank_mem_req_ready)bank_accepts=bank_accepts+1;
        if(dut.blit_mem_req_valid&&dut.blit_mem_req_ready)blit_accepts=blit_accepts+1;
        if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin
            if(!expect_fault) ck(!dut.video_mem_rsp_error,"real video response");
            else if(dut.video_mem_rsp_error) ck(dut.video_mem_rsp_last&&dut.video_mem_rsp_data==0,"fault terminal response");
            video_beats=video_beats+1;end
    end
    task install;
        begin
            load_word(69,16'hea87);
            load_word(68,16'h0044);
            load_word(67,16'he308);
            load_word(66,16'h0023);
            load_word(65,16'hfc10);
            load_word(64,16'h7100);
            load_word(63,16'he301);
            load_word(62,16'h003c);
            load_word(61,16'hfc10);
            load_word(60,16'h620a);
            load_word(59,16'he308);
            load_word(58,16'h6209);
            load_word(57,16'hec10);
            load_word(56,16'h0001);
            load_word(55,16'he308);
            load_word(54,16'h6208);
            load_word(53,16'hec10);
            load_word(52,16'h0001);
            load_word(51,16'he308);
            load_word(50,16'h6206);
            load_word(49,16'hec10);
            load_word(48,16'h00a5);
            load_word(47,16'he308);
            load_word(46,16'h6205);
            load_word(45,16'hec10);
            load_word(44,16'h0001);
            load_word(43,16'he308);
            load_word(42,16'h6204);
            load_word(41,16'hec10);
            load_word(40,16'h0002);
            load_word(39,16'he308);
            load_word(38,16'h6202);
            load_word(37,16'hec10);
            load_word(36,16'h0100);
            load_word(35,16'he308);
            load_word(34,16'h6430);
            load_word(33,16'hec10);
            load_word(32,16'h0000);
            load_word(31,16'he308);
            load_word(30,16'h0022);
            load_word(29,16'hfc10);
            load_word(28,16'h7000);
            load_word(27,16'he308);
            load_word(26,16'h6430);
            load_word(25,16'hec10);
            load_word(24,16'h2000);
            load_word(23,16'he308);
            load_word(22,16'h0021);
            load_word(21,16'hfc10);
            load_word(20,16'h7000);
            load_word(19,16'he308);
            load_word(18,16'h7000);
            load_word(17,16'hec10);
            load_word(16,16'h5678);
            load_word(15,16'he308);
            load_word(14,16'h6430);
            load_word(13,16'hec10);
            load_word(12,16'h0000);
            load_word(11,16'he308);
            load_word(10,16'h0020);
            load_word(9,16'hfc10);
            load_word(8,16'h7000);
            load_word(7,16'he308);
            load_word(6,16'h7000);
            load_word(5,16'hec10);
            load_word(4,16'h1234);
            load_word(3,16'he308);
            load_word(2,16'h6430);
            load_word(1,16'hec10);
            load_word(0,16'h2000);
            host_write(0,1);
        end
    endtask
    integer before_accepts;
    initial begin
        repeat(4)tick;board_reset(0);install;repeat(40)tick;
        ck(bank_accepts==0&&blit_accepts==0&&video_beats==0,"Classic independent");
        board_reset(1);
        i=0;while(dut.cpu_pc!=68&&i<20000)begin tick;i=i+1;end
        ck(i<20000&&!dut.bank_fault&&dut.xsd_initialized&&!dut.xsd_deadline_fault,"Hack+ CPU reaches loop without SDRAM fault");
        ck(dut.ram_inst.ram[32]===16'h1234&&dut.ram_inst.ram[33]===16'h5678&&dut.ram_inst.ram[34]===16'h1234,"CPU two-chip writes/readback no alias");
        ck(dut.ram_inst.ram[35]===16'ha5a5&&model.word_value(26'h100)===16'ha5a5&&!dut.blit_inst.failed,"real CPU blitter write and readback");
        ck(bank_accepts>=6&&blit_accepts>=1&&video_beats>0,"all three masters served");
        host_write(0,1);repeat(5)tick;
        ck(dut.xsd_initialized&&!dut.xsd_deadline_fault,"CPU-only reset preserves initialized SDRAM");
        before_accepts=bank_accepts;
        board_reset(0);repeat(80)tick;ck(bank_accepts==before_accepts,"Classic reset isolates bank");
        // Fault injection before next board bootstrap: explicit terminal
        // errors, never a wait for init when the backend has failed.
        expect_fault=1; force dut.xsd_deadline_fault=1'b1;
        force dut.shared_rsp_ready=1'b0;
        board_reset(1);
        wait(dut.shared_rsp_valid); #1;
        repeat(12) begin
            tick;ck(dut.shared_rsp_valid&&dut.shared_rsp_error&&dut.shared_rsp_last&&
                dut.shared_rsp_data===16'h0,"fault terminal held stable under backpressure");
        end
        release dut.shared_rsp_ready;
        i=0;while(!dut.bank_fault&&i<1000)begin tick;i=i+1;end
        ck(i<1000&&dut.bank_fault&&!dut.memory_protocol_fault,"backend deadline error completes bank request fail-stop");
        release dut.xsd_deadline_fault;
        board_reset(0);
        $display("PASS actual XSD-enabled Atlas top %0d checks bank=%0d blit=%0d video_beats=%0d",checks,bank_accepts,blit_accepts,video_beats);
        $finish;
    end
    initial begin #1500000;$fatal(1,"top timeout");end
endmodule
