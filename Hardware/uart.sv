// =============================================================================
// uart.sv — Serielles Terminal (UART, 8N1)
//
// Konfigurierbare Baudrate über Parameter.
// Standard: 115.200 Baud bei 50 MHz Systemtakt.
//
// Register-Offsets (relativ zu 0x6400):
//   0: UART_DATA   (Schreiben = Byte senden, Lesen = empfangenes Byte)
//   1: UART_STATUS (Bit 0: TX_READY,  Bit 1: RX_AVAILABLE)
//
// Protokoll: 8 Datenbits, kein Paritybit, 1 Stoppbit (8N1)
//
// Autor:  Sebastian Schwiebert
// Lizenz: MIT
// HDL:    SystemVerilog IEEE 1800-2005
// =============================================================================
module uart #(
    parameter integer CLK_HZ = 50_000_000,
    parameter integer BAUD   = 115_200
)(
    input logic clk,rst,rx,
    output logic tx,
    input logic reg_addr,
    input logic [7:0] reg_wdata,
    input logic reg_write,reg_read_strobe,
    output logic [7:0] reg_rdata,
    output logic irq_event
);
    localparam integer CLKS_PER_BIT=CLK_HZ/BAUD;
    localparam integer COUNT_BITS=CLKS_PER_BIT>1?$clog2(CLKS_PER_BIT):1;
    typedef enum logic [1:0]{TX_IDLE,TX_START,TX_DATA,TX_STOP} tx_state_t;
    tx_state_t tx_state;
    logic [COUNT_BITS-1:0] tx_clk_cnt;
    logic [2:0] tx_bit_idx;
    logic [7:0] tx_shift;
    logic tx_overrun,tx_event;
    wire tx_ready=tx_state==TX_IDLE;
    wire write_data=reg_write&&!reg_addr;
    wire read_data=reg_read_strobe&&!reg_addr;
    wire read_status=reg_read_strobe&&reg_addr;
    always_ff @(posedge clk)begin
        if(rst)begin
            tx_state<=TX_IDLE;tx<=1;tx_clk_cnt<=0;tx_bit_idx<=0;tx_shift<=0;
            tx_overrun<=0;tx_event<=0;
        end else begin
            tx_event<=0;
            if(read_status)tx_overrun<=0;
            if(write_data&&!tx_ready)begin tx_overrun<=1;tx_event<=1;end
            case(tx_state)
                TX_IDLE:begin
                    tx<=1;
                    if(write_data)begin tx_shift<=reg_wdata;tx_clk_cnt<=COUNT_BITS'(CLKS_PER_BIT-1);tx_state<=TX_START;end
                end
                TX_START:begin
                    tx<=0;
                    if(tx_clk_cnt==0)begin tx_clk_cnt<=COUNT_BITS'(CLKS_PER_BIT-1);tx_bit_idx<=0;tx_state<=TX_DATA;end
                    else tx_clk_cnt<=tx_clk_cnt-1'b1;
                end
                TX_DATA:begin
                    tx<=tx_shift[tx_bit_idx];
                    if(tx_clk_cnt==0)begin
                        tx_clk_cnt<=COUNT_BITS'(CLKS_PER_BIT-1);
                        if(tx_bit_idx==7)tx_state<=TX_STOP;
                        else tx_bit_idx<=tx_bit_idx+3'd1;
                    end else tx_clk_cnt<=tx_clk_cnt-1'b1;
                end
                TX_STOP:begin
                    tx<=1;
                    if(tx_clk_cnt==0)begin tx_state<=TX_IDLE;tx_event<=1;end
                    else tx_clk_cnt<=tx_clk_cnt-1'b1;
                end
                default:begin tx_state<=TX_IDLE;tx<=1;end
            endcase
        end
    end
    // Reuse the already verified generic 8N1 receiver (MIDI is its first
    // client). One-byte mailbox; retirement consumes data, error flags are
    // sticky until retired status read. New error/byte wins simultaneous read.
    wire [7:0] rx_data;
    wire rx_available,rx_framing,rx_overrun,rx_event;
    atlas_midi_rx #(.CLOCKS_PER_BIT(CLKS_PER_BIT)) receiver(.clk(clk),.rst(rst),.rx(rx),
        .data_read(read_data),.status_read(read_status),.data(rx_data),.ready(rx_available),
        .framing_error(rx_framing),.overrun(rx_overrun),.event_pulse(rx_event));
    assign reg_rdata=reg_addr?{3'b0,tx_overrun,rx_overrun,rx_framing,rx_available,tx_ready}:rx_data;
    // Interrupt coalesces arrivals/errors and TX completion in a cycle;
    // software checks status bits and consumes/acks pending sources.
    assign irq_event=!rst&&(rx_event||tx_event);
endmodule
