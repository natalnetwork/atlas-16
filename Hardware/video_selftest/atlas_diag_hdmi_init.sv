// FPGA-only diagnostic HDMI register writer, targeting the existing
// DE10-Nano ADV7513 configuration in Hardware/I2C_HDMI_Config.v.
// Register/value pairs from that board-specific configuration; independent
// open-drain write-only I2C sequencer, ACK and released-SCL wait/timeout.
// This is not a physical HDMI/SI/timing signoff. No HPS access.
module atlas_diag_hdmi_init #(
    parameter integer HALF_PERIOD=250, // 50 MHz -> 5 us phase advance
    parameter integer WAIT_TICKS=4000,
    parameter WIDE_720=0, // video-only 480p 4:3 profile
    parameter AUDIO_PROFILE=0, // opt-in stereo LPCM profile, separate audio diagnostic
    parameter HD_720P=0 // 1280x720p60; combines with AUDIO_PROFILE
)(
    input logic clk,rst,
    input logic scl_in,sda_in,
    output logic scl_low,sda_low,
    output logic ready,failed
);
    typedef enum logic [3:0] {START_WAIT,START_HOLD,BIT_LOW,BIT_RISE,BIT_HIGH,
        ACK_LOW,ACK_RISE,ACK_HIGH,STOP_LOW,STOP_RISE,STOP_RELEASE,DONE,FAIL} state_t;
    state_t state;
    logic [15:0] divider,wait_ticks;
    logic [5:0] index;
    logic [1:0] byte_index;
    logic [2:0] bit_index;
    logic nack;
    (* async_reg = "true" *) logic [1:0] scl_sync,sda_sync;
    logic [15:0] regpair;
    logic [7:0] tx_byte;
    wire tick=divider==HALF_PERIOD-1;
    wire [5:0] video_index=(HD_720P||AUDIO_PROFILE||WIDE_720) ? index-6'd1 : index;
    wire [5:0] audio_index=HD_720P ? index-6'd3 : index;
    localparam [5:0] LAST_INDEX=(HD_720P&&AUDIO_PROFILE) ? 6'd49 : HD_720P ? 6'd36 : AUDIO_PROFILE ? 6'd46 : (WIDE_720 ? 6'd33 : 6'd30);
    always_comb begin
    case(video_index)
        6'd0: regpair=16'h9803;
        6'd1: regpair=16'h0100;
        6'd2: regpair=16'h0218;
        6'd3: regpair=16'h0300;
        6'd4: regpair=16'h1470;
        6'd5: regpair=16'h1520;
        6'd6: regpair=16'h1630;
        6'd7: regpair=16'h1846;
        6'd8: regpair=16'h4080;
        6'd9: regpair=16'h4110;
        6'd10: regpair=16'h49A8;
        6'd11: regpair=16'h5510;
        6'd12: regpair=HD_720P?16'h5628:(WIDE_720&&!AUDIO_PROFILE)?16'h5618:16'h5608;
        6'd13: regpair=16'h96F6;
        6'd14: regpair=16'h7307;
        6'd15: regpair=16'h761F;
        6'd16: regpair=16'h9803;
        6'd17: regpair=16'h9902;
        6'd18: regpair=16'h9AE0;
        6'd19: regpair=16'h9C30;
        6'd20: regpair=16'h9D61;
        6'd21: regpair=16'hA2A4;
        6'd22: regpair=16'hA3A4;
        6'd23: regpair=16'hA504;
        6'd24: regpair=16'hAB40;
        6'd25: regpair=16'hAF16;
        6'd26: regpair=16'hBA60;
        6'd27: regpair=16'hD1FF;
        6'd28: regpair=16'hDE10;
        6'd29: regpair=16'hE460;
        6'd30: regpair=16'hFA7D;
        6'd31: regpair=16'h1700; // 4:3 input, passed sync/DE
        6'd32: regpair=16'h3b00; // auto VIC/pixel repetition
        default: regpair=16'h0000;
    endcase
    // ADV7513 Rev.B programming guide: register fields, tables 55,
    // 62, 65 and main register map. Preserve legacy video-only sequence
    // exactly unless audio is explicitly enabled. Silence packets first;
    // the board wrapper will release this writer only after clock lock.
    if(!HD_720P&&WIDE_720&&!AUDIO_PROFILE&&index==0)regpair=16'h4411; // silence audio before video config
    if(!HD_720P&&AUDIO_PROFILE&&index==0)regpair=16'h4411; // audio/NCTS off; AVI on
    // Reuse the stereo sequence after the HD-specific timing fields.
    // The 3 extra HD fields are 0x17, 0x3B, 0x57; no interim packet enable.
    if(AUDIO_PROFILE)case(audio_index)
        6'd32: regpair=16'h0A01; // automatic CTS, I2S, 256fs MCLK
        6'd33: regpair=16'h0B2E; // external MCLK, rising sample, fixed bits
        6'd34: regpair=16'h0C84; // configured fs, I2S0 only, standard I2S
        6'd35: regpair=16'h0E01; // stereo channel mapping L0/R1
        6'd36: regpair=16'h1220; // linear PCM, consumer, no pre-emphasis
        6'd37: regpair=16'h1300; // category default
        6'd38: regpair=16'h1402; // 16-bit word length, source number 0
        6'd39: regpair=16'h4AA0; // checksum automatic, hold InfoFrame
        6'd40: regpair=16'h7301; // 2 channels, coding from stream
        6'd41: regpair=16'h7400;
        6'd42: regpair=16'h7500;
        6'd43: regpair=16'h7600; // stereo speaker allocation
        6'd44: regpair=16'h7700;
        6'd45: regpair=16'h4A80; // publish updated InfoFrame
        6'd46: regpair=16'h4479; // enable audio/NCTS/AVI/audio InfoFrame
        default: ;
    endcase
    // HD profile: suppress AVI/audio packets while programming,
    // pass external HS/VS/DE, 16:9 / RGB full range, auto VIC/repetition.
    // 0x3B[7] is reserved at 1; 0x4A[7] enables automatic checksum.
    // Programming Guide Rev B sections 4.3.2/4.3.4/4.3.8.1 and main map.
    if(HD_720P)case(index)
        6'd0:regpair=16'h4401;
        6'd32:regpair=16'h1702;
        6'd33:regpair=16'h3B80;
        6'd34:regpair=16'h5708;
        6'd35:if(!AUDIO_PROFILE)regpair=16'h4A80;
        6'd36:if(!AUDIO_PROFILE)regpair=16'h4411;
        default:;
    endcase
    end
    always_comb case(byte_index)
        0: tx_byte=8'h72; // ADV7513 write address
        1: tx_byte=regpair[15:8];
        default: tx_byte=regpair[7:0];
    endcase
    always_comb begin
        scl_low=0; sda_low=0;
        if(!rst) case(state)
            START_HOLD: sda_low=1;
            BIT_LOW: begin scl_low=1; sda_low=!tx_byte[bit_index]; end
            BIT_RISE,BIT_HIGH: sda_low=!tx_byte[bit_index];
            ACK_LOW: scl_low=1;
            STOP_LOW: begin scl_low=1; sda_low=1; end
            STOP_RISE: sda_low=1;
            default: ;
        endcase
    end
    assign ready=!rst && state==DONE;
    assign failed=!rst && state==FAIL;
    always_ff @(posedge clk) begin
        if(rst) begin
            state<=START_WAIT; divider<=0; wait_ticks<=0; index<=0; byte_index<=0; bit_index<=7;
            nack<=0; scl_sync<=0; sda_sync<=0;
        end else begin
            scl_sync<={scl_sync[0],scl_in}; sda_sync<={sda_sync[0],sda_in};
            divider<=tick?16'b0:divider+1'b1;
            if(tick) case(state)
                START_WAIT: if(scl_sync[1] && sda_sync[1]) begin
                    state<=START_HOLD; wait_ticks<=0; byte_index<=0; bit_index<=7;
                end else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                else wait_ticks<=wait_ticks+1'b1;
                START_HOLD: state<=BIT_LOW;
                BIT_LOW: begin state<=BIT_RISE; wait_ticks<=0; end
                BIT_RISE: if(scl_sync[1]) begin state<=BIT_HIGH; wait_ticks<=0; end
                    else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                    else wait_ticks<=wait_ticks+1'b1;
                BIT_HIGH: if(bit_index==0) state<=ACK_LOW;
                    else begin bit_index<=bit_index-1'b1; state<=BIT_LOW; end
                ACK_LOW: begin state<=ACK_RISE; wait_ticks<=0; end
                ACK_RISE: if(scl_sync[1]) begin state<=ACK_HIGH; wait_ticks<=0; end
                    else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                    else wait_ticks<=wait_ticks+1'b1;
                ACK_HIGH: if(sda_sync[1]) begin nack<=1; state<=STOP_LOW; end
                    else if(byte_index==2) state<=STOP_LOW;
                    else begin byte_index<=byte_index+1'b1; bit_index<=7; state<=BIT_LOW; end
                STOP_LOW: begin state<=STOP_RISE; wait_ticks<=0; end
                STOP_RISE: if(scl_sync[1]) begin state<=STOP_RELEASE; wait_ticks<=0; end
                    else if(wait_ticks==WAIT_TICKS-1) state<=FAIL;
                    else wait_ticks<=wait_ticks+1'b1;
                STOP_RELEASE: if(nack) state<=FAIL;
                    else if(index==LAST_INDEX) state<=DONE;
                    else begin index<=index+1'b1; state<=START_WAIT; end
                DONE,FAIL: ;
                default: state<=FAIL;
            endcase
        end
    end
endmodule
