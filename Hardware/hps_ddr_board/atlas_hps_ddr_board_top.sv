// Source-only full Hack+ board wrapper, independent of standalone DDR diagnostic.
// Generated protected HPS system verified separately; actual full-board fit,
// physical DDR reservation, audio/UART pin validation still required.
// No raw HPS DDR Avalon port or external XSD pad is exposed.
module atlas_hps_ddr_board_top #(parameter integer ENABLE_HDMI_AUDIO=0, ENABLE_LEGACY_GPIO_AUDIO=0, WIDE_720=0, NATIVE_720P=0, NATIVE_POINTER=0, NATIVE_CURSOR=0, I2C_HALF=250, I2C_WAIT=4000) (
    input wire CLOCK_50,
    input wire [1:0] KEY,
    input wire [3:0] SW,
    output wire [1:0] GPIO_0_AUDIO,
    output wire GPIO_1_UART_TX,
    input wire GPIO_1_UART_RX,GPIO_1_MIDI_RX,
    output wire [5:0] LED,
    output wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,
    output wire [23:0] HDMI_TX_D,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA,
    output wire HDMI_MCLK,HDMI_SCLK,HDMI_LRCLK,HDMI_I2S0,
    output wire [14:0] HPS_DDR3_ADDR,
    output wire [2:0] HPS_DDR3_BA,
    output wire HPS_DDR3_CAS_N,
    output wire HPS_DDR3_CKE,
    output wire HPS_DDR3_CK_N,
    output wire HPS_DDR3_CK_P,
    output wire HPS_DDR3_CS_N,
    output wire [3:0] HPS_DDR3_DM,
    inout wire [31:0] HPS_DDR3_DQ,
    inout wire [3:0] HPS_DDR3_DQS_N,
    inout wire [3:0] HPS_DDR3_DQS_P,
    output wire HPS_DDR3_ODT,
    output wire HPS_DDR3_RAS_N,
    output wire HPS_DDR3_RESET_N,
    input wire HPS_DDR3_RZQ,
    output wire HPS_DDR3_WE_N,
    output wire HPS_ENET_GTX_CLK,
    inout wire HPS_ENET_INT_N,
    output wire HPS_ENET_MDC,
    inout wire HPS_ENET_MDIO,
    input wire HPS_ENET_RX_CLK,
    input wire [3:0] HPS_ENET_RX_DATA,
    input wire HPS_ENET_RX_DV,
    output wire [3:0] HPS_ENET_TX_DATA,
    output wire HPS_ENET_TX_EN,
    output wire HPS_SD_CLK,
    inout wire HPS_SD_CMD,
    inout wire [3:0] HPS_SD_DATA,
    input wire HPS_USB_CLKOUT,
    inout wire [7:0] HPS_USB_DATA,
    input wire HPS_USB_DIR,
    input wire HPS_USB_NXT,
    output wire HPS_USB_STP,
    output wire HPS_SPIM_CLK,
    input wire HPS_SPIM_MISO,
    output wire HPS_SPIM_MOSI,
    output wire HPS_SPIM_SS,
    input wire HPS_UART_RX,
    output wire HPS_UART_TX,
    inout wire HPS_I2C0_SCLK,
    inout wire HPS_I2C0_SDAT,
    inout wire HPS_I2C1_SCLK,
    inout wire HPS_I2C1_SDAT,
    inout wire HPS_CONV_USB_N,
    inout wire HPS_LTC_GPIO,
    inout wire HPS_LED,
    inout wire HPS_KEY,
    inout wire HPS_GSENSOR_INT
);
    wire [4:0] host_addr;
    wire [31:0] host_wdata,host_rdata;
    wire host_write,host_read,protocol_fault;
    wire hps_ready,cfg_verified,enable_request,quiesce_request;
    wire [26:0] cfg_base_line;
    wire guard_enabled,guard_quiescent,guard_config_rejected,port_reset_active;
    wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready;
    wire [25:0] req_addr;
    wire [15:0] req_wdata,rsp_data;
    wire [5:0] req_len;
    wire client_hold,client_drained,core_write,core_read;
    wire [31:0] core_rdata,host_core_rdata;
    atlas_ddr_full_profile profile(.client_hold(client_hold),.host_addr(host_addr),
        .cfg_base_line(cfg_base_line),.core_rdata(core_rdata),.host_core_rdata(host_core_rdata));
    wire wide_clk,native_clk,pixel_clock_ready,native_lock_raw;
    generate if(NATIVE_720P)begin:native_pixel
        // Vendor IP, same measured standalone candidate output. This is
        // the one fixed 720p pixel clock for Classic, Text and Graphics.
        wire pll_locked;
        atlas_text_pixel_pll pll(.refclk(CLOCK_50),.rst(!KEY[0]||port_reset_active),
            .outclk_0(native_clk),.locked(pll_locked));
        atlas_pixel_pll_guard qualify(.clk(CLOCK_50),.reset(!KEY[0]||port_reset_active),
            .locked(pll_locked),.ready(pixel_clock_ready));
        assign native_lock_raw=pll_locked;
        assign wide_clk=1'b0;
    end else if(WIDE_720)begin:wide_pixel
        assign native_clk=1'b0;
        assign native_lock_raw=1'b1;
        wire pll_locked;
        // Real IP only; generate atlas_pixel_pll in Quartus with 50 MHz refclk,
        // 27 MHz outclk_0, zero phase, 50% duty, rst and locked enabled.
        atlas_pixel_pll pll(.refclk(CLOCK_50),.rst(!KEY[0]||port_reset_active),
            .outclk_0(wide_clk),.locked(pll_locked));
        atlas_pixel_pll_guard qualify(.clk(CLOCK_50),.reset(!KEY[0]||port_reset_active),
            .locked(pll_locked),.ready(pixel_clock_ready));
    end else begin:legacy_pixel
        assign wide_clk=1'b0;
        assign native_clk=1'b0;
        assign native_lock_raw=1'b1;
        assign pixel_clock_ready=1'b1;
    end endgenerate
    atlas_ddr_host_control control(.clk(CLOCK_50),.port_rst(port_reset_active),.clock_ready(pixel_clock_ready),.host_addr(host_addr),.host_wdata(host_wdata),.host_write(host_write),.host_read(host_read),
        .core_rdata(host_core_rdata),.host_rdata(host_rdata),.core_write(core_write),.core_read(core_read),
        .guard_enabled(guard_enabled),.guard_quiescent(guard_quiescent),.guard_config_rejected(guard_config_rejected),.client_drained(client_drained),
        .hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.client_hold(client_hold),.cfg_base_line(cfg_base_line));
    wire scl_low,sda_low,hdmi_ready,hdmi_failed;
    wire core_pixel_clock,core_hs,core_vs,core_de;
    wire [23:0] core_rgb;
    // Preserve client reset/drain boundary. Normal CPU starts held even
    // after DDR capability START; host must load ROM before explicit RUN.
    wire [1:0] core_key={KEY[1],KEY[0]&&!client_hold};
    wire audio_enable,audio_ready,audio_fault_sticky,audio_fault_event;
    wire [15:0] pcm_left,pcm_right;
    // HPS DDR does not require the external XSD header. Never drive
    // GPIO0 by default; an attached expansion might otherwise contend.
    wire [1:0] legacy_audio;
    assign GPIO_0_AUDIO=ENABLE_LEGACY_GPIO_AUDIO?legacy_audio:2'bzz;

    assign LED={audio_ready,client_drained,protocol_fault|guard_config_rejected|audio_fault_sticky|hdmi_failed|!pixel_clock_ready,client_hold,guard_enabled,!port_reset_active};
    atlas_ddr_hps hps_sys(
        .clk_clk(CLOCK_50),.reset_reset_n(KEY[0]),
        .hps_0_f2h_cold_reset_req_reset_n(1'b1),.hps_0_f2h_debug_reset_req_reset_n(1'b1),
        .hps_0_f2h_warm_reset_req_reset_n(1'b1),.hps_0_f2h_stm_hw_events_stm_hwevents(28'b0),
        .button_pio_external_connection_export(2'b11),.dipsw_pio_external_connection_export(4'b0),.led_pio_external_connection_export(),
        .mailbox_ctrl_mailbox_addr(host_addr),.mailbox_ctrl_mailbox_wdata(host_wdata),
        .mailbox_ctrl_mailbox_read(host_read),.mailbox_ctrl_mailbox_write(host_write),.mailbox_ctrl_mailbox_rdata(host_rdata),.mailbox_ctrl_protocol_fault(protocol_fault),
        .ddr_ctrl_hps_ready(hps_ready),.ddr_ctrl_cfg_verified(cfg_verified),.ddr_ctrl_enable_request(enable_request),.ddr_ctrl_quiesce_request(quiesce_request),.ddr_ctrl_cfg_base_line(cfg_base_line),
        .ddr_ctrl_enabled(guard_enabled),.ddr_ctrl_quiescent(guard_quiescent),.ddr_ctrl_config_rejected(guard_config_rejected),.ddr_ctrl_port_reset_active(port_reset_active),
        .ddr_ctrl_req_valid(req_valid),.ddr_ctrl_req_write(req_write),.ddr_ctrl_req_ready(req_ready),.ddr_ctrl_req_addr(req_addr),.ddr_ctrl_req_wdata(req_wdata),.ddr_ctrl_req_len(req_len),
        .ddr_ctrl_rsp_valid(rsp_valid),.ddr_ctrl_rsp_error(rsp_error),.ddr_ctrl_rsp_last(rsp_last),.ddr_ctrl_rsp_data(rsp_data),.ddr_ctrl_rsp_ready(rsp_ready),
        .memory_mem_a(HPS_DDR3_ADDR),
        .memory_mem_ba(HPS_DDR3_BA),
        .memory_mem_ck(HPS_DDR3_CK_P),
        .memory_mem_ck_n(HPS_DDR3_CK_N),
        .memory_mem_cke(HPS_DDR3_CKE),
        .memory_mem_cs_n(HPS_DDR3_CS_N),
        .memory_mem_ras_n(HPS_DDR3_RAS_N),
        .memory_mem_cas_n(HPS_DDR3_CAS_N),
        .memory_mem_we_n(HPS_DDR3_WE_N),
        .memory_mem_reset_n(HPS_DDR3_RESET_N),
        .memory_mem_dq(HPS_DDR3_DQ),
        .memory_mem_dqs(HPS_DDR3_DQS_P),
        .memory_mem_dqs_n(HPS_DDR3_DQS_N),
        .memory_mem_odt(HPS_DDR3_ODT),
        .memory_mem_dm(HPS_DDR3_DM),
        .memory_oct_rzqin(HPS_DDR3_RZQ),
        .hps_0_hps_io_hps_io_emac1_inst_TX_CLK(HPS_ENET_GTX_CLK),
        .hps_0_hps_io_hps_io_emac1_inst_TXD0(HPS_ENET_TX_DATA[0]),
        .hps_0_hps_io_hps_io_emac1_inst_TXD1(HPS_ENET_TX_DATA[1]),
        .hps_0_hps_io_hps_io_emac1_inst_TXD2(HPS_ENET_TX_DATA[2]),
        .hps_0_hps_io_hps_io_emac1_inst_TXD3(HPS_ENET_TX_DATA[3]),
        .hps_0_hps_io_hps_io_emac1_inst_RXD0(HPS_ENET_RX_DATA[0]),
        .hps_0_hps_io_hps_io_emac1_inst_MDIO(HPS_ENET_MDIO),
        .hps_0_hps_io_hps_io_emac1_inst_MDC(HPS_ENET_MDC),
        .hps_0_hps_io_hps_io_emac1_inst_RX_CTL(HPS_ENET_RX_DV),
        .hps_0_hps_io_hps_io_emac1_inst_TX_CTL(HPS_ENET_TX_EN),
        .hps_0_hps_io_hps_io_emac1_inst_RX_CLK(HPS_ENET_RX_CLK),
        .hps_0_hps_io_hps_io_emac1_inst_RXD1(HPS_ENET_RX_DATA[1]),
        .hps_0_hps_io_hps_io_emac1_inst_RXD2(HPS_ENET_RX_DATA[2]),
        .hps_0_hps_io_hps_io_emac1_inst_RXD3(HPS_ENET_RX_DATA[3]),
        .hps_0_hps_io_hps_io_sdio_inst_CMD(HPS_SD_CMD),
        .hps_0_hps_io_hps_io_sdio_inst_D0(HPS_SD_DATA[0]),
        .hps_0_hps_io_hps_io_sdio_inst_D1(HPS_SD_DATA[1]),
        .hps_0_hps_io_hps_io_sdio_inst_CLK(HPS_SD_CLK),
        .hps_0_hps_io_hps_io_sdio_inst_D2(HPS_SD_DATA[2]),
        .hps_0_hps_io_hps_io_sdio_inst_D3(HPS_SD_DATA[3]),
        .hps_0_hps_io_hps_io_usb1_inst_D0(HPS_USB_DATA[0]),
        .hps_0_hps_io_hps_io_usb1_inst_D1(HPS_USB_DATA[1]),
        .hps_0_hps_io_hps_io_usb1_inst_D2(HPS_USB_DATA[2]),
        .hps_0_hps_io_hps_io_usb1_inst_D3(HPS_USB_DATA[3]),
        .hps_0_hps_io_hps_io_usb1_inst_D4(HPS_USB_DATA[4]),
        .hps_0_hps_io_hps_io_usb1_inst_D5(HPS_USB_DATA[5]),
        .hps_0_hps_io_hps_io_usb1_inst_D6(HPS_USB_DATA[6]),
        .hps_0_hps_io_hps_io_usb1_inst_D7(HPS_USB_DATA[7]),
        .hps_0_hps_io_hps_io_usb1_inst_CLK(HPS_USB_CLKOUT),
        .hps_0_hps_io_hps_io_usb1_inst_STP(HPS_USB_STP),
        .hps_0_hps_io_hps_io_usb1_inst_DIR(HPS_USB_DIR),
        .hps_0_hps_io_hps_io_usb1_inst_NXT(HPS_USB_NXT),
        .hps_0_hps_io_hps_io_spim1_inst_CLK(HPS_SPIM_CLK),
        .hps_0_hps_io_hps_io_spim1_inst_MOSI(HPS_SPIM_MOSI),
        .hps_0_hps_io_hps_io_spim1_inst_MISO(HPS_SPIM_MISO),
        .hps_0_hps_io_hps_io_spim1_inst_SS0(HPS_SPIM_SS),
        .hps_0_hps_io_hps_io_uart0_inst_RX(HPS_UART_RX),
        .hps_0_hps_io_hps_io_uart0_inst_TX(HPS_UART_TX),
        .hps_0_hps_io_hps_io_i2c0_inst_SDA(HPS_I2C0_SDAT),
        .hps_0_hps_io_hps_io_i2c0_inst_SCL(HPS_I2C0_SCLK),
        .hps_0_hps_io_hps_io_i2c1_inst_SDA(HPS_I2C1_SDAT),
        .hps_0_hps_io_hps_io_i2c1_inst_SCL(HPS_I2C1_SCLK),
        .hps_0_hps_io_hps_io_gpio_inst_GPIO09(HPS_CONV_USB_N),
        .hps_0_hps_io_hps_io_gpio_inst_GPIO35(HPS_ENET_INT_N),
        .hps_0_hps_io_hps_io_gpio_inst_GPIO40(HPS_LTC_GPIO),
        .hps_0_hps_io_hps_io_gpio_inst_GPIO53(HPS_LED),
        .hps_0_hps_io_hps_io_gpio_inst_GPIO54(HPS_KEY),
        .hps_0_hps_io_hps_io_gpio_inst_GPIO61(HPS_GSENSOR_INT)
    );
    atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.HDMI_AUDIO_IRQ(ENABLE_HDMI_AUDIO),.PIXEL_PHASE_SHIFT(1),.WIDE_720(WIDE_720&&!NATIVE_720P),.NATIVE_720P(NATIVE_720P),.NATIVE_POINTER_MMIO(NATIVE_POINTER&&NATIVE_720P),.NATIVE_CURSOR_MMIO(NATIVE_CURSOR&&NATIVE_POINTER&&NATIVE_720P),.NATIVE_LITERAL_FONT(1)) core(.CLOCK_50(CLOCK_50),.CLOCK_27(wide_clk),.CLOCK_27_LOCKED(pixel_clock_ready),.CLOCK_720P(native_clk),.CLOCK_720P_LOCKED(pixel_clock_ready),.KEY(core_key),.SW(SW),
        .HDMI_TX_CLK(core_pixel_clock),.HDMI_TX_DE(core_de),.HDMI_TX_HS(core_hs),.HDMI_TX_VS(core_vs),.HDMI_TX_D(core_rgb),
        .GPIO_0_AUDIO(legacy_audio),.GPIO_1_UART_TX(GPIO_1_UART_TX),.GPIO_1_UART_RX(GPIO_1_UART_RX),.GPIO_1_MIDI_RX(GPIO_1_MIDI_RX),
        .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
        .HPS_LW_ADDR(host_addr),.HPS_LW_WDATA(host_wdata),.HPS_LW_WRITE(core_write),.HPS_LW_READ(core_read),.HPS_LW_RDATA(core_rdata),
        .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
        .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
        .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
        .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready),
        .AUDIO_PCM_LEFT(pcm_left),.AUDIO_PCM_RIGHT(pcm_right),.AUDIO_PCM_ENABLE(audio_enable),.HDMI_AUDIO_FAULT_EVENT(audio_fault_event));
    generate if(NATIVE_720P)begin:native_output
        atlas_native720_hdmi_out output_bank(.pixel_clk(core_pixel_clock),
            .invalid(!KEY[0]||port_reset_active||!native_lock_raw||!pixel_clock_ready),
            .config_ready(hdmi_ready),.hs(core_hs),.vs(core_vs),.de(core_de),.rgb(core_rgb),
            .tx_clk(HDMI_TX_CLK),.tx_hs(HDMI_TX_HS),.tx_vs(HDMI_TX_VS),.tx_de(HDMI_TX_DE),.tx_rgb(HDMI_TX_D));
    end else begin:legacy_output
        assign HDMI_TX_CLK=~core_pixel_clock;
        assign {HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,HDMI_TX_D}={core_hs,core_vs,core_de,core_rgb};
    end endgenerate
    // One I2C owner in either elaboration profile. AV requires the real
    // generated 12.288 MHz PLL; the source-only wrapper has no physical
    // QSF yet. A host simulation fixture is never an FPGA PLL substitute.
    assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
    generate if(ENABLE_HDMI_AUDIO)begin: av
        wire audio_mclk,pll_locked,clock_ready;
        atlas_audio_pll pll(.refclk(CLOCK_50),.rst(!KEY[0]||port_reset_active),.outclk_0(audio_mclk),.locked(pll_locked));
        atlas_hdmi_av_transport #(.HD_720P(NATIVE_720P),.I2C_HALF(I2C_HALF),.I2C_WAIT(I2C_WAIT)) av_owner(.sys_clk(CLOCK_50),.board_rst(!KEY[0]||port_reset_active),
            .pll_mclk(audio_mclk),.pll_locked(pll_locked),.video_ready(pixel_clock_ready),.audio_enable(audio_enable),.pcm_left(pcm_left),.pcm_right(pcm_right),
            .scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),.scl_low(scl_low),.sda_low(sda_low),
            .hdmi_mclk(HDMI_MCLK),.hdmi_sclk(HDMI_SCLK),.hdmi_lrclk(HDMI_LRCLK),.hdmi_i2s0(HDMI_I2S0),
            .ready(audio_ready),.config_ready(hdmi_ready),.clock_ready(clock_ready),.fault_sticky(audio_fault_sticky),.fault_event(audio_fault_event));
        assign hdmi_failed=audio_fault_sticky;
    end else begin: video_only
        atlas_diag_hdmi_init #(.WIDE_720(WIDE_720),.HD_720P(NATIVE_720P),.HALF_PERIOD(I2C_HALF),.WAIT_TICKS(I2C_WAIT)) hdmi(.clk(CLOCK_50),.rst(~KEY[0]||(NATIVE_720P&&!pixel_clock_ready)),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
            .scl_low(scl_low),.sda_low(sda_low),.ready(hdmi_ready),.failed(hdmi_failed));
        assign audio_ready=1'b0;assign audio_fault_sticky=1'b0;assign audio_fault_event=1'b0;
        assign HDMI_MCLK=1'b0;assign HDMI_SCLK=1'b0;assign HDMI_LRCLK=1'b1;assign HDMI_I2S0=1'b0;
    end endgenerate
