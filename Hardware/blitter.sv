// =============================================================================
// blitter.sv — Asynchroner DMA-Blitter für Atlas 16
//
// Führt Rechteck-Operationen im SDRAM-Framebuffer durch, ohne die CPU
// zu blockieren. Die CPU schreibt Quell-/Zieladresse und Größe in die
// Blitter-Register, setzt BLIT_START = 1 und arbeitet weiter.
// Der Blitter signalisiert das Ende über BLIT_BUSY = 0.
//
// Unterstützte Operationen:
//   COPY  (op=0): Rechteck von SRC nach DST kopieren
//   FILL  (op=1): Rechteck mit BLIT_COLOR füllen (volle Worte ohne Read)
//   STAMP (op=2): COLORKEY-Pixel lassen das entsprechende Zielpixel unverändert.
//   Ungerade Breiten erhalten das rechte Pixel im letzten Zielwort mittels RMW.
//
// Adressierung:
//   Alle Adressen sind 27-bit SDRAM-Wortadressen (16-bit Breite).
//   8bpp: jedes Wort enthält 2 Pixel (High-Byte = linkes Pixel,
//                                      Low-Byte  = rechtes Pixel).
//   WIDTH in Pixeln 1..512, Start wortausgerichtet (linkes Pixel).
//
// Zeilenabstand:
//   Zeilenbreite des Framebuffers = 256 Worte = 512 Pixel @ 8bpp.
//   Am Ende jeder Zeile wird die Adresse um (256 - word_width) vorgerückt,
//   um zur nächsten Framebufferzeile zu springen.
//
// Logischer DMA-Wortbus, geteilt mit CPU/Bank-Controller.
//   Während BLIT_BUSY = 1 sendet der Blitter Anfragen an den SDRAM-Arbiter.
//   Die CPU kann parallel weiterarbeiten — sie muss ggf. warten, wenn beide
//   gleichzeitig auf den SDRAM-Kanal 0 zugreifen (Arbitrierung im Toplevel).
//
// Register-Offsets (relativ zu 0x6200):
//   0x00  BLIT_SRC_LO    Quell-Adresse, Bits 15:0
//   0x01  BLIT_SRC_HI    Quell-Adresse, Bits 26:16
//   0x02  BLIT_DST_LO    Ziel-Adresse,  Bits 15:0
//   0x03  BLIT_DST_HI    Ziel-Adresse,  Bits 26:16
//   0x04  BLIT_WIDTH     Breite in Pixeln (1–512)
//   0x05  BLIT_HEIGHT    Höhe in Zeilen (1–256)
//   0x06  BLIT_COLOR     Füllfarbe (8-bit, für FILL-Operation)
//   0x07  BLIT_COLORKEY  Transparenzfarbe (8-bit, für STAMP-Operation)
//   0x08  BLIT_OP        0=COPY, 1=FILL, 2=STAMP
//   0x09  BLIT_START     Schreibe 1 → startet Operation
//   0x0A  BLIT_BUSY      bit0=busy, bit1=sticky error (nur lesen)
//
// Autor:  Sebastian Schwiebert
// Lizenz: MIT
// HDL:    SystemVerilog IEEE 1800-2005
// =============================================================================
module blitter #(parameter integer WIDE_720=0, NATIVE_854=0) (
    input  logic        clk,
    input  logic        rst,

    // -------------------------------------------------------------------------
    // CPU-Register-Interface (vom Peripherie-Decoder, sel_blitter aktiv)
    // -------------------------------------------------------------------------
    input  logic  [3:0] reg_addr,    // Bits [3:0] der CPU-Adresse (Offset 0–10)
    input  logic [15:0] reg_wdata,
    input  logic        reg_write,
    output logic [15:0] reg_rdata,

    // -------------------------------------------------------------------------
    // SDRAM-Interface (Kanal 0, geteilt mit CPU-Zugriff)
    // -------------------------------------------------------------------------
    output logic [26:0] sdram_addr,
    output logic        sdram_we,
    output logic [15:0] sdram_wdata,
    input  logic [15:0] sdram_rdata,
    output logic        sdram_req,
    input  logic        sdram_ready, // request accepted when req && ready
    input  logic        sdram_ack,   // completion, not unconditional success
    input  logic        sdram_error, // qualified by sdram_ack
    output logic        irq_done,
    output logic        irq_error
);
    localparam logic [15:0] OP_COPY=16'd0, OP_FILL=16'd1, OP_STAMP=16'd2;
    // Optional 854x480 color geometry; old 512/720 profiles unchanged.
    localparam logic [26:0] ROW_WORDS=NATIVE_854?27'd427:(WIDE_720?27'd360:27'd256);
    localparam logic [15:0] MAX_WIDTH=NATIVE_854?16'd854:(WIDE_720?16'd720:16'd512);
    localparam logic [15:0] MAX_HEIGHT=(NATIVE_854||WIDE_720)?16'd480:16'd256;
    logic [26:0] src_addr,dst_addr;
    // Retain full software inputs so illegal high bits cannot alias a valid size/op.
    logic [15:0] width_px,height,op;
    wire [27:0] rows_before={12'b0,height}-28'd1;
    logic [7:0] fill_color,colorkey;
    logic busy,failed;
    logic [8:0] width_words;
    logic [27:0] last_offset,src_last,dst_last;
    logic valid_rect;
    assign width_words=width_px[9:1]+{8'b0,width_px[0]};
    // 427 = 256+128+32+8+2+1; 360 = 256+64+32+8.
    // The full-size rows_before remains 28 bits even for invalid input.
    wire [27:0] row_offset=NATIVE_854?
        ((rows_before<<8)+(rows_before<<7)+(rows_before<<5)+(rows_before<<3)+(rows_before<<1)+rows_before):
        (WIDE_720?((rows_before<<8)+(rows_before<<6)+(rows_before<<5)+(rows_before<<3)):(rows_before<<8));
    assign last_offset=row_offset+{19'b0,width_words}-28'd1;
    assign src_last={1'b0,src_addr}+last_offset;
    assign dst_last={1'b0,dst_addr}+last_offset;
    // Preflight the entire rectangle before the first write; no partial
    // transfer caused by 27-bit arithmetic wrap or the 26-bit backend limit.
    assign valid_rect=width_px>=1 && width_px<=MAX_WIDTH &&
                      height>=1 && height<=MAX_HEIGHT &&
                      (op==OP_COPY || op==OP_FILL || op==OP_STAMP) &&
                      dst_last<=28'h3ffffff &&
                      (op==OP_FILL || src_last<=28'h3ffffff);

    always_ff @(posedge clk) begin
        if(rst) begin
            src_addr<=0; dst_addr<=0; width_px<=MAX_WIDTH; height<=MAX_HEIGHT;
            fill_color<=0; colorkey<=0; op<=OP_COPY;
        end else if(reg_write && !busy) begin
            case(reg_addr)
                4'h0: src_addr[15:0]<=reg_wdata;
                4'h1: src_addr[26:16]<=reg_wdata[10:0];
                4'h2: dst_addr[15:0]<=reg_wdata;
                4'h3: dst_addr[26:16]<=reg_wdata[10:0];
                4'h4: width_px<=reg_wdata;
                4'h5: height<=reg_wdata;
                4'h6: fill_color<=reg_wdata[7:0];
                4'h7: colorkey<=reg_wdata[7:0];
                4'h8: op<=reg_wdata;
                default: ;
            endcase
        end
    end
    always_comb begin
        case(reg_addr)
            4'h0: reg_rdata=src_addr[15:0];
            4'h1: reg_rdata={5'b0,src_addr[26:16]};
            4'h2: reg_rdata=dst_addr[15:0];
            4'h3: reg_rdata={5'b0,dst_addr[26:16]};
            4'h4: reg_rdata=width_px;
            4'h5: reg_rdata=height;
            4'h6: reg_rdata={8'b0,fill_color};
            4'h7: reg_rdata={8'b0,colorkey};
            4'h8: reg_rdata=op;
            4'ha: reg_rdata={14'b0,failed,busy};
            default: reg_rdata=0;
        endcase
    end

    typedef enum logic [3:0] {IDLE,WORD_START,FILL_REQ,FILL_WAIT,COPY_RD_REQ,
        COPY_RD_WAIT,DST_RD_REQ,DST_RD_WAIT,COPY_WR_REQ,COPY_WR_WAIT,NEXT_WORD} state_t;
    state_t state;
    // Each completed or rejected operation generates exactly one source
    // event; a sticky CPU-visible failed bit is NOT itself an IRQ pulse.
    assign irq_done=!rst&&state==NEXT_WORD&&col_cnt==1&&row_cnt==1;
    assign irq_error=!rst&&((state==IDLE&&reg_write&&reg_addr==4'h9&&reg_wdata[0]&&!valid_rect)||
        ((state==COPY_RD_WAIT||state==DST_RD_WAIT||state==FILL_WAIT||state==COPY_WR_WAIT)&&sdram_ack&&sdram_error));
    logic [26:0] cur_src,cur_dst;
    logic [8:0] col_cnt,row_cnt;
    logic [15:0] rd_buf,dst_buf,write_word;
    logic tail_word;
    assign tail_word=width_px[0] && col_cnt==1;
    // The valid pixels appear high-byte (left) then low-byte (right).
    // A tail never overwrites the right-hand neighboring pixel.
    always_comb begin
        write_word=(op==OP_FILL)?{fill_color,fill_color}:rd_buf;
        if(op==OP_STAMP) begin
            if(rd_buf[15:8]==colorkey) write_word[15:8]=dst_buf[15:8];
            if(rd_buf[7:0]==colorkey) write_word[7:0]=dst_buf[7:0];
        end
        if(tail_word) write_word[7:0]=dst_buf[7:0];
    end
    always_ff @(posedge clk) begin
        if(rst) begin
            state<=IDLE; busy<=0; failed<=0;
            cur_src<=0; cur_dst<=0; col_cnt<=0; row_cnt<=0; rd_buf<=0; dst_buf<=0;
        end else begin
            case(state)
                IDLE: if(reg_write && reg_addr==4'h9 && reg_wdata[0]) begin
                    if(!valid_rect) begin failed<=1; busy<=0; end
                    else begin
                        failed<=0; busy<=1;
                        cur_src<=src_addr; cur_dst<=dst_addr;
                        col_cnt<=width_words; row_cnt<=height[8:0];
                        state<=WORD_START;
                    end
                end
                WORD_START: begin
                    if(op==OP_FILL) state<=tail_word?DST_RD_REQ:FILL_REQ;
                    else state<=COPY_RD_REQ;
                end
                FILL_REQ: if(sdram_ready) state<=FILL_WAIT;
                DST_RD_REQ: if(sdram_ready) state<=DST_RD_WAIT;
                COPY_RD_REQ: if(sdram_ready) state<=COPY_RD_WAIT;
                COPY_WR_REQ: if(sdram_ready) state<=COPY_WR_WAIT;
                COPY_RD_WAIT: if(sdram_ack) begin
                    if(sdram_error) begin failed<=1; busy<=0; state<=IDLE; end
                    else begin
                        rd_buf<=sdram_rdata;
                        state<=(op==OP_STAMP || tail_word)?DST_RD_REQ:COPY_WR_REQ;
                    end
                end
                DST_RD_WAIT: if(sdram_ack) begin
                    if(sdram_error) begin failed<=1; busy<=0; state<=IDLE; end
                    else begin dst_buf<=sdram_rdata; state<=COPY_WR_REQ; end
                end
                FILL_WAIT,COPY_WR_WAIT: if(sdram_ack) begin
                    if(sdram_error) begin failed<=1; busy<=0; state<=IDLE; end
                    else state<=NEXT_WORD;
                end
                NEXT_WORD: begin
                    if(col_cnt==1 && row_cnt==1) begin
                        busy<=0; state<=IDLE;
                    end else begin
                        if(col_cnt==1) begin
                            row_cnt<=row_cnt-1'b1; col_cnt<=width_words;
                            // Current address is last word of row (not one past).
                            cur_src<=cur_src+ROW_WORDS-{18'b0,width_words}+1'b1;
                            cur_dst<=cur_dst+ROW_WORDS-{18'b0,width_words}+1'b1;
                        end else begin
                            col_cnt<=col_cnt-1'b1;
                            cur_src<=cur_src+1'b1; cur_dst<=cur_dst+1'b1;
                        end
                        state<=WORD_START;
                    end
                end
                default: begin state<=IDLE; busy<=0; failed<=1; end
            endcase
        end
    end
    always_comb begin
        sdram_req=0; sdram_we=0; sdram_addr=cur_dst; sdram_wdata=0;
        if(!rst) begin
            case(state)
                FILL_REQ: begin sdram_req=1; sdram_we=1; sdram_wdata={fill_color,fill_color}; end
                COPY_RD_REQ: begin sdram_req=1; sdram_addr=cur_src; end
                DST_RD_REQ: begin sdram_req=1; sdram_addr=cur_dst; end
                COPY_WR_REQ: begin sdram_req=1; sdram_we=1; sdram_wdata=write_word; end
                default: ;
            endcase
        end
    end
endmodule
