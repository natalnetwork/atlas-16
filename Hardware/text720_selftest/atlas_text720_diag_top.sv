// Fit-only DE10-Nano diagnostic: exactly one physical pixel clock,
// no HPS/SDRAM/audio and no mode switching. External vendor PLL required.
module atlas_text720_diag_top #(
    parameter integer I2C_HALF_PERIOD=250,I2C_WAIT_TICKS=4000
)(
    input wire CLOCK_50,KEY0,
    output wire [5:0] LED,
    output wire HDMI_TX_CLK,
    output logic HDMI_TX_HS=0,HDMI_TX_VS=0,HDMI_TX_DE=0,
    output logic [23:0] HDMI_TX_D=0,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA
);
    wire board_rst=!KEY0;
    wire pix_clk,pll_locked;
    atlas_text_pixel_pll pll(.refclk(CLOCK_50),.rst(board_rst),.outclk_0(pix_clk),.locked(pll_locked));
    // Capture even a short loss of lock. Release only after four
    // uninterrupted system edges; then independently qualify pixel reset.
    wire invalid=board_rst||!pll_locked;
    (* async_reg = "true" *) logic [3:0] sys_qualified=4'b0;
    always_ff @(posedge CLOCK_50 or posedge invalid)
        if(invalid)sys_qualified<=0;
        else sys_qualified<={sys_qualified[2:0],1'b1};
    wire sys_rst=!sys_qualified[3];
    (* async_reg = "true" *) logic [1:0] pixel_reset_pipe=2'b11;
    always_ff @(posedge pix_clk or posedge sys_rst)
        if(sys_rst)pixel_reset_pipe<=2'b11;
        else pixel_reset_pipe<={pixel_reset_pipe[0],1'b0};
    wire pixel_rst=pixel_reset_pipe[1];

    // Do not gate or mux a clock in fabric. During a loss of lock the
    // timing is invalid; RGB and sync/DE are blanked by the pixel reset.
    assign HDMI_TX_CLK=~pix_clk;
    wire ready,failed,scl_low,sda_low,front_valid,done,native_failed;
    assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;
    assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
    atlas_diag_hdmi_init #(.HALF_PERIOD(I2C_HALF_PERIOD),.WAIT_TICKS(I2C_WAIT_TICKS),.HD_720P(1)) hdmi(
        .clk(CLOCK_50),.rst(sys_rst),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
        .scl_low(scl_low),.sda_low(sda_low),.ready(ready),.failed(failed));
    wire hs,vs,de;wire [23:0] rgb;
    atlas_text720_diag_core core(.sys_clk(CLOCK_50),.sys_rst(sys_rst),.pixel_clk(pix_clk),.pixel_rst(pixel_rst),
        .hs(hs),.vs(vs),.de(de),.rgb(rgb),.hcount(),.vcount(),.front_valid(front_valid),.done(done),.failed(native_failed));
    // The transmitter needs stable input sync/DE for automatic VIC
    // detection before I2C completes; blank only RGB until ready crosses.
    (* async_reg = "true" *) logic [1:0] hdmi_ready_sync=0;
    always_ff @(posedge pix_clk or posedge pixel_rst)
        if(pixel_rst)hdmi_ready_sync<=0;
        else hdmi_ready_sync<={hdmi_ready_sync[0],ready};
    // Register the entire bus together: the external half-cycle now
    // starts at the output FF, not after a fabric gate. Asynchronous
    // assertion retains immediate blanking on lock loss; release is
    // synchronized by pixel_reset_pipe. HS/VS/DE continue before I2C
    // ready so the transmitter can detect the timing.
    always_ff @(posedge pix_clk or posedge pixel_rst) begin
        if(pixel_rst)begin
            HDMI_TX_HS<=0;HDMI_TX_VS<=0;HDMI_TX_DE<=0;HDMI_TX_D<=0;
        end else begin
            HDMI_TX_HS<=hs;HDMI_TX_VS<=vs;HDMI_TX_DE<=de;
            HDMI_TX_D<=hdmi_ready_sync[1]?rgb:24'd0;
        end
    end

    (* async_reg = "true" *) logic [1:0] front_valid_sync=0;
    logic [24:0] heartbeat;
    always_ff @(posedge CLOCK_50)
        if(sys_rst)begin heartbeat<=0;front_valid_sync<=0;end
        else begin heartbeat<=heartbeat+1'b1;front_valid_sync<={front_valid_sync[0],front_valid};end
    assign LED[0]=!sys_rst&&heartbeat[24];
    assign LED[1]=!sys_rst;
    assign LED[2]=!sys_rst&&ready;
    assign LED[3]=!sys_rst&&(failed||native_failed);
    assign LED[4]=!sys_rst&&front_valid_sync[1];
    assign LED[5]=!sys_rst&&done;
endmodule