endmodule


// Loss of lock (including a pulse between system clocks) withdraws
// qualification. Stretch loss across four system clocks, then pass that
// level through two ordinary system-clock synchronizer stages. Never
// feed an asynchronously clearing flop directly into the HPS request
// admission logic. Requests accepted before revocation remain owned.
// This reset reaches core and client hold, not the HPS transport reset.
// Physical recovery/removal, synchronizer placement and lock behavior
// are still part of the post-fit board acceptance.
module atlas_pixel_pll_guard(input logic clk,reset,locked,output logic ready);
    wire invalid=reset||!locked;
    (* async_reg = "true" *)
    logic [3:0] qualified=4'b0;
    always_ff @(posedge clk or posedge invalid)
        if(invalid)qualified<=4'b0;
        else qualified<={qualified[2:0],1'b1};
    (* async_reg = "true" *)
    logic [1:0] lock_sync=2'b00;
    always_ff @(posedge clk) lock_sync<={lock_sync[0],qualified[3]};
    assign ready=lock_sync[1];
endmodule


// Native external launch bank: one extra pixel cycle for the complete
// parallel bus, retaining the native timing and pixel alignment.
// Pixel-clock release is synchronous; any loss of raw/qualified lock
// asynchronously blanks the pins. No fabric gate or mux on the clock.
module atlas_native720_hdmi_out(
    input logic pixel_clk,invalid,config_ready,hs,vs,de,
    input logic [23:0] rgb,
    output wire tx_clk,
    output logic tx_hs=0,tx_vs=0,tx_de=0,
    output logic [23:0] tx_rgb=0
);
    (* async_reg = "true" *) logic [1:0] pixel_reset_pipe=2'b11;
    (* async_reg = "true" *) logic [1:0] hdmi_ready_sync=0;
    wire pixel_rst=pixel_reset_pipe[1];
    assign tx_clk=~pixel_clk;
    always_ff @(posedge pixel_clk or posedge invalid)
        if(invalid)pixel_reset_pipe<=2'b11;
        else pixel_reset_pipe<={pixel_reset_pipe[0],1'b0};
    always_ff @(posedge pixel_clk or posedge pixel_rst)
        if(pixel_rst)hdmi_ready_sync<=0;
        else hdmi_ready_sync<={hdmi_ready_sync[0],config_ready};
    always_ff @(posedge pixel_clk or posedge pixel_rst)
        if(pixel_rst)begin tx_hs<=0;tx_vs<=0;tx_de<=0;tx_rgb<=0;end
        else begin tx_hs<=hs;tx_vs<=vs;tx_de<=de;tx_rgb<=hdmi_ready_sync[1]?rgb:24'd0;end
endmodule
