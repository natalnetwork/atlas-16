// Standalone DE10-Nano color video diagnostic. NO HPS or external SDRAM
// connections. Select options with stable DIP switches before KEY[0] reset.
// Pins are listed in DE10-Nano User Manual (2023-08-09) Tables 3-5..8, 3-13.
// No bitstream/hardware/timing approval implied by RTL.
module atlas_video_diag_top (
    input wire CLOCK_50,
    input wire [0:0] KEY,
    input wire [2:0] SW,
    output wire [5:0] LED,
    output wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,
    output wire [23:0] HDMI_TX_D,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA
);
    wire board_rst=~KEY[0];
    (* async_reg = "true" *) logic [2:0] sw_stage1=0,sw_stage2=0;
    (* async_reg = "true" *) logic [2:0] reset_pipe=3'b111;
    logic [2:0] options=0;
    always_ff @(posedge CLOCK_50) begin
        sw_stage1<=SW; sw_stage2<=sw_stage1;
        if(!board_rst && reset_pipe==3'b100) options<=sw_stage2;
    end
    always_ff @(posedge CLOCK_50 or posedge board_rst)
        if(board_rst) reset_pipe<=3'b111;
        else reset_pipe<={reset_pipe[1:0],1'b0};
    wire sys_rst=board_rst || (|reset_pipe);
    wire pix_clk,pix_rst;
    atlas_video_clock #(.PHASE_SHIFT_10NS(1)) clkgen(.clk_50mhz(CLOCK_50),.board_rst(sys_rst),.clk_25mhz(pix_clk),.pixel_rst(pix_rst));
    // Drive RGB on rising pixel clock, forward inverted clock as Stage A
    // reference does; actual ADV7513 output timing remains a board gate.
    assign HDMI_TX_CLK=~pix_clk;
    wire ready,failed,scl_low,sda_low;
    assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;
    assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
    atlas_diag_hdmi_init hdmi(.clk(CLOCK_50),.rst(sys_rst),
        .scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),.scl_low(scl_low),.sda_low(sda_low),
        .ready(ready),.failed(failed));
    wire [15:0] frame_id;
    wire good,sticky_miss,sticky_error,competitor0_seen,competitor1_seen;
    atlas_video_diag_core core(.sys_clk(CLOCK_50),.sys_rst(sys_rst),.pixel_clk(pix_clk),.pixel_rst(pix_rst),
        .mode_color(!options[0]),.stress_enable(options[1]),.slow_enable(options[2]),
        .hs(HDMI_TX_HS),.vs(HDMI_TX_VS),.de(HDMI_TX_DE),.rgb(HDMI_TX_D),.frame_id(frame_id),
        .hcount(),.vcount(),.pixel_miss(),.last_frame_good(good),.sticky_miss(sticky_miss),
        .sticky_error(sticky_error),.competitor0_seen(competitor0_seen),.competitor1_seen(competitor1_seen));
    assign LED[0]=frame_id[4]; // visible heartbeat ~1.86Hz
    assign LED[1]=good; // most recent completed raster had no miss
    assign LED[2]=sticky_miss;
    assign LED[3]=sticky_error|failed;
    assign LED[4]=competitor0_seen&&competitor1_seen;
    assign LED[5]=ready;
endmodule
