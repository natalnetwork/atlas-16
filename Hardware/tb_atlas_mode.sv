`timescale 1ns/1ps
module tb_atlas_mode #(parameter PIXEL_PHASE_SHIFT=0, TEXT_PROFILE=0, DISPLAY_PROFILE=0);
    reg clk=0;
    always #10 clk=~clk;
    reg [1:0] key=2'b11;
    reg [3:0] sw=0;
    reg [4:0] hps_addr=0;
    reg [31:0] hps_wdata=0;
    reg hps_write=0;
    wire [31:0] hps_rdata;
    wire [1:0] audio;
    wire tx, hs, vs, de;
    wire [23:0] rgb;
    reg [15:0] addr=0, data=0;
    reg wr=0;
`ifdef OLD_MODE_TOP
    atlas16_top dut(.CLOCK_50(clk), .KEY(key),
`else
    atlas16_top #(.PIXEL_PHASE_SHIFT(PIXEL_PHASE_SHIFT),.TEXT854_MMIO(TEXT_PROFILE),.DISPLAY720_MMIO(DISPLAY_PROFILE)) dut(.CLOCK_50(clk), .KEY(key),
        .TEXT854_MMIO_RDATA(16'ha5c3),.DISPLAY720_MMIO_RDATA(16'h8004),
`endif
`ifndef OLD_MODE_TOP
        .SW(sw),
`endif
        .HDMI_TX_CLK(), .HDMI_TX_DE(de), .HDMI_TX_HS(hs), .HDMI_TX_VS(vs),
        .HDMI_TX_D(rgb), .GPIO_0_AUDIO(audio), .GPIO_1_UART_TX(tx),
        .GPIO_1_UART_RX(1'b1), .GPIO_1_MIDI_RX(1'b1),
        .SDRAM_A(), .SDRAM_DQ(), .SDRAM_BA(), .SDRAM_CAS_N(), .SDRAM_RAS_N(),
        .SDRAM_WE_N(), .SDRAM_CS_N(), .SDRAM_CKE(), .SDRAM_CLK(), .SDRAM_DQM(),
        .HPS_LW_ADDR(hps_addr), .HPS_LW_WDATA(hps_wdata),
        .HPS_LW_WRITE(hps_write), .HPS_LW_READ(1'b0), .HPS_LW_RDATA(hps_rdata));
    integer checks=0, i;
`ifndef OLD_MODE_TOP
    wire [13:0] actual_selects = {dut.sel_storage,dut.sel_irq,dut.sel_vga,dut.sel_sprites,dut.sel_blitter,
        dut.sel_sound,dut.sel_uart,dut.sel_rtc,dut.sel_timer,dut.sel_bank,
        dut.sel_mouse,dut.sel_mailbox,dut.sel_pad,dut.sel_bank_window};
    // Independent fixed M1 apertures plus reserved M2 bank window.
    function automatic [13:0] expected_selects(input [15:0] a);
        begin
            expected_selects=12'b0;
            casez(a)
                default: begin
                    if(a>=16'h6001 && a<=16'h600f) expected_selects=12'h800;
                    else if(a>=16'h6100 && a<=16'h617f) expected_selects=12'h400;
                    else if(a>=16'h6200 && a<=16'h620a) expected_selects=12'h200;
                    else if(a>=16'h6300 && a<=16'h6331) expected_selects=12'h100;
                    else if(a>=16'h6400 && a<=16'h6401) expected_selects=12'h080;
                    else if(a>=16'h6410 && a<=16'h6415) expected_selects=12'h040;
                    else if(a>=16'h6420 && a<=16'h6423) expected_selects=12'h020;
                    else if(a==16'h6430) expected_selects=12'h010;
                    else if(a>=16'h6440 && a<=16'h6442) expected_selects=12'h008;
                    else if(a>=16'h6450 && a<=16'h6457) expected_selects=12'h004;
                    else if(a>=16'h6460 && a<=16'h6463) expected_selects=12'h002;
                    else if(a>=16'h6470 && a<=16'h647f) expected_selects=13'h1000;
                    else if(a>=16'h6480 && a<=16'h6486) expected_selects=14'h2000;
                    else if(a>=16'h7000 && a<=16'h7fff) expected_selects=12'h001;
                end
            endcase
        end
    endfunction
`endif
`ifndef OLD_MODE_TOP
    wire startup_plus, startup_rst;
    atlas_mode startup_fixture(.clk(clk), .board_rst(1'b0), .dip(1'b1),
                               .hack_plus(startup_plus), .system_rst(startup_rst));
`endif
    task ck(input logic yes, input string msg);
        begin
            checks=checks+1;
            if(yes !== 1'b1) $fatal(1,"check %0d: %s (addr=%h)",checks,msg,addr);
        end
    endtask
    task tick;
        begin @(posedge clk); #1; end
    endtask
`ifndef OLD_MODE_TOP
    // Actual pixel edge checks across power-on/board mode transitions.
    // Once video is released the mode must agree, and the inactive
    // raster is held reset. No direct system-mode selection at HDMI.
    always @(posedge dut.clk_25mhz)begin
        #2;
        if(!dut.video_rst)begin
            ck(dut.pixel_hack_plus===dut.hack_plus,"pixel mode settled before video release");
            ck(rgb===(dut.pixel_hack_plus?dut.extended_rgb:dut.classic_rgb),"pixel-local HDMI selection");
        end
    end
`endif
    task board_reset;
        begin
            @(negedge clk); key[0]=0;
            repeat(4) tick;
            @(negedge clk); key[0]=1;
            repeat(8) tick;
        end
    endtask
    task host_write(input [4:0] a, input [31:0] d);
        begin
            @(negedge clk); hps_addr=a; hps_wdata=d; hps_write=1;
            tick; @(negedge clk); hps_write=0;
        end
    endtask
    task bus_write(input [15:0] a, input [15:0] d);
        begin
            @(negedge clk); addr=a; data=d; wr=1;
            tick; @(negedge clk); wr=0;
        end
    endtask
    task load_word(input [14:0] a, input [15:0] word_value);
        begin
            host_write(5'h02,a);
            host_write(5'h03,word_value);
            host_write(5'h00,32'h2);
            repeat(2) tick;
        end
    endtask
    initial begin
        force dut.cpu_mem_addr=addr;
        force dut.cpu_mem_out=data;
        force dut.cpu_mem_write=wr;
`ifndef OLD_MODE_TOP
        #1; ck(dut.rst && startup_rst,"power-on holds reset");
        repeat(2) tick;
        ck(dut.rst && startup_rst,"two sampling edges held in reset");
        tick;
        ck(!dut.rst && !dut.hack_plus && !startup_rst && startup_plus,
           "configuration selects either stable DIP level without key press");
`endif
        board_reset;
        addr=16'h6440; #1;
        ck(dut.cpu_mem_in===0,"classic mouse register isolated");
`ifndef OLD_MODE_TOP
        ck(!dut.hack_plus && !dut.rst,"classic latched");
        host_write(5'h05,32'h41);
        addr=16'h6000; #1; ck(dut.cpu_mem_in===16'h41,"keyboard remains visible");
        bus_write(16'h1234,16'hca5e);
        bus_write(16'h4000,16'h8001);
        addr=16'h1234; tick; ck(dut.cpu_mem_in===16'hca5e,"classic RAM");
        addr=16'h4000; tick; ck(dut.cpu_mem_in===16'h8001,"classic screen CPU readback");
        force dut.classic_vga.h_cnt=10'd64;
        force dut.classic_vga.v_cnt=10'd112;
        repeat(4) tick;
        ck(dut.classic_fb_data===16'h8001 && rgb===24'hffffff,"classic screen to HDMI pixel");
        release dut.classic_vga.h_cnt;
        release dut.classic_vga.v_cnt;
        // Every formerly undefined address must be inert, including bank window.
        @(negedge clk); wr=1; data=16'hffff;
        for(i=16'h6001;i<=16'h7fff;i=i+1) begin
            addr=i; #1;
            ck(dut.cpu_mem_in===0 && dut.per_write===0,"classic reserved R/W isolated");
            ck(actual_selects===0,
                "all extension selects low");
        end
        @(negedge clk); wr=0;
        ck(audio===0 && tx===1 && !dut.vga_word_needed,"classic idle extension outputs");
        bus_write(16'h6001,16'h1);
        ck(dut.vga_mode===0,"classic MMIO write cannot switch graphics");
        sw[0]=1; repeat(8) tick;
        ck(!dut.hack_plus,"live DIP ignored");
        host_write(5'h00,32'h1); repeat(4) tick;
        ck(!dut.hack_plus,"loader CPU reset cannot resample DIP");
        board_reset;
        ck(dut.hack_plus && !dut.rst,"Hack+ selected on board reset");
        host_write(5'h06,32'h123);
        addr=16'h6440; #1; ck(dut.cpu_mem_in===16'h123,"Hack+ mouse enabled");
        bus_write(16'h6001,16'h1); ck(dut.vga_mode===1,"Hack+ graphics write enabled");
        bus_write(16'h6002,16'h1234);
        bus_write(16'h6003,16'h0001);
        bus_write(16'h6004,16'h57);
        bus_write(16'h6005,16'h9a);
        bus_write(16'h6006,16'h2); // Reserved bits do not commit.
        addr=16'h6007; #1; ck(dut.cpu_mem_in===0,"commit bit0 only");
        bus_write(16'h6006,16'h1);
        addr=16'h6007; #1; ck(dut.cpu_mem_in===1,"commit busy");
        bus_write(16'h6002,16'hffff); // next shadow, not pending snapshot
        bus_write(16'h6006,16'h1);
        bus_write(16'h6007,16'hffff); // RO status
        addr=16'h6007; #1; ck(dut.cpu_mem_in===3,"second commit rejected");
        host_write(5'h00,32'h1); // CPU-only reset does not cancel
        repeat(15) tick;
        ck(dut.vga_inst.active_mode===0 && dut.cpu_mem_in===3,"no early apply or CPU-only cancellation");
        // Advance the renderer to a frame boundary for this integration test.
        @(negedge dut.clk_25mhz);
        force dut.vga_inst.h_cnt=10'd0; force dut.vga_inst.v_cnt=10'd0;
        @(posedge dut.clk_25mhz); #1;
        ck(dut.vga_inst.active_mode===1 && dut.vga_inst.active_base===26'h11234 &&
           dut.vga_inst.active_palette_0===8'h57 && dut.vga_inst.active_palette_1===8'h9a,
           "same-edge renderer snapshot");
        release dut.vga_inst.h_cnt; release dut.vga_inst.v_cnt;
        repeat(8) tick;
        ck(dut.cpu_mem_in===2,"ack clears busy only");
        bus_write(16'h6003,16'h0400); // beyond 26-bit address range
        bus_write(16'h6006,16'h1);
        repeat(15) tick;
        @(negedge dut.clk_25mhz);
        force dut.vga_inst.h_cnt=10'd0; force dut.vga_inst.v_cnt=10'd0;
        @(posedge dut.clk_25mhz); #1;
        ck(dut.vga_inst.config_error===1,"renderer rejects invalid base");
        release dut.vga_inst.h_cnt; release dut.vga_inst.v_cnt;
        addr=16'h6007; repeat(8) tick;
        ck(dut.cpu_mem_in===4,"last applied error through MMIO");
        addr=16'h1234; tick; ck(dut.cpu_mem_in===16'hca5e,"shared RAM retained");
        // All physical 16-bit decoder inputs in both modes, including invalid
        // high-bit inputs: no device alias or overlap with the bank window.
        for(i=0;i<65536;i=i+1) begin
            addr=i; #1; ck(actual_selects===expected_selects(addr),"Hack+ aperture map");
            if(TEXT_PROFILE&&i>=16'h6080&&i<=16'h6083)
                ck(dut.TEXT854_MMIO_SELECT&&actual_selects==0&&dut.TEXT854_MMIO_OFFSET==addr[1:0]&&dut.cpu_mem_in===16'ha5c3,"text aperture exact read and no overlap");
            else ck(!dut.TEXT854_MMIO_SELECT&&!dut.TEXT854_MMIO_WRITE&&dut.TEXT854_MMIO_OFFSET==0&&dut.TEXT854_MMIO_WDATA==0,"text aperture unselected");
            if(DISPLAY_PROFILE&&i>=16'h6084&&i<=16'h6085)
                ck(dut.DISPLAY720_MMIO_SELECT&&!dut.TEXT854_MMIO_SELECT&&actual_selects==0&&dut.DISPLAY720_MMIO_OFFSET==addr[0]&&dut.cpu_mem_in===16'h8004,"display aperture exact read and no overlap");
            else ck(!dut.DISPLAY720_MMIO_SELECT&&!dut.DISPLAY720_MMIO_WRITE&&dut.DISPLAY720_MMIO_OFFSET==0&&dut.DISPLAY720_MMIO_WDATA==0,"display aperture unselected");

        end
        @(negedge clk);addr=16'h6082;data=16'hbeef;wr=1;#1;
        ck(dut.TEXT854_MMIO_WRITE==TEXT_PROFILE,"text aperture write gating");
        ck(dut.TEXT854_MMIO_WDATA==(TEXT_PROFILE?16'hbeef:16'h0),"text aperture write data");
        addr=16'h6084;data=16'h1234;#1;
        ck(dut.DISPLAY720_MMIO_WRITE==DISPLAY_PROFILE,"display write gating");
        ck(dut.DISPLAY720_MMIO_WDATA==(DISPLAY_PROFILE?16'h1234:16'h0),"display write data");
        key[0]=0;repeat(4)tick();
        ck(dut.DISPLAY720_MMIO_RST&&!dut.DISPLAY720_MMIO_SELECT&&!dut.DISPLAY720_MMIO_WRITE,"board reset isolates display");
        ck(dut.TEXT854_MMIO_RST&&!dut.TEXT854_MMIO_SELECT&&!dut.TEXT854_MMIO_WRITE,"board reset isolates text");
        @(negedge clk);wr=0;key[0]=1;repeat(8)tick();
        sw[0]=0; repeat(8) tick;
        ck(dut.hack_plus,"live DIP ignored in Hack+");
        board_reset;
        ck(!dut.hack_plus && dut.vga_mode===0 && audio===0 && tx===1,"reset returns to isolated classic");
        addr=16'h4000; tick; ck(dut.cpu_mem_in===16'h8001,"screen survives mode reset");
        for(i=0;i<65536;i=i+1) begin
            addr=i; #1; ck(actual_selects===0&&!dut.TEXT854_MMIO_SELECT&&!dut.TEXT854_MMIO_WRITE&&!dut.DISPLAY720_MMIO_SELECT&&!dut.DISPLAY720_MMIO_WRITE,"classic no extension select");
        end
        // Release the synthetic bus. Actual ROM writes through HPS mailbox,
        // then CPU executes ordinary Hack instructions in selected classic mode.
        release dut.cpu_mem_addr;
        release dut.cpu_mem_out;
        release dut.cpu_mem_write;
        load_word(5,16'hea87);  // 0;JMP
        load_word(4,16'h0004);  // @4
        load_word(3,16'hefc8);  // M=1
        load_word(2,16'h1234);  // @0x1234
        load_word(1,16'hefc8);  // M=1 (attempt extended write)
        load_word(0,16'h6001);  // @0x6001
        host_write(5'h00,32'h1);
        repeat(30) tick;
        ck(dut.ram_inst.ram[16'h1234]===16'h0001,"actual CPU executes classic RAM write");
        ck(dut.vga_mode===0 && !dut.hack_plus,"actual CPU cannot enable extended graphics");
        $display("PASS atlas mode isolation: %0d checks",checks);
`endif
        $finish;
    end
    initial begin #2000000; $fatal(1,"mode test timeout"); end
endmodule
