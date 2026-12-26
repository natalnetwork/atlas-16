// Separate DE10-Nano AV diagnostic, not the user-tested HF3 project.
// Generated Altera PLL atlas_audio_pll (50 MHz -> nominal 12.288 MHz)
// must be included in the real Quartus project. No fake PLL in synthesis.
// No HPS/SDRAM port. One I2C owner for the shared ADV7513 video/audio setup.
module atlas_av_diag_top #(
    parameter integer I2C_HALF=250,
    parameter integer I2C_WAIT=4000
)(
    input wire CLOCK_50,
    input wire [0:0] KEY,
    input wire [3:0] SW,
    output wire [5:0] LED,
    output wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,
    output wire [23:0] HDMI_TX_D,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA,
    output wire HDMI_MCLK,HDMI_SCLK,HDMI_LRCLK,HDMI_I2S0
);
    wire board_rst=~KEY[0];
    (* async_reg = "true" *) logic [3:0] sw_stage1=0,sw_stage2=0;
    (* async_reg = "true" *) logic [2:0] reset_pipe=3'b111;
    logic [2:0] options=0;
    always_ff @(posedge CLOCK_50) begin
        sw_stage1<=SW;sw_stage2<=sw_stage1;
        if(!board_rst && reset_pipe==3'b100) options<=sw_stage2[2:0];
    end
    always_ff @(posedge CLOCK_50 or posedge board_rst)
        if(board_rst)reset_pipe<=3'b111;
        else reset_pipe<={reset_pipe[1:0],1'b0};
    wire sys_rst=board_rst || (|reset_pipe);
    wire pix_clk,pix_rst;
    atlas_video_clock #(.PHASE_SHIFT_10NS(1)) clkgen(.clk_50mhz(CLOCK_50),.board_rst(sys_rst),.clk_25mhz(pix_clk),.pixel_rst(pix_rst));
    assign HDMI_TX_CLK=~pix_clk;
    wire [15:0] frame_id;
    wire good,sticky_miss,sticky_error,competitor0_seen,competitor1_seen;
    atlas_video_diag_core video(.sys_clk(CLOCK_50),.sys_rst(sys_rst),.pixel_clk(pix_clk),.pixel_rst(pix_rst),
        .mode_color(!options[0]),.stress_enable(options[1]),.slow_enable(options[2]),
        .hs(HDMI_TX_HS),.vs(HDMI_TX_VS),.de(HDMI_TX_DE),.rgb(HDMI_TX_D),.frame_id(frame_id),
        .hcount(),.vcount(),.pixel_miss(),.last_frame_good(good),.sticky_miss(sticky_miss),.sticky_error(sticky_error),
        .competitor0_seen(competitor0_seen),.competitor1_seen(competitor1_seen));
    // Real generated IP is deliberately not substituted by a divider.
    wire audio_mclk,pll_locked;
    atlas_audio_pll audio_pll(.refclk(CLOCK_50),.rst(sys_rst),.outclk_0(audio_mclk),.locked(pll_locked));
    wire scl_low,sda_low,ready,cfg_ready,clock_ready,audio_fault;
    assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;
    assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
    // SW3 is LIVE, two-flop synchronized; down mutes low-level test tones.
    // SW0..2 are frame/board options sampled on reset.
    atlas_audio_diag_core #(.I2C_HALF(I2C_HALF),.I2C_WAIT(I2C_WAIT)) audio(
        .sys_clk(CLOCK_50),.board_rst(sys_rst),.pll_mclk(audio_mclk),.pll_locked(pll_locked),.tone_enable(sw_stage2[3]),
        .scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),.scl_low(scl_low),.sda_low(sda_low),
        .hdmi_mclk(HDMI_MCLK),.hdmi_sclk(HDMI_SCLK),.hdmi_lrclk(HDMI_LRCLK),.hdmi_i2s0(HDMI_I2S0),
        .ready(ready),.config_ready(cfg_ready),.clock_ready(clock_ready),.fault_sticky(audio_fault));
    assign LED[0]=frame_id[4];
    assign LED[1]=good;
    assign LED[2]=sticky_miss;
    assign LED[3]=sticky_error||audio_fault;
    assign LED[4]=clock_ready;
    assign LED[5]=cfg_ready;
endmodule
