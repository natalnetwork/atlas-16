// =============================================================================
// atlas16_top.sv — Toplevel des Atlas 16 FPGA-Computers
//
// Verdrahtet alle Komponenten:
//   - Hack+ CPU
//   - Instruction ROM (BRAM)
//   - Data RAM (BRAM)
//   - Peripherie-Decoder (Memory-Mapped IO)
//   - VGA/HDMI-Controller
//   - Sound-Chip
//   - UART
//   - RTC
//   - Timer
//   - HPS-Mailbox
//   - SDRAM-Controller (opt-in XSD v2.5, hardware signoff outstanding)
//
// Pin-Assignments: Terasic DE10-Nano
//   50 MHz Takt:   PIN_V11
//   HDMI:          ADV7513 (I2C-Konfiguration durch Angstrom-OS beim Boot)
//   Audio:         legacy GPIO0 pair ONLY when XSD disabled; XSD uses all GPIO0 signals.
//   UART TX/RX:    GPIO_1[0]/GPIO_1[1]
//   MIDI RX:       GPIO_1[2]
//   SDRAM:         GPIO_0 Header (MiSTer XSD 2.5)
//
// Autor:  Sebastian Schwiebert
// Lizenz: MIT
// HDL:    SystemVerilog IEEE 1800-2005
// =============================================================================
module atlas16_top #(parameter integer USE_XSD_V25=0, USE_HPS_DDR=0, HPS_BOOT_HALT=0, HDMI_AUDIO_IRQ=0, PIXEL_PHASE_SHIFT=0, WIDE_720=0, TEXT854_MMIO=0, DISPLAY720_MMIO=0, NATIVE_720P=0, NATIVE_POINTER_MMIO=0, NATIVE_CURSOR_MMIO=0,
    parameter NATIVE_FONT_FILE="atlas_native12x21.hex",parameter integer NATIVE_LITERAL_FONT=0,
    parameter integer INSTRUCTION_OVERLAY=0, parameter logic [15:0] OVERLAY_SELECTOR_FIXTURE=16'h64a0,
    parameter integer CRC_MMIO_CANDIDATE=0,
    // Preserve the original four-page ABI by default. Eight pages need
    // a 17-bit physical address and a four-bit published-page count.
    parameter integer OVERLAY_MAX_PAGES=4,
    // Source-only DOS2aa candidate. Never enabled by a released board.
    parameter integer FILE_SERVICE_CANDIDATE=0,
    // Source-only mutually exclusive document service; never select
    // this with a legacy ROM/digest. Default R8 hierarchy stays intact.
    parameter integer FILE_DOCUMENT_CANDIDATE=0, FILE_DOCUMENT_READ_PIPELINE=0, FILE_DOCUMENT_SECTOR_STORE=0,
    parameter integer SYSTEM_CLOCK_HZ=50_000_000, TYPED_HID=0,
    // Source-only Classic ATC1 conduit; default fitted profiles unchanged.
    parameter integer CLASSIC_OVERLAY_CANDIDATE=0) (
    // -------------------------------------------------------------------------
    // DE10-Nano Basistakte und Reset
    // -------------------------------------------------------------------------
    // Experimental wide profile: external qualified 27-MHz pixel clock.
    // Legacy physical top leaves these unused at WIDE_720=0.
    input  logic        CLOCK_27,
    input  logic        CLOCK_27_LOCKED,
    // Opt-in fixed native 720p clock. Board wrapper must qualify PLL;
    // no dynamic clock switching or physical pin binding in this module.
    input  logic        CLOCK_720P,
    input  logic        CLOCK_720P_LOCKED,
    input  logic        CLOCK_50,       // 50 MHz Systemtakt
    input  logic  [1:0] KEY,            // KEY[0] = Reset (aktiv-niedrig)
    input  logic  [3:0] SW,             // SW[0]: logical mode, pin constraints pending

    // -------------------------------------------------------------------------
    // HDMI-Ausgabe (an ADV7513)
    // -------------------------------------------------------------------------
    output logic        HDMI_TX_CLK,
    output logic        HDMI_TX_DE,
    output logic        HDMI_TX_HS,
    output logic        HDMI_TX_VS,
    output logic [23:0] HDMI_TX_D,      // RGB 8-8-8

    // -------------------------------------------------------------------------
    // GPIO-Ausgaben
    // -------------------------------------------------------------------------
    output logic  [1:0] GPIO_0_AUDIO,   // disabled with USE_XSD_V25; no XSD pin binding
    output logic        GPIO_1_UART_TX,
    input  logic        GPIO_1_UART_RX,
    input  logic        GPIO_1_MIDI_RX,

    // -------------------------------------------------------------------------
    // SDRAM (MiSTer XSD 2.5, GPIO0 Header)
    // -------------------------------------------------------------------------
    output logic [12:0] SDRAM_A,
    inout  logic [15:0] SDRAM_DQ,
    output logic  [1:0] SDRAM_BA,
    output logic        SDRAM_CAS_N,
    output logic        SDRAM_RAS_N,
    output logic        SDRAM_WE_N,
    output logic        SDRAM_CS_N,
    output logic        SDRAM_CKE,
    output logic        SDRAM_CLK,
    output logic  [1:0] SDRAM_DQM,

    // -------------------------------------------------------------------------
    // HPS-to-FPGA Lightweight Bridge (Avalon-MM Slave)
    // 5-bit Wortadresse = 32 Register × 4 Byte = 128 Byte Adressraum
    // -------------------------------------------------------------------------
    input  logic  [4:0] HPS_LW_ADDR,
    input  logic [31:0] HPS_LW_WDATA,
    input  logic        HPS_LW_WRITE,
    input  logic        HPS_LW_READ,
    output logic [31:0] HPS_LW_RDATA,
    // Optional bounded bus to the generated HPS DDR guard, NOT native Avalon.
    // Peer reset is sourced by the guard; local KEY/mode reset drains old replies.
    input  logic        HPS_DDR_PORT_RST,
    output logic        HPS_DDR_CLIENT_DRAINED,
    output logic        HPS_DDR_REQ_VALID,HPS_DDR_REQ_WRITE,
    input  logic        HPS_DDR_REQ_READY,
    output logic [25:0] HPS_DDR_REQ_ADDR,
    output logic [15:0] HPS_DDR_REQ_WDATA,
    output logic [5:0]  HPS_DDR_REQ_LEN,
    input  logic        HPS_DDR_RSP_VALID,HPS_DDR_RSP_ERROR,HPS_DDR_RSP_LAST,
    input  logic [15:0] HPS_DDR_RSP_DATA,
    output logic        HPS_DDR_RSP_READY,
    // Optional board-level digital audio transport. Fault is a synchronous
    // system-clock event; default legacy profiles never consume the input.
    output logic [15:0] AUDIO_PCM_LEFT,AUDIO_PCM_RIGHT,
    output logic AUDIO_PCM_ENABLE,
    input logic HDMI_AUDIO_FAULT_EVENT,
    // Optional experimental native 854 text aperture, separate clocked
    // renderer. Not connected in released physical profiles.
    output logic TEXT854_MMIO_SELECT,TEXT854_MMIO_WRITE,TEXT854_MMIO_RST,
    output logic [1:0] TEXT854_MMIO_OFFSET,
    output logic [15:0] TEXT854_MMIO_WDATA,
    input logic [15:0] TEXT854_MMIO_RDATA,
    // Optional source-selection aperture, not enabled by legacy profiles.
    output logic DISPLAY720_MMIO_SELECT,DISPLAY720_MMIO_WRITE,DISPLAY720_MMIO_RST,
    output logic DISPLAY720_MMIO_OFFSET,
    output logic [15:0] DISPLAY720_MMIO_WDATA,
    input logic [15:0] DISPLAY720_MMIO_RDATA,
    // Opt-in logical instruction-store loader, SYSTEM CLOCK domain only.
    // These are not physical pins or allocated HPS/Avalon registers.
    // Default build ignores drives and exposes no selector.
    input logic OVERLAY_HOST_HOLD,
    input logic [4:0] OVERLAY_LOAD_CMD,
    input logic [$clog2(OVERLAY_MAX_PAGES+1)-1:0] OVERLAY_LOAD_PAGES,
    input logic [$clog2(24576+8192*OVERLAY_MAX_PAGES+1)-1:0] OVERLAY_LOAD_ADDR,
    input logic [15:0] OVERLAY_LOAD_DATA,
    output logic OVERLAY_IMAGE_READY,OVERLAY_CPU_BLOCKED,OVERLAY_LOAD_ACTIVE,OVERLAY_VERIFY_PENDING,OVERLAY_LOADER_FAULT,
    output logic [$clog2(24576+8192*OVERLAY_MAX_PAGES+1)-1:0] OVERLAY_WRITTEN_WORDS,OVERLAY_VERIFIED_WORDS,
    output logic [15:0] OVERLAY_VERIFIED_DATA,
    output logic [$clog2(OVERLAY_MAX_PAGES+1)-1:0] OVERLAY_PUBLISHED_PAGES,
    output logic [$clog2(OVERLAY_MAX_PAGES)-1:0] OVERLAY_SELECTED_PAGE,
    output logic OVERLAY_SELECTOR_FAULT,OVERLAY_IRQ_FAULT,OVERLAY_TRAP,
    // Separate relative HPS-only windows, not assigned physical addresses.
    // FILE_H_ACCESS belongs to FILE_H_CLK. Owner and ROM qualification
    // are coherent SYSTEM CLOCK inputs from a trusted supervisor/loader,
    // never from guest memory or the legacy HPS mailbox.
    input logic FILE_H_CLK,FILE_H_ACCESS,FILE_ROM_TRUSTED,
    input logic FILE_OWNER_ENABLED,FILE_OWNER_RECOVERED,
    input logic [63:0] FILE_OWNER_BOOT,FILE_OWNER_LEASE,
    input logic [15:0] FILE_OWNER_ID,
    input logic [7:0] FILE_AFSB_ADDR,
    input logic FILE_AFSB_READ,FILE_AFSB_WRITE,
    input logic [3:0] FILE_AFSB_BE,
    input logic [31:0] FILE_AFSB_WDATA,
    output logic [31:0] FILE_AFSB_RDATA,
    output logic FILE_AFSB_WAIT,
    input logic [4:0] FILE_AFGE_ADDR,
    input logic FILE_AFGE_READ,FILE_AFGE_WRITE,
    input logic [3:0] FILE_AFGE_BE,
    input logic [31:0] FILE_AFGE_WDATA,
    output logic [31:0] FILE_AFGE_RDATA,
    output logic FILE_AFGE_WAIT,
    output logic FILE_OWNER_LIVE,FILE_GRANT_ACTIVE,FILE_ARMED,
    output logic FILE_SERVICE_ACTIVE,FILE_ECHO_SCOPE,
    // Host-clock actual STOP/drain witnesses, not inferred from owner flags.
    output logic FILE_AFSB_QUIESCENT,FILE_AFGE_QUIESCENT,FILE_MODE_READY,
    // Only the distinct document profile has this relative ADW1 port.
    // Code protection is a trusted coherent CPU-clock qualifier, not a
    // guest flag or an HPS register. Physical mapping remains separate.
    input logic FILE_DOC_CODE_PROTECTED,FILE_ADW_H_ACCESS,
    input logic [4:0] FILE_ADW_ADDR,
    input logic FILE_ADW_READ,FILE_ADW_WRITE,
    input logic [3:0] FILE_ADW_BE,
    input logic [31:0] FILE_ADW_WDATA,
    output logic [31:0] FILE_ADW_RDATA,
    output logic FILE_ADW_WAIT,
    output logic FILE_ADW_H_QUIESCENT,FILE_ADW_C_QUIESCENT_HOST,FILE_DOCUMENT_QUIESCENT,FILE_DOC_CODE_FAULT,
    output logic FILE_ADW_H_NONCE_FRESH,FILE_ADW_C_NONCE_FRESH_HOST,FILE_DOCUMENT_RESET_FRESH,
    // Read-only actual reset witnesses for the distinct AFSM v4 profile.
    output wire FILE_ACTUAL_SERVICE_RESET,FILE_ACTUAL_CPU_RESET,
    // Typed HPS-only verified HID inputs, not guest or legacy mailbox bits.
    input logic [15:0] HID_KEY,
    input logic [31:0] HID_MOUSE_PACKED,
    input logic [13:0] HID_MOUSE_SEQUENCE,
    input logic HID_MOUSE_VALID,
    // Separate trusted Classic-only conduit, same system clock. No physical
    // address or authority is allocated by this core. Drive loader only
    // from the ATC1 transport; never from the native file service or guest.
    input logic CLASSIC_HOST_HOLD,CLASSIC_ROM_TRUSTED,
    input logic [4:0] CLASSIC_LOAD_CMD,
    input logic [3:0] CLASSIC_LOAD_PAGES,
    input logic [16:0] CLASSIC_LOAD_ADDR,
    input logic [15:0] CLASSIC_LOAD_DATA,CLASSIC_HID_KEY,
    input logic CLASSIC_HID_VALID
);
    // SV2005: localparams in the module body, derived port widths in place.
    localparam integer OVERLAY_AW=$clog2(24576+8192*OVERLAY_MAX_PAGES+1);
    localparam integer OVERLAY_PW=$clog2(OVERLAY_MAX_PAGES+1);
    localparam integer OVERLAY_BW=$clog2(OVERLAY_MAX_PAGES);
    localparam bit CLASSIC_ENABLED=CLASSIC_OVERLAY_CANDIDATE==1&&
        INSTRUCTION_OVERLAY==1&&OVERLAY_MAX_PAGES==8&&TYPED_HID==1;
    // =========================================================================
    // Globale Signale
    // =========================================================================
    logic clk;          // 50 MHz Systemtakt
    logic clk_25mhz;    // 25 MHz für VGA-Pixeltakt
    logic rst;          // synchroner Reset (aktiv-hoch)

    // A real reduced system clock is allowed only with an independent native pixel clock.
    generate if(SYSTEM_CLOCK_HZ!=50_000_000 && (SYSTEM_CLOCK_HZ!=45_000_000 || NATIVE_720P!=1)) begin:unsupported_system_clock
        initial $fatal(1,"Nondefault system clock requires explicit 45 MHz native 720p profile");
    end endgenerate
    generate if(TYPED_HID!=0 && (TYPED_HID!=1 || !NATIVE_720P || !NATIVE_POINTER_MMIO || FILE_DOCUMENT_CANDIDATE!=1)) begin:unsupported_hid
        initial $fatal(1,"Typed HID requires protected document and native pointer profile");
    end endgenerate
    assign clk = CLOCK_50; // historical input name, driven by the qualified profile clock
    logic board_rst, hack_plus, ext_rst;
    assign board_rst = ~KEY[0] | (USE_HPS_DDR && HPS_DDR_PORT_RST) | ((!NATIVE_720P && WIDE_720 && !CLOCK_27_LOCKED) || (NATIVE_720P && !CLOCK_720P_LOCKED));
    atlas_mode mode_select (.clk(clk), .board_rst(board_rst), .dip(SW[0]),
                            .hack_plus(hack_plus), .system_rst(rst));
    assign ext_rst = rst | !hack_plus;
    wire protected_classic_mode=CLASSIC_ENABLED&&!hack_plus;

    // VGA-Pixeltakt: 50 MHz / 2 = 25 MHz (vereinfacht)
    // Für genaues 25,175 MHz: PLL verwenden (in Quartus konfigurieren)
    logic pixel_rst;
    wire legacy_clk,legacy_pixel_rst;
    atlas_video_clock #(.PHASE_SHIFT_10NS(PIXEL_PHASE_SHIFT)) clkgen (.clk_50mhz(clk), .board_rst(rst),
                              .clk_25mhz(legacy_clk), .pixel_rst(legacy_pixel_rst));
    generate if(NATIVE_720P)begin:external_720p
        (* async_reg = "true" *) logic [1:0] reset_pipe=2'b11;
        assign clk_25mhz=CLOCK_720P; // historical name; qualified 74.242 MHz
        always_ff @(posedge CLOCK_720P or posedge rst)
            if(rst)reset_pipe<=2'b11;else reset_pipe<={reset_pipe[0],1'b0};
        assign pixel_rst=reset_pipe[1];
    end else if(WIDE_720)begin:external_27
        (* async_reg = "true" *) logic [1:0] reset_pipe=2'b11;
        assign clk_25mhz=CLOCK_27; // historic internal name; actual 27 MHz
        always_ff @(posedge CLOCK_27 or posedge rst)
            if(rst)reset_pipe<=2'b11;else reset_pipe<={reset_pipe[0],1'b0};
        assign pixel_rst=reset_pipe[1];
    end else begin:legacy_pixel
        assign clk_25mhz=legacy_clk;
        assign pixel_rst=legacy_pixel_rst;
    end endgenerate

    // The DIP-latched system mode changes only during board reset.
    // Synchronize its stable level into the actual pixel domain before
    // distributing it to reset, word-valid, sprite composite and HDMI
    // mux logic. Keep both raster paths reset one extra pixel edge
    // after the existing reset synchronizer releases. This is a real
    // register boundary, not a timing exception or a changed clock.
    (* async_reg = "true" *) logic [1:0] pixel_mode_sync = 2'b00;
    logic pixel_reset_extra = 1'b1;
    always_ff @(posedge clk_25mhz)
        pixel_mode_sync <= {pixel_mode_sync[0],hack_plus};
    always_ff @(posedge clk_25mhz or posedge pixel_rst)
        if(pixel_rst) pixel_reset_extra <= 1'b1;
        else          pixel_reset_extra <= 1'b0;
    wire pixel_hack_plus = pixel_mode_sync[1];
    wire video_rst = pixel_rst | pixel_reset_extra;

    // =========================================================================
    // CPU ↔ Memory Interface
    // =========================================================================
    logic [14:0] cpu_pc;
    logic [15:0] cpu_instruction;
    logic [15:0] cpu_mem_addr;
    logic [15:0] cpu_mem_out;
    wire [15:0] cpu_file_store_data,cpu_sector_store_data;
    logic [15:0] storage_rd;
    logic        cpu_mem_write;
    logic [15:0] cpu_mem_in;
    logic        cpu_rst_combined;
    logic        cpu_hold, cpu_bank_hold, file_read_hold, cpu_instruction_valid, cpu_read_intent, cpu_write_intent, cpu_retire;
    assign cpu_hold = cpu_bank_hold || file_read_hold;
    logic        bank_owned, bank_fault;
    logic [15:0] bank_read_data, local_read_data;
    logic overlay_selector_access;
    logic [15:0] overlay_selector_rdata;
    assign cpu_mem_in = bank_owned ? bank_read_data :
                        overlay_selector_access ? overlay_selector_rdata : local_read_data;

    // =========================================================================
    // HPS Mailbox → CPU Reset/Halt + Eingabegeräte
    // =========================================================================
    logic hps_cpu_rst, hps_cpu_halt;
    logic [14:0] hps_rom_addr;
    logic [15:0] hps_rom_data;
    logic        hps_rom_wr_en;
    logic  [7:0] hps_rtc_sec, hps_rtc_min, hps_rtc_hour;
    logic        hps_rtc_update,hps_rtc_update_date;
    logic [7:0] hps_rtc_day,hps_rtc_mon;
    logic [15:0] hps_rtc_year;
    // Eingabegeräte (aus Mailbox → CPU-MMIO)
    logic [15:0] hps_kbd_key;
    logic [15:0] hps_mouse_x, hps_mouse_y, hps_mouse_btn,hps_mouse_meta;
    logic [15:0] hps_pad_btn, hps_pad_left, hps_pad_right, hps_pad_trg;

    // This native scope is pinned to the exact DOS2aa image and linker
    // selector. Incompatible opt-in cannot expose interfaces or run.
    localparam bit FILE_CONFIG_VALID=INSTRUCTION_OVERLAY==1 &&
        OVERLAY_MAX_PAGES==8 && OVERLAY_SELECTOR_FIXTURE==16'h64a0 &&
        (FILE_DOCUMENT_CANDIDATE==0 || (FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0)) &&
        (FILE_DOCUMENT_READ_PIPELINE==0 || (FILE_DOCUMENT_READ_PIPELINE==1 && FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0)) &&
        (FILE_DOCUMENT_SECTOR_STORE==0 || (FILE_DOCUMENT_SECTOR_STORE==1 && FILE_DOCUMENT_CANDIDATE==1 && FILE_SERVICE_CANDIDATE!=0 && FILE_DOCUMENT_READ_PIPELINE==0));
    assign FILE_MODE_READY=(FILE_SERVICE_CANDIDATE!=0)&&FILE_CONFIG_VALID&&hack_plus&&!rst;
    assign FILE_ACTUAL_SERVICE_RESET=rst;
    assign FILE_ACTUAL_CPU_RESET=cpu_rst_combined;
    // Classic ATC1 owns CPU hold; legacy mailbox reset/HALT does not.
    wire legacy_cpu_stop=!protected_classic_mode&&(hps_cpu_rst||hps_cpu_halt);
    assign cpu_rst_combined = rst | legacy_cpu_stop |
        ((FILE_SERVICE_CANDIDATE!=0 || FILE_DOCUMENT_CANDIDATE!=0 || FILE_DOCUMENT_READ_PIPELINE!=0 || FILE_DOCUMENT_SECTOR_STORE!=0) && !FILE_CONFIG_VALID) |
        (INSTRUCTION_OVERLAY ? OVERLAY_CPU_BLOCKED : hps_rom_wr_en);

    // =========================================================================
    // Hack-CPU instanziieren
    // =========================================================================
    logic irq_valid,irq_raw_valid,cpu_irq_accept,cpu_irq_return_request,cpu_irq_return_commit,cpu_irq_context_valid,irq_in_service;
    logic [2:0] irq_source,irq_active_source;
    logic [14:0] irq_vector;
    logic [15:0] irq_rd;
    logic timer_irq,blit_done_irq,blit_error_irq,vblank_irq;
    logic snd_refill_irq,snd_fault_irq,snd_midi_irq;
    hack_cpu #(.SYNC_ROM(1), .STALLABLE(1), .IRQ_EXT(1),
               .PURE_STORE(FILE_SERVICE_CANDIDATE!=0 && FILE_CONFIG_VALID),
               .SECTOR_STORE(FILE_DOCUMENT_SECTOR_STORE!=0 && FILE_CONFIG_VALID)) cpu_inst (
        .clk         (clk),
        .rst         (cpu_rst_combined),
        .hold        (cpu_hold),
        .instruction (cpu_instruction),
        .mem_in      (cpu_mem_in),
        .mem_out     (cpu_mem_out),
        .pure_store_data(cpu_file_store_data),
        .sector_mem_in(storage_rd),.sector_store_data(cpu_sector_store_data),
        .mem_addr    (cpu_mem_addr),
        .mem_write   (cpu_mem_write),
        .instruction_valid(cpu_instruction_valid),
        .mem_read_intent(cpu_read_intent),
        .mem_write_intent(cpu_write_intent),
        .retire(cpu_retire),
        .irq_mode(hack_plus),.irq_valid(irq_valid),.irq_vector(irq_vector),
        .irq_accept(cpu_irq_accept),.irq_return_request(cpu_irq_return_request),
        .irq_return_commit(cpu_irq_return_commit),.irq_context_valid(cpu_irq_context_valid),
        .pc          (cpu_pc)
    );

    // Logical bank transport. CPU-only loader reset drains queued requests;
    // board reset resets all three endpoints. No physical SDRAM is connected.
    logic bank_req_valid, bank_req_ready, bank_req_write;
    logic [15:0] bank_req_addr, bank_req_wdata;
    logic bank_rsp_valid, bank_rsp_ready, bank_rsp_error;
    logic [15:0] bank_rsp_rdata;
    logic bank_mem_req_valid, bank_mem_req_ready, bank_mem_req_write;
    logic [25:0] bank_mem_req_addr;
    logic [15:0] bank_mem_req_wdata;
    logic bank_mem_rsp_valid, bank_mem_rsp_ready, bank_mem_rsp_error;
    logic [15:0] bank_mem_rsp_data;
    logic blit_mem_req_valid, blit_mem_req_ready, blit_mem_req_write;
    logic [25:0] blit_mem_req_addr;
    logic [15:0] blit_mem_req_wdata, blit_mem_rsp_data;
    logic blit_mem_rsp_valid, blit_mem_rsp_ready, blit_mem_rsp_error;
    logic video_mem_req_valid, video_mem_req_ready;
    logic [25:0] video_mem_req_addr;
    logic [5:0] video_mem_req_len;
    logic video_mem_rsp_valid, video_mem_rsp_ready, video_mem_rsp_error, video_mem_rsp_last;
    logic sprite_mem_req_valid,sprite_mem_req_ready;
    logic [25:0] sprite_mem_req_addr;
    logic [5:0] sprite_mem_req_len;
    logic sprite_mem_rsp_valid,sprite_mem_rsp_ready,sprite_mem_rsp_error,sprite_mem_rsp_last;
    logic [15:0] sprite_mem_rsp_data;
    logic memory_protocol_fault;
    logic [15:0] video_mem_rsp_data;

    atlas_cpu_bank cpu_bank (
        .clk(clk), .rst(rst), .cpu_rst(cpu_rst_combined), .hack_plus(hack_plus),
        .instruction_valid(cpu_instruction_valid),
        .mem_read_intent(cpu_read_intent), .mem_write_intent(cpu_write_intent),
        .mem_addr(cpu_mem_addr), .mem_out(cpu_mem_out), .hold(cpu_bank_hold),
        .bank_owned(bank_owned), .bank_mem_in(bank_read_data), .fault(bank_fault),
        .req_valid(bank_req_valid), .req_ready(bank_req_ready), .req_addr(bank_req_addr),
        .req_write(bank_req_write), .req_wdata(bank_req_wdata),
        .rsp_valid(bank_rsp_valid), .rsp_ready(bank_rsp_ready),
        .rsp_rdata(bank_rsp_rdata), .rsp_error(bank_rsp_error)
    );
    atlas_bank_window bank_window (
        .clk(clk), .rst(rst), .hack_plus(hack_plus),
        .cpu_req_valid(bank_req_valid), .cpu_req_ready(bank_req_ready),
        .cpu_req_addr(bank_req_addr), .cpu_req_write(bank_req_write), .cpu_req_wdata(bank_req_wdata),
        .cpu_rsp_valid(bank_rsp_valid), .cpu_rsp_ready(bank_rsp_ready),
        .cpu_rsp_rdata(bank_rsp_rdata), .cpu_rsp_error(bank_rsp_error),
        .mem_req_valid(bank_mem_req_valid), .mem_req_ready(bank_mem_req_ready),
        .mem_req_addr(bank_mem_req_addr), .mem_req_write(bank_mem_req_write),
        .mem_req_wdata(bank_mem_req_wdata), .mem_rsp_valid(bank_mem_rsp_valid),
        .mem_rsp_ready(bank_mem_rsp_ready), .mem_rsp_rdata(bank_mem_rsp_data), .mem_rsp_error(bank_mem_rsp_error)
    );
    // CPU bank (0), blitter (1), video prefetch (2), audio PCM (3) and
    // read-only sprite tile DMA (4) share the logical bus. Physical memory
    // default unavailable backend remains fail-closed; actual logical XSD
    // backend is explicitly opt-in pending physical pin/timing approval.
    logic shared_req_valid, shared_req_ready, shared_req_write;
    logic [25:0] shared_req_addr;
    logic [15:0] shared_req_wdata;
    logic shared_rsp_valid, shared_rsp_ready, shared_rsp_error, shared_rsp_last;
    logic [15:0] shared_rsp_data;
    logic xsd_initialized,xsd_deadline_fault;
    logic [5:0] shared_req_len;
    logic bank_mem_rsp_last, blit_mem_rsp_last,snd_mem_rsp_last;
    logic snd_mem_req_ready,snd_mem_rsp_valid,snd_mem_rsp_ready,snd_mem_rsp_error;
    logic [15:0] snd_mem_rsp_data;
    logic [26:0] snd_sdram_addr;
    logic snd_sdram_req;
    atlas_mem_burst_arbiter #(.MASTERS(5), .MAX_BURST(32)) memory_bus (
        .clk(clk), .rst(rst),
        .req_valid({sprite_mem_req_valid,snd_sdram_req,video_mem_req_valid,blit_mem_req_valid,bank_mem_req_valid}),
        .req_ready({sprite_mem_req_ready,snd_mem_req_ready,video_mem_req_ready,blit_mem_req_ready,bank_mem_req_ready}),
        .req_addr({sprite_mem_req_addr,snd_sdram_addr[25:0],video_mem_req_addr,blit_mem_req_addr,bank_mem_req_addr}),
        .req_write({3'b000,blit_mem_req_write,bank_mem_req_write}),
        .req_wdata({48'b0,blit_mem_req_wdata,bank_mem_req_wdata}),
        .req_len({sprite_mem_req_len,6'd1,video_mem_req_len,6'd1,6'd1}),
        .rsp_valid({sprite_mem_rsp_valid,snd_mem_rsp_valid,video_mem_rsp_valid,blit_mem_rsp_valid,bank_mem_rsp_valid}),
        .rsp_ready({sprite_mem_rsp_ready,snd_mem_rsp_ready,video_mem_rsp_ready,blit_mem_rsp_ready,bank_mem_rsp_ready}),
        .rsp_rdata({sprite_mem_rsp_data,snd_mem_rsp_data,video_mem_rsp_data,blit_mem_rsp_data,bank_mem_rsp_data}),
        .rsp_error({sprite_mem_rsp_error,snd_mem_rsp_error,video_mem_rsp_error,blit_mem_rsp_error,bank_mem_rsp_error}),
        .rsp_last({sprite_mem_rsp_last,snd_mem_rsp_last,video_mem_rsp_last,blit_mem_rsp_last,bank_mem_rsp_last}),
        .mem_req_valid(shared_req_valid), .mem_req_ready(shared_req_ready),
        .mem_req_addr(shared_req_addr), .mem_req_write(shared_req_write),
        .mem_req_wdata(shared_req_wdata), .mem_req_len(shared_req_len), .mem_rsp_valid(shared_rsp_valid),
        .mem_rsp_ready(shared_rsp_ready), .mem_rsp_rdata(shared_rsp_data),
        .mem_rsp_error(shared_rsp_error), .mem_rsp_last(shared_rsp_last), .protocol_fault(memory_protocol_fault)
    );
    generate if(!USE_HPS_DDR) begin : ddr_unused
        assign HPS_DDR_CLIENT_DRAINED=1'b1;
        assign HPS_DDR_REQ_VALID=1'b0;assign HPS_DDR_REQ_WRITE=1'b0;
        assign HPS_DDR_REQ_ADDR=0;assign HPS_DDR_REQ_WDATA=0;assign HPS_DDR_REQ_LEN=0;
        assign HPS_DDR_RSP_READY=1'b0;
    end endgenerate
    generate if(USE_HPS_DDR) begin : ddr_enabled
        // The DDR guard retains ownership of accepted native operations.
        // A KEY/mode reset only resets the Atlas side, NEVER its HPS peer.
        if(USE_XSD_V25) begin : mutually_exclusive
            initial $fatal(1,"Select only one Atlas external-memory backend");
        end
        atlas_ddr_client_bridge bridge(.clk(clk),.port_rst(HPS_DDR_PORT_RST),.client_rst(ext_rst),
            .c_req_valid(shared_req_valid),.c_req_write(shared_req_write),.c_req_addr(shared_req_addr),
            .c_req_wdata(shared_req_wdata),.c_req_len(shared_req_len),.c_req_ready(shared_req_ready),
            .c_rsp_valid(shared_rsp_valid),.c_rsp_error(shared_rsp_error),.c_rsp_last(shared_rsp_last),
            .c_rsp_data(shared_rsp_data),.c_rsp_ready(shared_rsp_ready),.drained(HPS_DDR_CLIENT_DRAINED),
            .m_req_valid(HPS_DDR_REQ_VALID),.m_req_write(HPS_DDR_REQ_WRITE),.m_req_ready(HPS_DDR_REQ_READY),
            .m_req_addr(HPS_DDR_REQ_ADDR),.m_req_wdata(HPS_DDR_REQ_WDATA),.m_req_len(HPS_DDR_REQ_LEN),
            .m_rsp_valid(HPS_DDR_RSP_VALID),.m_rsp_error(HPS_DDR_RSP_ERROR),.m_rsp_last(HPS_DDR_RSP_LAST),
            .m_rsp_data(HPS_DDR_RSP_DATA),.m_rsp_ready(HPS_DDR_RSP_READY));
        assign xsd_initialized=1'b0;assign xsd_deadline_fault=1'b0;
        assign SDRAM_A='0;assign SDRAM_BA='0;assign SDRAM_CAS_N=1'b1;assign SDRAM_RAS_N=1'b1;
        assign SDRAM_WE_N=1'b1;assign SDRAM_CS_N=1'b1;assign SDRAM_CKE=1'b0;assign SDRAM_CLK=1'b0;
        assign SDRAM_DQM=2'b11;
    end else if(USE_XSD_V25) begin : xsd_enabled
        // No separate CKE/DQM on XSD v2.5: SDRAM_A[11:12] serve DQM,
        // CS_N pin is a chip index (direct U1, inverted U2). The legacy
        // CKE/DQM ports MUST NOT be physically bound in this configuration.
        wire b_req_ready,b_rsp_valid,b_rsp_error,b_rsp_last,b_rsp_ready;
        wire [15:0] b_rsp_data,dq_out,dq_sample;
        wire [2:0] cmd;
        wire [12:0] xaddr;
        wire [1:0] xbank;
        wire chip,dq_oe,xbusy;
        logic pending,buf_valid,buf_error,buf_last;
        logic [15:0] buf_data;
        // Stable one-beat error adapter: a backend deadline failure
        // drains already-issued physical work and terminates bus requests.
        // Never retract a beat already presented to a stalled master.
        wire consume=shared_rsp_valid&&shared_rsp_ready;
        wire terminal=consume&&buf_last;
        wire room=!buf_valid||(consume&&!buf_last);
        assign shared_req_ready=!ext_rst&&!pending&&(xsd_deadline_fault||b_req_ready);
        assign shared_rsp_valid=!ext_rst&&pending&&buf_valid;
        assign shared_rsp_data=buf_data;
        assign shared_rsp_error=buf_error;
        assign shared_rsp_last=buf_last;
        assign b_rsp_ready=xsd_deadline_fault||(pending&&room);
        atlas_xsd_backend backend(.clk(clk),.rst(ext_rst),
            .req_valid(shared_req_valid&&!pending&&!xsd_deadline_fault),.req_ready(b_req_ready),
            .req_addr(shared_req_addr),.req_write(shared_req_write),.req_wdata(shared_req_wdata),.req_len(shared_req_len),
            .rsp_valid(b_rsp_valid),.rsp_ready(b_rsp_ready),.rsp_data(b_rsp_data),
            .rsp_error(b_rsp_error),.rsp_last(b_rsp_last),.initialized(xsd_initialized),
            .deadline_fault(xsd_deadline_fault),.traffic_busy(xbusy),
            .cmd(cmd),.chip(chip),.addr(xaddr),.bank(xbank),.dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample));
        atlas_xsd_phy phy(.clk(clk),.rst(ext_rst),.cmd(cmd),.chip(chip),.addr(xaddr),.bank(xbank),
            .dq_oe(dq_oe),.dq_out(dq_out),.dq_sample(dq_sample),.sdram_clk(SDRAM_CLK),
            .sdram_cmd({SDRAM_RAS_N,SDRAM_CAS_N,SDRAM_WE_N}),.sdram_cs(SDRAM_CS_N),
            .sdram_addr(SDRAM_A),.sdram_bank(SDRAM_BA),.sdram_dq(SDRAM_DQ));
        assign SDRAM_CKE=1'b0; // intentionally unbound legacy ports
        assign SDRAM_DQM=2'b11;
        always_ff @(posedge clk) begin
            if(ext_rst) begin pending<=0;buf_valid<=0;buf_data<=0;buf_error<=0;buf_last<=0;end
            else begin
                if(shared_req_valid&&shared_req_ready) pending<=1;
                if(terminal) begin pending<=0;buf_valid<=0;end
                else if(pending&&room) begin
                    if(xsd_deadline_fault) begin
                        buf_valid<=1;buf_error<=1;buf_last<=1;buf_data<=0;
                    end else if(b_rsp_valid) begin
                        buf_valid<=1;buf_error<=b_rsp_error;buf_last<=b_rsp_last;buf_data<=b_rsp_data;
                    end else if(consume) buf_valid<=0;
                end
            end
        end
    end else begin : xsd_disabled
        // Preserve original explicitly unavailable backend behavior.
        logic bank_unavailable_pending;
        assign shared_req_ready=!rst&&!bank_unavailable_pending;
        assign shared_rsp_valid=!rst&&bank_unavailable_pending;
        assign shared_rsp_data=16'h0;
        assign shared_rsp_error=1'b1;
        assign shared_rsp_last=1'b1;
        assign xsd_initialized=0;
        assign xsd_deadline_fault=0;
        always_ff @(posedge clk) begin
            if(rst) bank_unavailable_pending<=0;
            else if(shared_req_valid&&shared_req_ready) bank_unavailable_pending<=1;
            else if(shared_rsp_valid&&shared_rsp_ready) bank_unavailable_pending<=0;
        end
        assign SDRAM_A='0;
        assign SDRAM_BA='0;
        assign SDRAM_CAS_N=1'b1;
        assign SDRAM_RAS_N=1'b1;
        assign SDRAM_WE_N=1'b1;
        assign SDRAM_CS_N=1'b1;
        assign SDRAM_CKE=1'b0;
        assign SDRAM_CLK=1'b0;
        assign SDRAM_DQM=2'b11;
    end endgenerate

    // =========================================================================
    // Instruction ROM instanziieren
    // =========================================================================
    logic [15:0] legacy_instruction;
    // Keep the existing instance and default hierarchy unchanged. In the
    // opt-in profile its output and write enable are disconnected.
    hack_rom rom_inst (
        .clk         (clk),
        .pc          (cpu_pc),
        .instruction (legacy_instruction),
        .wr_addr     (hps_rom_addr),
        .wr_data     (hps_rom_data),
        .wr_en       (hps_rom_wr_en && !INSTRUCTION_OVERLAY)
    );
    generate if(INSTRUCTION_OVERLAY)begin:instruction_overlay_candidate
        // This address remains a linker fixture; never bind it to a new
        // physical MMIO aperture without separate review. An invalid
        // parameter or Classic selection without its separate candidate
        // conduit holds the CPU fail-closed.
        localparam bit FIXTURE_VALID=(OVERLAY_MAX_PAGES==4 || OVERLAY_MAX_PAGES==8) &&
                                    (FILE_SERVICE_CANDIDATE==0 || FILE_CONFIG_VALID) &&
                                    OVERLAY_SELECTOR_FIXTURE>=16'h6487 &&
                                    OVERLAY_SELECTOR_FIXTURE<16'h7000 &&
                                    !(CRC_MMIO_CANDIDATE!=0 &&
                                      OVERLAY_SELECTOR_FIXTURE>=16'h6600 &&
                                      OVERLAY_SELECTOR_FIXTURE<=16'h6607);
        wire store_blocked,irq_forward;
        wire external_cpu_reset=rst||legacy_cpu_stop;
        wire classic_selected=protected_classic_mode;
        wire selected_hold=classic_selected?CLASSIC_HOST_HOLD:OVERLAY_HOST_HOLD;
        wire classic_proof=classic_selected&&CLASSIC_ROM_TRUSTED;
        wire store_hold=FIXTURE_VALID&&(classic_selected?
            (selected_hold||!classic_proof):(selected_hold&&hack_plus));
        wire [4:0] selected_cmd=classic_selected?CLASSIC_LOAD_CMD:OVERLAY_LOAD_CMD;
        wire [OVERLAY_PW-1:0] selected_pages=classic_selected?OVERLAY_PW'(CLASSIC_LOAD_PAGES):OVERLAY_LOAD_PAGES;
        wire [OVERLAY_AW-1:0] selected_addr=classic_selected?OVERLAY_AW'(CLASSIC_LOAD_ADDR):OVERLAY_LOAD_ADDR;
        wire [15:0] selected_data=classic_selected?CLASSIC_LOAD_DATA:OVERLAY_LOAD_DATA;
        assign overlay_selector_access=hack_plus&&FIXTURE_VALID&&
                                      cpu_mem_addr==OVERLAY_SELECTOR_FIXTURE;
        assign OVERLAY_CPU_BLOCKED=store_blocked||external_cpu_reset||
                                    (!hack_plus&&(!classic_selected||!classic_proof))||!FIXTURE_VALID||OVERLAY_TRAP;
        assign irq_valid=irq_forward&&!OVERLAY_TRAP;
        // A bad selector or noncommon IRQ vector stops the processor. The
        // trap survives the resulting CPU reset and is cleared by trusted
        // board/host reset or an explicit held recovery, not by guest code.
        always_ff @(posedge clk)begin
            if(rst||selected_hold||legacy_cpu_stop)OVERLAY_TRAP<=0;
            else if(OVERLAY_SELECTOR_FAULT||OVERLAY_IRQ_FAULT)OVERLAY_TRAP<=1;
        end
        atlas_instruction_overlay #(.MAX_PAGES(OVERLAY_MAX_PAGES),.ALLOW_CLASSIC_FLAT(CLASSIC_ENABLED)) store(
            .clk(clk),.rst(rst),.cpu_reset(external_cpu_reset),.hack_plus(hack_plus&&FIXTURE_VALID),
            .host_hold(store_hold),.load_cmd(selected_cmd),.load_pages(selected_pages),
            .load_addr(selected_addr),.load_data(selected_data),.image_ready(OVERLAY_IMAGE_READY),
            .cpu_blocked(store_blocked),.load_active(OVERLAY_LOAD_ACTIVE),.verify_pending(OVERLAY_VERIFY_PENDING),
            .loader_fault(OVERLAY_LOADER_FAULT),.written_words(OVERLAY_WRITTEN_WORDS),
            .verified_words(OVERLAY_VERIFIED_WORDS),.verified_read_data(OVERLAY_VERIFIED_DATA),.published_pages(OVERLAY_PUBLISHED_PAGES),
            .pc(cpu_pc),.instruction(cpu_instruction),
            .selector_write(cpu_mem_write&&cpu_retire&&overlay_selector_access&&!bank_owned),
            .selector_wdata(cpu_mem_out),.selector_rdata(overlay_selector_rdata),.selected_page(OVERLAY_SELECTED_PAGE),
            .selector_fault(OVERLAY_SELECTOR_FAULT),.irq_context_valid(cpu_irq_context_valid),
            .irq_request(irq_raw_valid),.irq_vector(irq_vector),.irq_forward(irq_forward),.irq_fault(OVERLAY_IRQ_FAULT));
    end else begin:instruction_flat_default
        assign cpu_instruction=legacy_instruction;
        assign irq_valid=irq_raw_valid;
        assign overlay_selector_access=0;assign overlay_selector_rdata=0;
        assign OVERLAY_IMAGE_READY=0;assign OVERLAY_CPU_BLOCKED=0;
        assign OVERLAY_LOAD_ACTIVE=0;assign OVERLAY_VERIFY_PENDING=0;assign OVERLAY_LOADER_FAULT=0;
        assign OVERLAY_WRITTEN_WORDS=0;assign OVERLAY_VERIFIED_WORDS=0;assign OVERLAY_VERIFIED_DATA=0;
        assign OVERLAY_PUBLISHED_PAGES=0;assign OVERLAY_SELECTED_PAGE=0;
        assign OVERLAY_SELECTOR_FAULT=0;assign OVERLAY_IRQ_FAULT=0;assign OVERLAY_TRAP=0;
    end endgenerate


    // =========================================================================
    // Peripherie-Decoder (Memory-Mapped IO)
    // Leitet CPU-Zugriffe auf die richtige Komponente weiter
    // =========================================================================
    logic per_write;  // mode-gated CPU MMIO write from RAM decoder

    // Adress-Dekodierung
    logic sel_vga, sel_sprites, sel_blitter, sel_sound, sel_irq;
    logic sel_uart, sel_rtc, sel_timer, sel_bank, sel_mailbox;
    logic sel_mouse, sel_mouse_meta, sel_pad, sel_storage;

    // BEGIN GENERATED CPU DECODER (Spec/memory_map.json)
    logic sel_bank_window; // decoded, physical backing pending
    assign sel_vga = hack_plus && ((cpu_mem_addr >= 16'h6001) && (cpu_mem_addr <= 16'h600F));
    assign sel_sprites = hack_plus && ((cpu_mem_addr >= 16'h6100) && (cpu_mem_addr <= 16'h617F));
    assign sel_blitter = hack_plus && ((cpu_mem_addr >= 16'h6200) && (cpu_mem_addr <= 16'h620A));
    assign sel_sound = hack_plus && ((cpu_mem_addr >= 16'h6300) && (cpu_mem_addr <= 16'h6331));
    assign sel_uart = hack_plus && ((cpu_mem_addr >= 16'h6400) && (cpu_mem_addr <= 16'h6401));
    assign sel_rtc = hack_plus && ((cpu_mem_addr >= 16'h6410) && (cpu_mem_addr <= 16'h6415));
    assign sel_timer = hack_plus && ((cpu_mem_addr >= 16'h6420) && (cpu_mem_addr <= 16'h6423));
    assign sel_bank = hack_plus && (cpu_mem_addr == 16'h6430);
    assign sel_mouse = hack_plus && ((cpu_mem_addr >= 16'h6440) && (cpu_mem_addr <= 16'h6442));
    assign sel_mouse_meta = hack_plus && (NATIVE_720P!=0 && NATIVE_POINTER_MMIO!=0) && (cpu_mem_addr == 16'h6443);
    assign sel_mailbox = hack_plus && ((cpu_mem_addr >= 16'h6450) && (cpu_mem_addr <= 16'h6457));
    assign sel_pad = hack_plus && ((cpu_mem_addr >= 16'h6460) && (cpu_mem_addr <= 16'h6463));
    assign sel_irq = hack_plus && ((cpu_mem_addr >= 16'h6470) && (cpu_mem_addr <= 16'h647F));
    assign sel_storage = hack_plus && ((cpu_mem_addr >= 16'h6480) && (cpu_mem_addr <= 16'h6486));
    assign sel_bank_window = hack_plus && ((cpu_mem_addr >= 16'h7000) && (cpu_mem_addr <= 16'h7FFF));
    // END GENERATED CPU DECODER

    // Explicit research profile ONLY; canonical MMIO map remains reserved.
    // Classic, reset/loader hold and IRQ context see zero and cannot alter
    // the local CRC session. Retiring RMW is an illegal device write, not
    // a valid START/ABORT/DATA command. No stall, IRQ, bus-master or owner
    // authority is added. A colliding overlay selector is rejected above.
    logic sel_crc_candidate,crc_candidate_write;
    logic [15:0] crc_candidate_rdata;
    generate if(CRC_MMIO_CANDIDATE!=0)begin:crc_candidate
        assign sel_crc_candidate=hack_plus&&!cpu_rst_combined&&
            !cpu_irq_context_valid&&!overlay_selector_access&&
            cpu_mem_addr>=16'h6600&&cpu_mem_addr<=16'h6607;
        assign crc_candidate_write=sel_crc_candidate&&per_write&&cpu_retire;
        wire [2:0] crc_offset=crc_candidate_write&&cpu_read_intent ?
                                3'd7 : cpu_mem_addr[2:0];
        atlas_crc32_mmio device(.clk(clk),.rst(cpu_rst_combined),
            .enable(hack_plus),.select(sel_crc_candidate),
            .write(crc_candidate_write),.offset(crc_offset),
            .wdata(cpu_mem_out),.rdata(crc_candidate_rdata));
    end else begin:crc_candidate_disabled
        assign sel_crc_candidate=1'b0;assign crc_candidate_write=1'b0;
        assign crc_candidate_rdata=16'b0;
    end endgenerate

    // DOS2af opt-in composition. The trusted external loader must
    // independently authenticate the exact image (SHA-256 in the scope
    // profile) before asserting FILE_ROM_TRUSTED. Counts alone are not
    // authenticity. CPU-local kernel RAM is written only by hack_ram's
    // CPU port. No new DMA writer or guest-controlled admission.
    // No CPU wait optimization enabled here: native polling remains
    // correct; timer-qualified bounded wait is a separate integration.
    wire sel_file_bulk,sel_file_crc,sel_file_echo;
    wire file_local_write_allow;
    wire [15:0] file_bulk_rd,file_crc_rd,file_echo_rd;
    // Opt-in R3 only. Isolate the protected file read data from the ALU
    // without delaying or bypassing the actual access/retirement guard.
    wire [15:0] file_read_operand;
    generate if(FILE_DOCUMENT_READ_PIPELINE!=0 && FILE_DOCUMENT_CANDIDATE!=0 && FILE_CONFIG_VALID)begin:file_read_pipeline
        wire selected=sel_file_bulk||sel_file_crc||sel_file_echo;
        wire [15:0] raw=sel_file_bulk?file_bulk_rd:sel_file_crc?file_crc_rd:sel_file_echo?file_echo_rd:16'd0;
        atlas_file_mmio_read_stability read_boundary(.clk(clk),.rst(cpu_rst_combined),
            .selected(selected),.read_intent(cpu_read_intent),.write_intent(cpu_write_intent),
            .raw_data(raw),.retire(cpu_retire),.hold(file_read_hold),.operand(file_read_operand));
    end else begin:file_read_direct
        assign file_read_hold=0;
        assign file_read_operand=sel_file_bulk?file_bulk_rd:sel_file_crc?file_crc_rd:sel_file_echo?file_echo_rd:16'd0;
    end endgenerate

    generate if(FILE_SERVICE_CANDIDATE!=0 && FILE_CONFIG_VALID && FILE_DOCUMENT_CANDIDATE==0)begin:file_candidate
        wire image_complete=OVERLAY_IMAGE_READY&&
            !OVERLAY_LOAD_ACTIVE&&!OVERLAY_VERIFY_PENDING&&!OVERLAY_LOADER_FAULT&&
            !OVERLAY_SELECTOR_FAULT&&!OVERLAY_IRQ_FAULT&&!OVERLAY_TRAP&&
            OVERLAY_PUBLISHED_PAGES==4'd8&&OVERLAY_WRITTEN_WORDS==17'd90112&&
            OVERLAY_VERIFIED_WORDS==17'd90112;
        // The external digest proof is admitted only on a fresh rising
        // edge AFTER complete readback, while the CPU is held. A stale
        // high qualifier across reload/reset cannot approve a new image.
        logic trust_previous,rom_qualified;
        always_ff @(posedge clk)begin
            if(rst)begin trust_previous<=1;rom_qualified<=0;end
            else begin
                trust_previous<=FILE_ROM_TRUSTED;
                if(!image_complete||OVERLAY_LOAD_CMD!=0||!FILE_ROM_TRUSTED)
                    rom_qualified<=0;
                else if(OVERLAY_HOST_HOLD&&!trust_previous)
                    rom_qualified<=1;
            end
        end
        wire trusted_image=FILE_ROM_TRUSTED&&rom_qualified&&image_complete;
        wire native_owner,svc,echo;
        assign sel_file_bulk=hack_plus&&!overlay_selector_access&&!bank_owned&&cpu_mem_addr>=16'h66c0&&cpu_mem_addr<=16'h66c7;
        assign sel_file_crc=hack_plus&&!overlay_selector_access&&!bank_owned&&cpu_mem_addr>=16'h66c8&&cpu_mem_addr<=16'h66cf;
        assign sel_file_echo=hack_plus&&!overlay_selector_access&&!bank_owned&&cpu_mem_addr>=16'h66d0&&cpu_mem_addr<=16'h66d7;
        atlas_file_native_scope #(.ECHO_BEGIN_PC(27695),.ECHO_END_PC(27780),
            .Y_ECHO_BEGIN_PC(29192),.Y_ECHO_END_PC(29300),.PENDING_PC(21091)) native_scope(
            .clk(clk),.reset(rst),.cpu_rst(cpu_rst_combined),.rom_trusted(trusted_image),
            .hack_plus(hack_plus),.irq_context(cpu_irq_context_valid),
            .cpu_retire(cpu_retire),.cpu_mem_write(cpu_mem_write),.bank_owned(bank_owned),
            .cpu_addr(cpu_mem_addr),.cpu_wdata(cpu_mem_out),.expected_owner(FILE_OWNER_ID),
            .cpu_pc(cpu_pc),.selected_page(OVERLAY_SELECTED_PAGE),
            .native_owner_valid(),.native_owner(),.owner_live(native_owner),
            .service_active(svc),.echo_scope(echo),.pending_scope());
        assign FILE_OWNER_LIVE=native_owner&&FILE_OWNER_ENABLED;
        assign FILE_SERVICE_ACTIVE=svc&&FILE_OWNER_ENABLED;
        assign FILE_ECHO_SCOPE=echo&&FILE_OWNER_ENABLED;
        atlas_file_authenticated_mmio file_link(
            .h_clk(FILE_H_CLK),.cpu_clk(clk),.reset(rst),.cpu_rst(cpu_rst_combined),
            .h_access(FILE_H_ACCESS),.owner_live(FILE_OWNER_LIVE),
            .owner_recovered(FILE_OWNER_RECOVERED),.owner_boot(FILE_OWNER_BOOT),
            .owner_lease(FILE_OWNER_LEASE),.owner_id(FILE_OWNER_ID),
            .avs_address(FILE_AFSB_ADDR),.avs_read(FILE_AFSB_READ),.avs_write(FILE_AFSB_WRITE),
            .avs_byteenable(FILE_AFSB_BE),.avs_writedata(FILE_AFSB_WDATA),
            .avs_readdata(FILE_AFSB_RDATA),.avs_waitrequest(FILE_AFSB_WAIT),
            .grant_address(FILE_AFGE_ADDR),.grant_read(FILE_AFGE_READ),.grant_write(FILE_AFGE_WRITE),
            .grant_byteenable(FILE_AFGE_BE),.grant_writedata(FILE_AFGE_WDATA),
            .grant_readdata(FILE_AFGE_RDATA),.grant_waitrequest(FILE_AFGE_WAIT),
            .hack_plus(hack_plus),.service_active(FILE_SERVICE_ACTIVE),.irq_context(cpu_irq_context_valid),
            .cpu_select(sel_file_bulk),.cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),
            .cpu_write_intent(cpu_write_intent),.cpu_offset(cpu_mem_addr[2:0]),.cpu_wdata(cpu_file_store_data),
            .cpu_rdata(file_bulk_rd),.echo_select(sel_file_echo),.echo_scope(FILE_ECHO_SCOPE),
            .echo_rdata(file_echo_rd),.grant_active(FILE_GRANT_ACTIVE),.armed(FILE_ARMED),
            .cpu_words(),.state_code(),.fenced(),.req_valid(),.req_boot(),.req_lease(),.req_owner(),.req_id(),
            .afsb_quiescent(FILE_AFSB_QUIESCENT),.afge_quiescent(FILE_AFGE_QUIESCENT));
        atlas_reflected_file_crc crc(
            .clk(clk),.rst(rst||cpu_rst_combined),.trusted_live(FILE_OWNER_LIVE&&FILE_GRANT_ACTIVE),
            .service_active(FILE_SERVICE_ACTIVE),.irq_context(cpu_irq_context_valid),
            .select(sel_file_crc),.retire(cpu_retire),.read_intent(cpu_read_intent),
            .write_intent(cpu_write_intent),.offset(cpu_mem_addr[2:0]),.wdata(cpu_mem_out),.rdata(file_crc_rd));
        assign FILE_ADW_RDATA=0;assign FILE_ADW_WAIT=0;
        assign FILE_ADW_H_QUIESCENT=0;assign FILE_ADW_C_QUIESCENT_HOST=0;assign FILE_DOCUMENT_QUIESCENT=0;
        assign FILE_ADW_H_NONCE_FRESH=0;assign FILE_ADW_C_NONCE_FRESH_HOST=0;assign FILE_DOCUMENT_RESET_FRESH=0;
        assign FILE_DOC_CODE_FAULT=0;assign file_local_write_allow=1;
    end else if(FILE_SERVICE_CANDIDATE!=0 && FILE_CONFIG_VALID && FILE_DOCUMENT_CANDIDATE!=0)begin:file_document_candidate
        wire image_complete=OVERLAY_IMAGE_READY&&
            !OVERLAY_LOAD_ACTIVE&&!OVERLAY_VERIFY_PENDING&&!OVERLAY_LOADER_FAULT&&
            !OVERLAY_SELECTOR_FAULT&&!OVERLAY_IRQ_FAULT&&!OVERLAY_TRAP&&
            OVERLAY_PUBLISHED_PAGES==4'd8&&OVERLAY_WRITTEN_WORDS==17'd90112&&
            OVERLAY_VERIFIED_WORDS==17'd90112;
        // The external digest proof is admitted only on a fresh rising
        // edge AFTER complete readback, while the CPU is held. A stale
        // high qualifier across reload/reset cannot approve a new image.
        logic trust_previous,rom_qualified;
        always_ff @(posedge clk)begin
            if(rst)begin trust_previous<=1;rom_qualified<=0;end
            else begin
                trust_previous<=FILE_ROM_TRUSTED;
                if(!image_complete||OVERLAY_LOAD_CMD!=0||!FILE_ROM_TRUSTED)
                    rom_qualified<=0;
                else if(OVERLAY_HOST_HOLD&&!trust_previous)
                    rom_qualified<=1;
            end
        end
        wire trusted_image=FILE_ROM_TRUSTED&&rom_qualified&&image_complete;
        wire native_owner;
        assign sel_file_bulk=hack_plus&&!overlay_selector_access&&!bank_owned&&cpu_mem_addr>=16'h66c0&&cpu_mem_addr<=16'h66c7;
        assign sel_file_crc=hack_plus&&!overlay_selector_access&&!bank_owned&&cpu_mem_addr>=16'h66c8&&cpu_mem_addr<=16'h66cf;
        assign sel_file_echo=hack_plus&&!overlay_selector_access&&!bank_owned&&cpu_mem_addr>=16'h66d0&&cpu_mem_addr<=16'h66d7;
        // The independent owner witness tracks only retired kernel RAM
        // writes here. No legacy service/echo scope is used by ADW1.
        atlas_file_native_scope native_scope(
            .clk(clk),.reset(rst),.cpu_rst(cpu_rst_combined),.rom_trusted(trusted_image),
            .hack_plus(hack_plus),.irq_context(cpu_irq_context_valid),
            .cpu_retire(cpu_retire),.cpu_mem_write(cpu_mem_write),.bank_owned(bank_owned),
            .cpu_addr(cpu_mem_addr),.cpu_wdata(cpu_mem_out),.expected_owner(FILE_OWNER_ID),
            .cpu_pc(cpu_pc),.selected_page(OVERLAY_SELECTED_PAGE),
            .native_owner_valid(),.native_owner(),.owner_live(native_owner),
            .service_active(),.echo_scope(),.pending_scope());
        assign FILE_OWNER_LIVE=native_owner&&FILE_OWNER_ENABLED&&FILE_DOC_CODE_PROTECTED&&!FILE_DOC_CODE_FAULT;
        atlas_native_doc_hps_service document_link(
            .h_clk(FILE_H_CLK),.cpu_clk(clk),.reset(rst),.cpu_rst(cpu_rst_combined),
            .h_access(FILE_H_ACCESS),.adw_access(FILE_ADW_H_ACCESS),
            .rom_trusted(trusted_image),.code_protected(FILE_DOC_CODE_PROTECTED),
            .trusted_owner_enabled(FILE_OWNER_ENABLED),.native_owner_live(native_owner),.owner_recovered(FILE_OWNER_RECOVERED),
            .owner_boot(FILE_OWNER_BOOT),.owner_lease(FILE_OWNER_LEASE),.owner_id(FILE_OWNER_ID),
            .afsb_address(FILE_AFSB_ADDR),.afsb_read(FILE_AFSB_READ),.afsb_write(FILE_AFSB_WRITE),
            .afsb_byteenable(FILE_AFSB_BE),.afsb_writedata(FILE_AFSB_WDATA),
            .afsb_readdata(FILE_AFSB_RDATA),.afsb_waitrequest(FILE_AFSB_WAIT),
            .afge_address(FILE_AFGE_ADDR),.afge_read(FILE_AFGE_READ),.afge_write(FILE_AFGE_WRITE),
            .afge_byteenable(FILE_AFGE_BE),.afge_writedata(FILE_AFGE_WDATA),
            .afge_readdata(FILE_AFGE_RDATA),.afge_waitrequest(FILE_AFGE_WAIT),
            .adw_address(FILE_ADW_ADDR),.adw_read(FILE_ADW_READ),.adw_write(FILE_ADW_WRITE),
            .adw_byteenable(FILE_ADW_BE),.adw_writedata(FILE_ADW_WDATA),
            .adw_readdata(FILE_ADW_RDATA),.adw_waitrequest(FILE_ADW_WAIT),
            .hack_plus(hack_plus),.irq_context(cpu_irq_context_valid),
            .cpu_select_file(sel_file_bulk),.cpu_select_echo(sel_file_echo),
            .cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),
            .cpu_mem_write(cpu_mem_write),.bank_owned(bank_owned),
            .cpu_addr(cpu_mem_addr),.cpu_wdata(cpu_mem_out),.cpu_file_wdata(cpu_file_store_data),
            .cpu_rdata(cpu_mem_in),.cpu_pc(cpu_pc),.selected_page(OVERLAY_SELECTED_PAGE),
            .file_rdata(file_bulk_rd),.echo_rdata(file_echo_rd),.cpu_words(),
            .armed(FILE_ARMED),.state_code(),.fenced(),.req_valid(),.req_boot(),.req_lease(),.req_owner(),.req_id(),
            .grant_active(FILE_GRANT_ACTIVE),.service_active(FILE_SERVICE_ACTIVE),.echo_scope(FILE_ECHO_SCOPE),
            .scope(),.delivered_request_id(),.exclusive(),.scrubbed(),
            .afsb_quiescent(FILE_AFSB_QUIESCENT),.afge_quiescent(FILE_AFGE_QUIESCENT),
            .adw_h_drained(FILE_ADW_H_QUIESCENT),.adw_c_drained(),.adw_c_drained_host(FILE_ADW_C_QUIESCENT_HOST),
            .document_quiet(FILE_DOCUMENT_QUIESCENT),
            .adw_h_nonce_fresh(FILE_ADW_H_NONCE_FRESH),.adw_c_nonce_fresh_host(FILE_ADW_C_NONCE_FRESH_HOST),
            .document_reset_fresh(FILE_DOCUMENT_RESET_FRESH),.host_witness_live(),.host_witness_boot(),
            .host_witness_lease(),.host_witness_owner(),.host_witness_id(),
            .allow_local_code_write(file_local_write_allow),.code_locked(),.code_fault(FILE_DOC_CODE_FAULT));
        atlas_reflected_file_crc crc(
            .clk(clk),.rst(rst||cpu_rst_combined),.trusted_live(FILE_OWNER_LIVE&&FILE_GRANT_ACTIVE),
            .service_active(FILE_SERVICE_ACTIVE),.irq_context(cpu_irq_context_valid),
            .select(sel_file_crc),.retire(cpu_retire),.read_intent(cpu_read_intent),
            .write_intent(cpu_write_intent),.offset(cpu_mem_addr[2:0]),.wdata(cpu_mem_out),.rdata(file_crc_rd));
    end else begin:file_candidate_disabled
        assign sel_file_bulk=0;assign sel_file_crc=0;assign sel_file_echo=0;
        assign file_bulk_rd=0;assign file_crc_rd=0;assign file_echo_rd=0;
        assign FILE_AFSB_RDATA=0;assign FILE_AFSB_WAIT=0;
        assign FILE_AFGE_RDATA=0;assign FILE_AFGE_WAIT=0;
        assign FILE_OWNER_LIVE=0;assign FILE_SERVICE_ACTIVE=0;assign FILE_ECHO_SCOPE=0;
        assign FILE_GRANT_ACTIVE=0;assign FILE_ARMED=0;
        assign FILE_AFSB_QUIESCENT=0;assign FILE_AFGE_QUIESCENT=0;
        assign FILE_ADW_RDATA=0;assign FILE_ADW_WAIT=0;
        assign FILE_ADW_H_QUIESCENT=0;assign FILE_ADW_C_QUIESCENT_HOST=0;assign FILE_DOCUMENT_QUIESCENT=0;
        assign FILE_ADW_H_NONCE_FRESH=0;assign FILE_ADW_C_NONCE_FRESH_HOST=0;assign FILE_DOCUMENT_RESET_FRESH=0;
        assign FILE_DOC_CODE_FAULT=0;assign file_local_write_allow=1;
    end endgenerate

    assign TEXT854_MMIO_RST = !(TEXT854_MMIO||NATIVE_720P) || cpu_rst_combined || ext_rst;
    assign TEXT854_MMIO_SELECT = !TEXT854_MMIO_RST &&
        cpu_mem_addr >= 16'h6080 && cpu_mem_addr <= 16'h6083;
    assign TEXT854_MMIO_WRITE = TEXT854_MMIO_SELECT && per_write;
    assign TEXT854_MMIO_OFFSET = TEXT854_MMIO_SELECT ? cpu_mem_addr[1:0] : 2'b0;
    assign TEXT854_MMIO_WDATA = TEXT854_MMIO_SELECT ? cpu_mem_out : 16'b0;

    assign DISPLAY720_MMIO_RST = !(DISPLAY720_MMIO||NATIVE_720P) || cpu_rst_combined || ext_rst;
    assign DISPLAY720_MMIO_SELECT = !DISPLAY720_MMIO_RST &&
        cpu_mem_addr >= 16'h6084 && cpu_mem_addr <= 16'h6085;
    assign DISPLAY720_MMIO_WRITE = DISPLAY720_MMIO_SELECT && per_write;
    assign DISPLAY720_MMIO_OFFSET = DISPLAY720_MMIO_SELECT && cpu_mem_addr[0];
    assign DISPLAY720_MMIO_WDATA = DISPLAY720_MMIO_SELECT ? cpu_mem_out : 16'b0;

    // =========================================================================
    // VGA-Konfigurationsregister
    // =========================================================================
    logic        vga_mode;
    logic [26:0] vga_fb_base;
    logic  [7:0] vga_palette_0, vga_palette_1;
    logic vga_busy, vga_rejected, vga_invalid, vga_frame_start;
    logic [43:0] vga_pixel_config;
    atlas_vga_commit #(.WIDE_720(WIDE_720),.NATIVE_854(NATIVE_720P)) config_mailbox (
        .sys_clk(clk), .sys_rst(ext_rst),
        .commit(per_write && sel_vga && cpu_mem_addr==16'h6006 && cpu_mem_out[0]),
        .shadow({vga_mode,vga_fb_base,vga_palette_0,vga_palette_1}),
        .busy(vga_busy), .rejected(vga_rejected), .invalid(vga_invalid),
        .pixel_clk(clk_25mhz), .pixel_rst(video_rst | !pixel_hack_plus),
        .frame_start(vga_frame_start), .pixel_config(vga_pixel_config)
    );

    always_ff @(posedge clk) begin
        if (ext_rst) begin
            vga_mode      <= NATIVE_720P!=0;
            vga_fb_base   <= 27'h0;
            vga_palette_0 <= 8'h00;
            vga_palette_1 <= 8'hFF;
        end else if (per_write && sel_vga) begin
            unique case (cpu_mem_addr)
                16'h6001: vga_mode      <= cpu_mem_out[0];
                16'h6002: vga_fb_base[15:0]  <= cpu_mem_out;
                16'h6003: vga_fb_base[26:16] <= cpu_mem_out[10:0];
                16'h6004: vga_palette_0 <= cpu_mem_out[7:0];
                16'h6005: vga_palette_1 <= cpu_mem_out[7:0];
                default: ;
            endcase
        end
    end

    // =========================================================================
    // UART instanziieren
    // =========================================================================
    logic [7:0] uart_rd;
    logic       uart_tx_wire,uart_irq;

    uart #(.CLK_HZ(SYSTEM_CLOCK_HZ)) uart_inst (
        .clk       (clk),
        .rst       (ext_rst),
        .rx        (GPIO_1_UART_RX),
        .tx        (uart_tx_wire),
        .reg_addr  (cpu_mem_addr[0]),
        .reg_wdata (cpu_mem_out[7:0]),
        .reg_write (per_write && sel_uart),
        .reg_read_strobe(cpu_retire && cpu_read_intent && sel_uart && !bank_owned),
        .reg_rdata (uart_rd), .irq_event(uart_irq)
    );

    assign GPIO_1_UART_TX = hack_plus && !rst ? uart_tx_wire : 1'b1;

    // =========================================================================
    // RTC instanziieren
    // =========================================================================
    logic [15:0] rtc_rd;

    rtc #(.TICKS_PER_SEC(SYSTEM_CLOCK_HZ)) rtc_inst (
        .clk       (clk),
        .rst       (ext_rst),
        .reg_addr  (cpu_mem_addr[2:0]),
        .reg_rdata (rtc_rd),
        .upd_sec   (hps_rtc_sec),
        .upd_min   (hps_rtc_min),
        .upd_hour  (hps_rtc_hour),
        .upd_en    (hps_rtc_update),.upd_date(hps_rtc_update_date),
        .upd_day(hps_rtc_day),.upd_mon(hps_rtc_mon),.upd_year(hps_rtc_year)
    );

    // =========================================================================
    // Timer instanziieren
    // =========================================================================
    logic [15:0] tmr_rd;

    timer timer_inst (
        .clk       (clk),
        .rst       (ext_rst),
        .reg_addr  (cpu_mem_addr[1:0]),
        .reg_wdata (cpu_mem_out),
        .reg_write (per_write && sel_timer),
        .reg_rdata (tmr_rd), .irq_event(timer_irq)
    );

    // =========================================================================
    // HPS-Mailbox instanziieren
    // =========================================================================
    wire hps_storage_sel=HPS_LW_ADDR[4];
    wire [31:0] hps_legacy_rdata,hps_storage_rdata;
    assign HPS_LW_RDATA=hps_storage_sel?hps_storage_rdata:hps_legacy_rdata;
    // Actual legacy storage write strobe is unchanged. Only its data
    // cone can bypass unrelated file/CRC/echo read authority. Statically
    // disjoint address selection proves Memory[A] equals storage_rd at
    // every accepted sector write (including RMW).
    wire [15:0] sector_write_data = (FILE_DOCUMENT_SECTOR_STORE!=0 && FILE_CONFIG_VALID) ?
                                    cpu_sector_store_data : cpu_mem_out;
    atlas_sector_mmio storage_mmio (
        .clk(clk),.rst(cpu_rst_combined || ext_rst),
        .cpu_write(per_write && sel_storage),.cpu_offset(cpu_mem_addr[3:0]),
        .cpu_wdata(sector_write_data),.cpu_rdata(storage_rd),
        .hps_write(HPS_LW_WRITE && hps_storage_sel && !ext_rst),
        .hps_offset(HPS_LW_ADDR[3:0]),.hps_wdata(HPS_LW_WDATA),
        .hps_rdata(hps_storage_rdata)
    );
    wire [15:0] legacy_kbd_key,legacy_mouse_x,legacy_mouse_y,legacy_mouse_btn,legacy_mouse_meta;
    hps_mailbox #(.RESET_HALT(HPS_BOOT_HALT),.NATIVE_MOUSE(NATIVE_720P&&NATIVE_POINTER_MMIO)) mailbox_inst (
        .clk        (clk),
        .rst        (rst),
        .hps_addr   (HPS_LW_ADDR),
        .hps_wdata  (HPS_LW_WDATA),
        .hps_write  (HPS_LW_WRITE && !hps_storage_sel && !protected_classic_mode),
        .hps_read   (HPS_LW_READ && !hps_storage_sel && !protected_classic_mode),
        .hps_rdata  (hps_legacy_rdata),
        .cpu_rst    (hps_cpu_rst),
        .cpu_halt   (hps_cpu_halt),
        .rom_wr_addr(hps_rom_addr),
        .rom_wr_data(hps_rom_data),
        .rom_wr_en  (hps_rom_wr_en),
        .rtc_sec    (hps_rtc_sec),
        .rtc_min    (hps_rtc_min),
        .rtc_hour   (hps_rtc_hour),
        .rtc_update (hps_rtc_update),.rtc_update_date(hps_rtc_update_date),
        .rtc_day(hps_rtc_day),.rtc_mon(hps_rtc_mon),.rtc_year(hps_rtc_year),
        .kbd_key    (legacy_kbd_key),
        .mouse_x    (legacy_mouse_x),
        .mouse_y    (legacy_mouse_y),
        .mouse_btn  (legacy_mouse_btn),
        .mouse_meta (legacy_mouse_meta),
        .pad_btn    (hps_pad_btn),
        .pad_left   (hps_pad_left),
        .pad_right  (hps_pad_right),
        .pad_trg    (hps_pad_trg),
        .cmd_done   (1'b1)  // vereinfacht: sofort quittieren
    );
    generate if(TYPED_HID==1)begin:protected_hid_source
    wire [15:0] native_key,native_x,native_y,native_buttons,native_meta;
    atlas_hid_guest_mux #(.TYPED_HID(1)) select_hid(
        .cpu_reset(cpu_rst_combined||ext_rst),.legacy_key(legacy_kbd_key),.legacy_x(legacy_mouse_x),.legacy_y(legacy_mouse_y),
        .legacy_buttons(legacy_mouse_btn),.legacy_meta(legacy_mouse_meta),.typed_key(HID_KEY),.typed_mouse_packed(HID_MOUSE_PACKED),
        .typed_mouse_sequence(HID_MOUSE_SEQUENCE),.typed_mouse_valid(HID_MOUSE_VALID),.key(native_key),.x(native_x),.y(native_y),
        .buttons(native_buttons),.meta(native_meta));
    wire classic_input=protected_classic_mode;
    assign hps_kbd_key=classic_input?
        ((!cpu_rst_combined&&CLASSIC_HID_VALID)?CLASSIC_HID_KEY:16'd0):native_key;
    assign {hps_mouse_x,hps_mouse_y,hps_mouse_btn,hps_mouse_meta}=classic_input?
        64'd0:{native_x,native_y,native_buttons,native_meta};
    end else begin:legacy_hid_source
        assign {hps_kbd_key,hps_mouse_x,hps_mouse_y,hps_mouse_btn,hps_mouse_meta}=
          {legacy_kbd_key,legacy_mouse_x,legacy_mouse_y,legacy_mouse_btn,legacy_mouse_meta};
    end endgenerate

    // =========================================================================
    // Sound-Chip instanziieren
    // =========================================================================
    logic [15:0] snd_rd;
    logic [1:0] audio_wire;
    // GPIO0 belongs entirely to XSD when enabled. Never bind the
    // legacy audio output to those pins; a separate board audio path remains.
    assign GPIO_0_AUDIO = !USE_XSD_V25 && hack_plus && !rst ? audio_wire : 2'b00;
    // Signed digital PCM mix for board-level HDMI I2S transport.
    logic [15:0] snd_mix_left,snd_mix_right;
    assign AUDIO_PCM_ENABLE=!ext_rst;
    assign AUDIO_PCM_LEFT=AUDIO_PCM_ENABLE?snd_mix_left:16'b0;
    assign AUDIO_PCM_RIGHT=AUDIO_PCM_ENABLE?snd_mix_right:16'b0;
    wire hdmi_audio_irq=HDMI_AUDIO_IRQ!=0&&!ext_rst&&HDMI_AUDIO_FAULT_EVENT;

    sound_chip #(.CLOCK_HZ(SYSTEM_CLOCK_HZ)) snd_inst (
        .clk       (clk),
        .rst       (ext_rst),
        .reg_addr  ({2'b0,cpu_mem_addr[5:0]}),
        .reg_data  (cpu_mem_out),
        .reg_write (per_write && sel_sound),
        .reg_read_strobe(cpu_retire && cpu_read_intent && sel_sound && !bank_owned),
        .reg_read  (snd_rd),
        .sdram_addr(snd_sdram_addr),
        .sdram_data(snd_mem_rsp_data), .sdram_req(snd_sdram_req),
        .sdram_ready(snd_mem_req_ready),.sdram_ack(snd_mem_rsp_valid),
        .sdram_rsp_ready(snd_mem_rsp_ready),.sdram_error(snd_mem_rsp_error),
        .midi_rx   (GPIO_1_MIDI_RX),
        .audio_l   (audio_wire[0]),
        .audio_r   (audio_wire[1]),.mix_left(snd_mix_left),.mix_right(snd_mix_right),
        .irq_refill(snd_refill_irq),.irq_fault(snd_fault_irq),.irq_midi(snd_midi_irq)
    );

    // =========================================================================
    // VGA-Controller instanziieren
    // =========================================================================
    // Scanout consumes tagged pixel-clock words. The verified logical
    // pipeline is now attached to the common read-only video master;
    // unavailable SDRAM still produces errors and a black background.
    logic vga_word_needed, vga_word_valid;
    logic [25:0] vga_word_addr, vga_word_tag;
    logic [15:0] vga_word_frame, vga_word_data, vga_frame_id;
    logic vga_active_mode, vga_config_error;
    logic [25:0] vga_active_base;
    logic vga_scanout_underflow, vga_prefetch_busy, vga_prefetch_error, vga_prefetch_fault;

    // Timing- und Compositing-Signale zwischen VGA-Controller und Sprite Engine
    logic  [9:0] vga_hcount, vga_vcount;
    logic  [7:0] sprite_pixel_out;
    logic sprite_valid_out,vga_background_opaque;
    logic [15:0] sprite_frame_out,sprite_tile_errors;
    logic [9:0] sprite_x_out,sprite_y_out;
    logic sprite_sys_fault,sprite_deadline_miss;

    logic classic_hs, classic_vs, classic_de, extended_hs, extended_vs, extended_de;
    logic [23:0] classic_rgb, extended_rgb;
    logic [12:0] classic_fb_addr;
    logic [15:0] classic_fb_data;
    wire legacy_classic_hs,legacy_classic_vs,legacy_classic_de;
    wire [23:0] legacy_classic_rgb;
    wire [12:0] legacy_classic_addr;
    wire legacy_extended_hs,legacy_extended_vs,legacy_extended_de;
    wire [23:0] legacy_extended_rgb;
    wire legacy_frame_start,legacy_active_mode,legacy_cfg_error,legacy_underflow;
    wire [15:0] legacy_frame_id;
    wire [25:0] legacy_active_base,legacy_word_addr;
    wire legacy_word_needed,legacy_background;
    wire [9:0] legacy_hcount,legacy_vcount;
    wire legacy_prefetch_busy,legacy_prefetch_error,legacy_prefetch_fault;
    wire legacy_video_req,legacy_video_rsp_ready;
    wire [25:0] legacy_video_addr;
    wire [5:0] legacy_video_len;
    wire [15:0] native_text_rdata,native_mode_rdata;
    wire native_sprite_look_valid,native_sprite_first_active;
    wire [9:0] native_sprite_look_x;
    wire [8:0] native_sprite_look_y;
    vga_ctrl_a #(.SYNC_FB_READ(1),.WIDE_720(WIDE_720)) classic_vga (
        .clk_25mhz(clk_25mhz), .rst(video_rst | pixel_hack_plus | (NATIVE_720P!=0)),
        .fb_rd_addr(legacy_classic_addr), .fb_rd_data(classic_fb_data),
        .hsync(legacy_classic_hs), .vsync(legacy_classic_vs), .de(legacy_classic_de),
        .hdmi_d(legacy_classic_rgb), .hcount(), .vcount()
    );
    assign HDMI_TX_HS = pixel_hack_plus ? extended_hs : classic_hs;
    assign HDMI_TX_VS = pixel_hack_plus ? extended_vs : classic_vs;
    assign HDMI_TX_DE = pixel_hack_plus ? extended_de : classic_de;
    assign HDMI_TX_D  = pixel_hack_plus ? extended_rgb : classic_rgb;

    vga_controller #(.WIDE_720(WIDE_720)) vga_inst (
        .clk_25mhz   (clk_25mhz),
        .rst         (video_rst | !pixel_hack_plus | (NATIVE_720P!=0)),
        .vga_mode    (vga_pixel_config[43]),
        .fb_base     (vga_pixel_config[42:16]),
        .palette_0   (vga_pixel_config[15:8]),
        .palette_1   (vga_pixel_config[7:0]),
        .word_needed (legacy_word_needed),
        .word_addr   (legacy_word_addr),
        .frame_id    (legacy_frame_id), .frame_start(legacy_frame_start), .active_mode(legacy_active_mode),
        .active_base (legacy_active_base), .config_error(legacy_cfg_error),
        .underflow(legacy_underflow), .pixel_miss(),
        .word_valid  (vga_word_valid), .word_tag(vga_word_tag), .word_frame(vga_word_frame), .word_data(vga_word_data),
        .hsync       (legacy_extended_hs),
        .vsync       (legacy_extended_vs),
        .de          (legacy_extended_de),
        .r           (legacy_extended_rgb[23:16]),
        .g           (legacy_extended_rgb[15:8]),
        .b           (legacy_extended_rgb[7:0]),
        .hcount      (legacy_hcount),
        .vcount      (legacy_vcount),
        .background_opaque(legacy_background),
        .sprite_pixel(sprite_pixel_out), .sprite_valid(sprite_valid_out), .sprite_frame(sprite_frame_out),
        .sprite_x(sprite_x_out), .sprite_y(sprite_y_out)
    );

    atlas_vga_pipeline #(.BURST_WORDS(WIDE_720?32:16),.WIDE_720(WIDE_720)) video_pipeline (
        .sys_clk(clk), .sys_rst(ext_rst|(NATIVE_720P!=0)), .pixel_clk(clk_25mhz), .pixel_rst(video_rst | !pixel_hack_plus | (NATIVE_720P!=0)),
        .frame_start(legacy_frame_start), .active_mode(legacy_active_mode), .active_base(legacy_active_base),
        .frame_id(legacy_frame_id), .config_error(legacy_cfg_error),
        .hcount(legacy_hcount), .vcount(legacy_vcount),
        .word_valid(vga_word_valid), .word_tag(vga_word_tag),
        .word_frame(vga_word_frame), .word_data(vga_word_data),
        .busy(legacy_prefetch_busy), .frame_error(legacy_prefetch_error), .fault(legacy_prefetch_fault),
        .mem_req_valid(legacy_video_req), .mem_req_ready(video_mem_req_ready&&!NATIVE_720P),
        .mem_req_addr(legacy_video_addr), .mem_req_len(legacy_video_len), .mem_rsp_valid(video_mem_rsp_valid&&!NATIVE_720P),
        .mem_rsp_ready(legacy_video_rsp_ready), .mem_rsp_data(video_mem_rsp_data), .mem_rsp_error(video_mem_rsp_error), .mem_rsp_last(video_mem_rsp_last), .mem_protocol_fault(memory_protocol_fault)
    );

    generate if(NATIVE_720P)begin:native_display
        wire [10:0] classic_h,physical_h;
        wire [9:0] classic_v,physical_v,logical_x;
        wire [8:0] logical_y;
        atlas_720_classic_scanout classic_path(
            .pixel_clk(clk_25mhz),.pixel_rst(video_rst|pixel_hack_plus),.fb_rd_addr(classic_fb_addr),
            .fb_rd_data(classic_fb_data),.hcount(classic_h),.vcount(classic_v),
            .hs(classic_hs),.vs(classic_vs),.de(classic_de),.rgb(classic_rgb));
        // A mode-zero commit is explicitly invalid in the fixed RGB332
        // profile; use the out-of-range base so scanout suppresses reads.
        wire [26:0] native_base=vga_pixel_config[43]?vga_pixel_config[42:16]:27'h7ffffff;
        atlas_720_shared_display #(.FONT_FILE(NATIVE_FONT_FILE),.USE_LITERAL_FONT(NATIVE_LITERAL_FONT)) path(
            .sys_clk(clk),.sys_rst(ext_rst),.pixel_clk(clk_25mhz),.pixel_rst(video_rst|!pixel_hack_plus),
            .client_hold(cpu_rst_combined),.fb_base(native_base),
            .text_select(TEXT854_MMIO_SELECT),.text_write(TEXT854_MMIO_WRITE),.text_offset(TEXT854_MMIO_OFFSET),
            .text_wdata(TEXT854_MMIO_WDATA),.text_rdata(native_text_rdata),
            .mode_select(DISPLAY720_MMIO_SELECT),.mode_write(DISPLAY720_MMIO_WRITE),.mode_offset(DISPLAY720_MMIO_OFFSET),
            .mode_wdata(DISPLAY720_MMIO_WDATA),.mode_rdata(native_mode_rdata),
            .hcount(physical_h),.vcount(physical_v),.source_x(logical_x),.source_y(logical_y),.source_floor(),
            .frame_start(vga_frame_start),.config_error(vga_config_error),.source_release(),.word_needed(vga_word_needed),
            .frame_id(vga_frame_id),.active_base(vga_active_base),.word_addr(vga_word_addr),
            .underflow(vga_scanout_underflow),.pixel_miss(),.background_opaque(vga_background_opaque),
            .sprite_valid(sprite_valid_out),.sprite_frame(sprite_frame_out),.sprite_x(sprite_x_out),
            .sprite_y(sprite_y_out[8:0]),.sprite_pixel(sprite_pixel_out),
            .sprite_look_valid(native_sprite_look_valid),.sprite_look_x(native_sprite_look_x),.sprite_look_y(native_sprite_look_y),
            .graphics_hs(),.graphics_vs(),.graphics_de(),.graphics_rgb(),.text_h(),.text_v(),.text_front_valid(),
            .hs(extended_hs),.vs(extended_vs),.de(extended_de),.rgb(extended_rgb),
            .video_busy(vga_prefetch_busy),.frame_error(vga_prefetch_error),.video_fault(vga_prefetch_fault),
            .mem_req_valid(video_mem_req_valid),.mem_req_ready(video_mem_req_ready),.mem_req_addr(video_mem_req_addr),
            .mem_req_len(video_mem_req_len),.mem_rsp_valid(video_mem_rsp_valid),.mem_rsp_ready(video_mem_rsp_ready),
            .mem_rsp_data(video_mem_rsp_data),.mem_rsp_error(video_mem_rsp_error),
            .mem_rsp_last(video_mem_rsp_last),.mem_protocol_fault(memory_protocol_fault));
        assign native_sprite_first_active=physical_h==0&&physical_v==0;
        assign vga_hcount=logical_x;
        assign vga_vcount={1'b0,logical_y};
        assign vga_active_mode=!vga_config_error;
    end else begin:legacy_display
        assign {classic_hs,classic_vs,classic_de,classic_rgb,classic_fb_addr}=
               {legacy_classic_hs,legacy_classic_vs,legacy_classic_de,legacy_classic_rgb,legacy_classic_addr};
        assign {extended_hs,extended_vs,extended_de,extended_rgb}=
               {legacy_extended_hs,legacy_extended_vs,legacy_extended_de,legacy_extended_rgb};
        assign {vga_frame_start,vga_frame_id,vga_active_mode,vga_active_base,vga_config_error,
                vga_scanout_underflow,vga_background_opaque,vga_word_needed,vga_word_addr,vga_hcount,vga_vcount}=
               {legacy_frame_start,legacy_frame_id,legacy_active_mode,legacy_active_base,legacy_cfg_error,
                legacy_underflow,legacy_background,legacy_word_needed,legacy_word_addr,legacy_hcount,legacy_vcount};
        assign {vga_prefetch_busy,vga_prefetch_error,vga_prefetch_fault}=
               {legacy_prefetch_busy,legacy_prefetch_error,legacy_prefetch_fault};
        assign {video_mem_req_valid,video_mem_req_addr,video_mem_req_len,video_mem_rsp_ready}=
               {legacy_video_req,legacy_video_addr,legacy_video_len,legacy_video_rsp_ready};
        assign native_text_rdata=0;
        assign native_mode_rdata=0;
        assign {native_sprite_look_valid,native_sprite_first_active,native_sprite_look_x,native_sprite_look_y}=0;
    end endgenerate
    assign HDMI_TX_CLK = clk_25mhz;

    // =========================================================================
    // Sprite Engine instanziieren
    // =========================================================================
    atlas_sprite_pipeline #(.WIDE_720(WIDE_720),.NATIVE_854(NATIVE_720P)) spr_inst (
        .sys_clk(clk), .sys_rst(ext_rst), .pixel_clk(clk_25mhz), .pixel_rst(video_rst | !pixel_hack_plus),
        .reg_addr(cpu_mem_addr[6:0]), .reg_wdata(cpu_mem_out), .reg_write(per_write && sel_sprites),
        .cursor_disable(hps_cpu_halt||hps_cpu_rst||!hack_plus),
        .frame_start(vga_frame_start), .frame_id(vga_frame_id), .active_mode(vga_active_mode),
        .config_error(vga_config_error), .hcount(vga_hcount), .vcount(vga_vcount),
        .background_opaque(vga_background_opaque),
        .native_current_valid(vga_word_needed),.native_look_valid(native_sprite_look_valid),
        .native_look_x(native_sprite_look_x),.native_look_y({1'b0,native_sprite_look_y}),
        .native_first_active(native_sprite_first_active),.sprite_pixel(sprite_pixel_out), .sprite_valid(sprite_valid_out),
        .sprite_frame(sprite_frame_out), .sprite_x(sprite_x_out), .sprite_y(sprite_y_out),
        .sys_fault(sprite_sys_fault), .deadline_miss(sprite_deadline_miss), .tile_errors(sprite_tile_errors),
        .mem_req_valid(sprite_mem_req_valid), .mem_req_ready(sprite_mem_req_ready),
        .mem_req_addr(sprite_mem_req_addr), .mem_req_len(sprite_mem_req_len),
        .mem_rsp_valid(sprite_mem_rsp_valid), .mem_rsp_ready(sprite_mem_rsp_ready),
        .mem_rsp_data(sprite_mem_rsp_data), .mem_rsp_error(sprite_mem_rsp_error), .mem_rsp_last(sprite_mem_rsp_last)
    );

    // =========================================================================
    // Blitter instanziieren
    // =========================================================================
    logic [15:0] blit_rd, blit_dma_wdata, blit_dma_rdata;
    logic [26:0] blit_dma_addr;
    logic blit_dma_write, blit_dma_req, blit_dma_ready, blit_dma_done, blit_dma_error;

    blitter #(.WIDE_720(WIDE_720),.NATIVE_854(NATIVE_720P)) blit_inst (
        .clk        (clk),
        .rst       (ext_rst),
        .reg_addr   (cpu_mem_addr[3:0]),
        .reg_wdata  (cpu_mem_out),
        .reg_write  (per_write && sel_blitter),
        .reg_rdata  (blit_rd),
        .sdram_addr (blit_dma_addr),
        .sdram_we   (blit_dma_write),
        .sdram_wdata(blit_dma_wdata),
        .sdram_rdata(blit_dma_rdata),
        .sdram_req  (blit_dma_req),
        .sdram_ready(blit_dma_ready),
        .sdram_ack  (blit_dma_done),
        .sdram_error(blit_dma_error), .irq_done(blit_done_irq), .irq_error(blit_error_irq)
    );
    atlas_dma_word_bridge blit_bridge (
        .clk(clk), .rst(rst), .dev_rst(!hack_plus),
        .dev_req(blit_dma_req), .dev_ready(blit_dma_ready),
        .dev_addr(blit_dma_addr), .dev_write(blit_dma_write), .dev_wdata(blit_dma_wdata),
        .dev_done(blit_dma_done), .dev_error(blit_dma_error), .dev_rdata(blit_dma_rdata),
        .mem_req_valid(blit_mem_req_valid), .mem_req_ready(blit_mem_req_ready),
        .mem_req_addr(blit_mem_req_addr), .mem_req_write(blit_mem_req_write),
        .mem_req_wdata(blit_mem_req_wdata), .mem_rsp_valid(blit_mem_rsp_valid),
        .mem_rsp_ready(blit_mem_rsp_ready), .mem_rsp_rdata(blit_mem_rsp_data),
        .mem_rsp_error(blit_mem_rsp_error)
    );

    // =========================================================================
    // IRQ source crossing/controller. Audio refill/fault and MIDI receive
    // now wired, plus UART source 6. Other input/mailbox events remain separate.
    // CPU-reset/loader reset clears saved context AND pending/enable/mask.
    atlas_irq_vblank vblank_cross(.sys_clk(clk),.sys_rst(ext_rst),
        .pixel_clk(clk_25mhz),.pixel_rst(video_rst|!pixel_hack_plus),
        .vblank_start(NATIVE_720P?vga_frame_start:(vga_hcount==0&&vga_vcount==480)),.irq_event(vblank_irq));
    atlas_irq_controller irq_ctrl(.clk(clk),.rst(cpu_rst_combined),.hack_plus(hack_plus),
        .source_events({snd_midi_irq,uart_irq,blit_done_irq,blit_error_irq,vblank_irq,timer_irq,snd_refill_irq,(snd_fault_irq|hdmi_audio_irq)}),
        .mmio_write(per_write&&sel_irq),.mmio_offset(cpu_mem_addr[3:0]),
        .mmio_wdata(cpu_mem_out),.mmio_rdata(irq_rd),
        .irq_valid(irq_raw_valid),.irq_source(irq_source),.irq_vector(irq_vector),
        .irq_accept(cpu_irq_accept),.in_service(irq_in_service),.active_source(irq_active_source),
        .return_request(cpu_irq_return_request),.return_commit(cpu_irq_return_commit));

    // Data RAM instanziieren
    // =========================================================================
    logic [12:0] fb_wr_addr;
    logic [15:0] fb_wr_data;
    logic        fb_wr_en;
    logic [15:0] per_rd_mux;

    // Peripherie-Lesemultiplexer
    always_comb begin
        per_rd_mux = 16'h0000;
        if (sel_vga && cpu_mem_addr==16'h6007)
                         per_rd_mux = {13'b0,vga_invalid,vga_rejected,vga_busy};
        if (sel_sprites && cpu_mem_addr==16'h6107 && NATIVE_720P && NATIVE_POINTER_MMIO && NATIVE_CURSOR_MMIO) per_rd_mux = 16'hc016;
        if (sel_uart)    per_rd_mux = {8'h0, uart_rd};
        if (sel_rtc)     per_rd_mux = rtc_rd;
        if (sel_timer)   per_rd_mux = tmr_rd;
        if (sel_irq)     per_rd_mux = irq_rd;
        if (sel_storage) per_rd_mux = storage_rd;
        if (sel_crc_candidate) per_rd_mux = crc_candidate_rdata;
        if (sel_file_bulk || sel_file_crc || sel_file_echo) per_rd_mux = file_read_operand;
        if (TEXT854_MMIO_SELECT) per_rd_mux = NATIVE_720P?native_text_rdata:TEXT854_MMIO_RDATA;
        if (DISPLAY720_MMIO_SELECT) per_rd_mux = NATIVE_720P?native_mode_rdata:DISPLAY720_MMIO_RDATA;
        if (sel_sound)   per_rd_mux = snd_rd;
        if (sel_blitter) per_rd_mux = blit_rd;
        // Maus-Register (read-only für CPU)
        if (sel_mouse) begin
            unique case (cpu_mem_addr)
                16'h6440: per_rd_mux = hps_mouse_x;
                16'h6441: per_rd_mux = hps_mouse_y;
                16'h6442: per_rd_mux = hps_mouse_btn;
                default:  per_rd_mux = 16'h0000;
            endcase
        end
        if (sel_mouse_meta) per_rd_mux = hps_mouse_meta;
        // Gamepad-Register (read-only für CPU)
        if (sel_pad) begin
            unique case (cpu_mem_addr)
                16'h6460: per_rd_mux = hps_pad_btn;
                16'h6461: per_rd_mux = hps_pad_left;
                16'h6462: per_rd_mux = hps_pad_right;
                16'h6463: per_rd_mux = hps_pad_trg;
                default:  per_rd_mux = 16'h0000;
            endcase
        end
    end

    hack_ram #(.SYNC_READ(1)) ram_inst (
        .clk       (clk),
        .fb_rd_clk (clk_25mhz),
        .rst       (rst),
        .hack_plus (hack_plus),
        .address   (cpu_mem_addr),
        .data_in   (cpu_mem_out),
        .write_en  (cpu_mem_write && !bank_owned && !overlay_selector_access && file_local_write_allow),
        .data_out  (local_read_data),
        .keyboard_in(hps_kbd_key),  // ASCII-Code der aktuellen Taste (0x6000)
        .fb_addr   (fb_wr_addr),
        .fb_data   (fb_wr_data),
        .fb_write  (fb_wr_en),
        .fb_rd_addr(classic_fb_addr),
        .fb_rd_data(classic_fb_data),
        .per_addr  (),
        .per_data  (),
        .per_write (per_write),
        .per_read  (per_rd_mux)
    );


endmodule
