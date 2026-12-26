// Exercise the real extended top via its HPS ROM loader; there is deliberately
// no SDRAM backend. Register and WP operations work locally. Every other bank
// access must fail-stop rather than return fabricated data or wait forever.
`timescale 1ns/1ps
module tb_atlas_bank_top;
    reg clk=0; always #10 clk=~clk;
    reg [1:0] key=2'b10;
    reg [3:0] sw=1;
    reg [4:0] ha=0;
    reg [31:0] hd=0;
    reg hw=0;
    wire [31:0] hr;
    wire [12:0] sa;
    wire [15:0] dq;
    wire [1:0] ba,dqm;
    wire cas_n,ras_n,we_n,cs_n,cke,sclk;
    atlas16_top dut(.CLOCK_50(clk),.KEY(key),.SW(sw),
        .HDMI_TX_CLK(),.HDMI_TX_DE(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_D(),
        .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(sa),.SDRAM_DQ(dq),.SDRAM_BA(ba),.SDRAM_CAS_N(cas_n),
        .SDRAM_RAS_N(ras_n),.SDRAM_WE_N(we_n),.SDRAM_CS_N(cs_n),
        .SDRAM_CKE(cke),.SDRAM_CLK(sclk),.SDRAM_DQM(dqm),
        .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),
        .HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr));
    integer checks=0, backend_accepts=0, bank_retires=0, legacy_bank_writes=0, blit_accepts=0;
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1)
            $fatal(1,"%s PC=%h A=%h D=%h",msg,dut.cpu_pc,dut.cpu_inst.reg_a,dut.cpu_inst.reg_d); end
    endtask
    task tick; begin @(posedge clk); #1; end endtask
    task host_write(input [4:0] a,input [31:0] d);
        begin @(negedge clk); ha=a; hd=d; hw=1; tick; @(negedge clk); hw=0; end
    endtask
    task load_word(input [14:0] a,input [15:0] w);
        begin host_write(2,a); host_write(3,w); host_write(0,2); repeat(2) tick; end
    endtask
    task wait_pc(input [14:0] p);
        integer i; begin i=0; while(dut.cpu_pc!==p && i<160) begin tick; i=i+1; end
            ck(dut.cpu_pc===p,"PC timeout"); end
    endtask
    task wait_fault;
        integer i; begin i=0; while(!dut.bank_fault && i<160) begin tick; i=i+1; end
            ck(dut.bank_fault,"unavailable backend must report fault"); end
    endtask
    task board_reset(input logic plus);
        begin @(negedge clk); key[0]=0; sw[0]=plus; repeat(4) tick;
            ck(dut.bank_window.bank_index==0 && !dut.bank_window.write_protect && !dut.bank_fault,"board reset resets bank");
            @(negedge clk); key[0]=1; repeat(8) tick;
            ck(dut.hack_plus==plus && !dut.rst,"selected mode");
        end
    endtask
    // No hardware pin claim: only check unchanged inactive logical placeholders.
    always @(posedge clk) if(!dut.rst) begin
        ck(dq===16'hzzzz,"SDRAM data undriven");
        ck({sa,ba,cas_n,ras_n,we_n,cs_n,cke,sclk,dqm} ===
           {13'h0,2'h0,6'b111100,2'b11},"SDRAM placeholders inactive");
        if(dut.bank_mem_req_valid && dut.bank_mem_req_ready) backend_accepts<=backend_accepts+1;
        if(dut.bank_mem_rsp_valid && dut.bank_mem_rsp_ready) ck(dut.bank_mem_rsp_last, "legacy bank terminal response");
        if(dut.blit_mem_rsp_valid && dut.blit_mem_rsp_ready) ck(dut.blit_mem_rsp_last, "legacy blit terminal response");
        ck(!dut.memory_protocol_fault, "normal unavailable response is not protocol fault");
        if(dut.blit_mem_req_valid && dut.blit_mem_req_ready) blit_accepts<=blit_accepts+1;
        if(dut.bank_owned && dut.cpu_retire) bank_retires<=bank_retires+1;
        if(dut.per_write && (dut.sel_bank || dut.sel_bank_window)) legacy_bank_writes<=legacy_bank_writes+1;
        if(dut.bank_owned) ck(!dut.per_write && !dut.fb_wr_en,"no legacy bank store");
    end
    // Load from end to beginning; while loading, keep PC=0 in a harmless loop.
    // First image after configuration is undefined until loaded.
    task install_program;
        begin
            load_word(14,16'hea87); load_word(13,16'h000d); // stop loop
            load_word(12,16'hefc8); load_word(11,16'h0021); // later RAM store: must not execute on fault
            load_word(10,16'hfc10); load_word(9,16'h7000); // D=M unavailable (WP allows reads)
            load_word(8,16'hefc8); load_word(7,16'h7000); // WP store successful no-op
            load_word(6,16'he308); load_word(5,16'h0020); // save bank readback in RAM
            load_word(4,16'hfc10); load_word(3,16'he308); // D=M; M=D BANK_CTRL
            load_word(2,16'h6430); load_word(1,16'hec10); load_word(0,16'h4123);
            host_write(0,1);
        end
    endtask
    integer b0,r0;
    initial begin
        repeat(4) tick; board_reset(1);
        // Initialize sentinel RAM words through actual CPU prior to first test.
        load_word(5,16'hea87); load_word(4,16'h0004);
        load_word(3,16'hea88); load_word(2,16'h0021); // M=0
        load_word(1,16'hea88); load_word(0,16'h0020);
        host_write(0,1); wait_pc(4);
        // Previous program may run during individual loader writes; counters
        // are checked from a board-reset replay of the complete image.
        install_program; board_reset(1); b0=backend_accepts; r0=bank_retires;
        wait_fault;
        ck(dut.cpu_pc==10 && dut.cpu_inst.reg_d==16'h4123,"read error not retired");
        ck(dut.ram_inst.ram[16'h20]==16'h4123,"bank control CPU readback");
        ck(dut.ram_inst.ram[16'h21]==0,"later RAM write did not execute");
        ck(backend_accepts==b0+1 && bank_retires==r0+3,"only unprotected read reaches missing backend");
        ck(legacy_bank_writes==0,"bank operations never reach legacy peripheral bus");
        repeat(15) tick; ck(dut.bank_fault && dut.cpu_pc==10 && backend_accepts==b0+1,"sticky fail-stop");
        // Loader reset clears the fault but preserves bank register. Replace
        // first word with BANK_CTRL address, then restore D=M in second.
        load_word(0,16'h6430); load_word(1,16'hfc10);
        load_word(2,16'h0002); load_word(3,16'hea87);
        host_write(0,1); wait_pc(2);
        ck(!dut.bank_fault && dut.cpu_inst.reg_d==16'h4123,"loader reset preserves bank and clears fault");
        // Unprotected write to absent memory must fault, not fake success.
        load_word(6,16'hea87); load_word(5,16'h0005);
        load_word(4,16'hefc8); load_word(3,16'h7000);
        load_word(2,16'hea88); load_word(1,16'h6430);
        load_word(0,16'h0000);
        board_reset(1); b0=backend_accepts; wait_fault;
        ck(dut.cpu_pc==4 && backend_accepts==b0+1,"write error fail-stop");
        // Same image classic: no bank requests, no fault and ordinary progress.
        board_reset(0); b0=backend_accepts; wait_pc(6);
        ck(!dut.bank_fault && backend_accepts==b0 && !dut.bank_owned,"classic never enters bank bridge");
        // Install valid one-word FILL through host loader while in classic.
        // Reboot Hack+; missing shared backend must report blitter error, not
        // hang or raise the CPU bank fault. Read status through actual CPU.
        load_word(13,16'hea87); load_word(12,16'h000a);
        load_word(11,16'hfc10); load_word(10,16'h620a);
        load_word(9,16'hefc8); load_word(8,16'h6209);
        load_word(7,16'hefc8); load_word(6,16'h6208);
        load_word(5,16'hefc8); load_word(4,16'h6205);
        load_word(3,16'he308); load_word(2,16'h6204);
        load_word(1,16'hec10); load_word(0,16'h0002);
        b0=blit_accepts; board_reset(1); repeat(100) tick;
        ck(blit_accepts==b0+1 && !dut.blit_inst.busy && dut.blit_inst.failed &&
           dut.cpu_inst.reg_d==2 && !dut.bank_fault,"missing backend aborts blitter with CPU-visible status");
        b0=blit_accepts; board_reset(0); repeat(60) tick;
        ck(blit_accepts==b0 && !dut.blit_inst.busy && !dut.blit_inst.failed &&
           dut.cpu_inst.reg_d==0,"classic blitter remains isolated");
        $display("PASS atlas bank top %0d checks",checks); $finish;
    end
    initial begin #2000000; $fatal(1,"top bank timeout"); end
endmodule
