// Board-facing AV transport for the actual core signed PCM mix.
// External real 12.288MHz PLL required. One ADV7513 I2C owner for the
// reviewed video+audio register profile. No physical timing claim.
// Fail muted and emit a system-domain fault event only once per reset.
// This is an optional profile: existing video-only board flow unchanged.
module atlas_hdmi_av_transport #(
    parameter integer I2C_HALF=250,I2C_WAIT=4000, HD_720P=0
)(
    input logic sys_clk,board_rst,pll_mclk,pll_locked,audio_enable,video_ready,
    input logic [15:0] pcm_left,pcm_right,
    input logic scl_in,sda_in,
    output logic scl_low,sda_low,hdmi_mclk,hdmi_sclk,hdmi_lrclk,hdmi_i2s0,
    output logic ready,config_ready,clock_ready,fault_sticky,fault_event
);
    wire link_fault,config_failed;
    // Native AV waits for the qualified pixel PLL before programming.
    // Actual raster may start later (HPS capability/ROM boot).
    // Pixel relock reruns full config without restarting the audio PLL.
    wire config_rst=board_rst||!clock_ready||(HD_720P&&!video_ready);
    assign ready=!board_rst&&clock_ready&&config_ready&&!config_failed&&!fault_sticky;
    wire active=ready&&audio_enable;
    wire [15:0] mix_left=active?pcm_left:16'b0;
    wire [15:0] mix_right=active?pcm_right:16'b0;
    always_ff @(posedge sys_clk or posedge board_rst)begin
        if(board_rst)begin fault_sticky<=0;fault_event<=0;end
        else begin
            fault_event<=0;
            if((link_fault||config_failed)&&!fault_sticky)begin fault_sticky<=1;fault_event<=1;end
        end
    end
    atlas_hdmi_audio_link link(.sys_clk(sys_clk),.board_rst(board_rst),.pll_mclk(pll_mclk),.pll_locked(pll_locked),
        .mix_left(mix_left),.mix_right(mix_right),.hdmi_mclk(hdmi_mclk),.hdmi_sclk(hdmi_sclk),.hdmi_lrclk(hdmi_lrclk),
        .hdmi_i2s0(hdmi_i2s0),.clock_ready(clock_ready),.fault_event(link_fault));
    atlas_diag_hdmi_init #(.HALF_PERIOD(I2C_HALF),.WAIT_TICKS(I2C_WAIT),.AUDIO_PROFILE(1),.HD_720P(HD_720P)) cfg(
        .clk(sys_clk),.rst(config_rst),.scl_in(scl_in),.sda_in(sda_in),.scl_low(scl_low),.sda_low(sda_low),
        .ready(config_ready),.failed(config_failed));
endmodule
