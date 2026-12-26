// Separate audio-only transport diagnostic; no CPU, RAM or external GPIO.
// A real board wrapper must provide a generated 12.288 MHz PLL and the
// reviewed ADV7513 pins. Pure square-wave test signals (not music) use
// a low +/-2048 peak, about -24 dBFS, or digital silence. The real I2C owner
// configures the transmitter before nonzero data. Clock/config failures
// latch a manual-reset-required diagnostic mute; no automatic loud restart.
module atlas_audio_diag_core #(
    parameter integer LEFT_HALF=56818,  // nominal 440 Hz at 50 MHz
    parameter integer RIGHT_HALF=37879, // nominal 660 Hz at 50 MHz
    parameter integer I2C_HALF=250,
    parameter integer I2C_WAIT=4000
)(
    input logic sys_clk,board_rst,pll_mclk,pll_locked,tone_enable,
    input logic scl_in,sda_in,
    output logic scl_low,sda_low,hdmi_mclk,hdmi_sclk,hdmi_lrclk,hdmi_i2s0,
    output logic ready,config_ready,clock_ready,fault_sticky
);
    localparam LW=LEFT_HALF>1?$clog2(LEFT_HALF):1;
    localparam RW=RIGHT_HALF>1?$clog2(RIGHT_HALF):1;
    logic [LW-1:0] left_count;
    logic [RW-1:0] right_count;
    logic phase_l,phase_r;
    wire link_fault,config_failed;
    assign ready=!board_rst&&clock_ready&&config_ready&&!config_failed&&!fault_sticky;
    wire enabled=ready&&tone_enable;
    wire [15:0] mix_left=enabled?(phase_l?16'h0800:16'hf800):16'b0;
    wire [15:0] mix_right=enabled?(phase_r?16'h0800:16'hf800):16'b0;
    always_ff @(posedge sys_clk or posedge board_rst)begin
        if(board_rst)fault_sticky<=0;
        else if(link_fault||config_failed)fault_sticky<=1;
    end
    always_ff @(posedge sys_clk)begin
        if(board_rst||!enabled)begin left_count<=0;right_count<=0;phase_l<=0;phase_r<=0;end
        else begin
            if(left_count==LEFT_HALF-1)begin left_count<=0;phase_l<=~phase_l;end
            else left_count<=left_count+1'b1;
            if(right_count==RIGHT_HALF-1)begin right_count<=0;phase_r<=~phase_r;end
            else right_count<=right_count+1'b1;
        end
    end
    atlas_hdmi_audio_link link(.sys_clk(sys_clk),.board_rst(board_rst),.pll_mclk(pll_mclk),.pll_locked(pll_locked),
        .mix_left(mix_left),.mix_right(mix_right),.hdmi_mclk(hdmi_mclk),.hdmi_sclk(hdmi_sclk),.hdmi_lrclk(hdmi_lrclk),
        .hdmi_i2s0(hdmi_i2s0),.clock_ready(clock_ready),.fault_event(link_fault));
    atlas_diag_hdmi_init #(.HALF_PERIOD(I2C_HALF),.WAIT_TICKS(I2C_WAIT),.AUDIO_PROFILE(1)) cfg(
        .clk(sys_clk),.rst(board_rst||!clock_ready),.scl_in(scl_in),.sda_in(sda_in),.scl_low(scl_low),.sda_low(sda_low),
        .ready(config_ready),.failed(config_failed));
endmodule
