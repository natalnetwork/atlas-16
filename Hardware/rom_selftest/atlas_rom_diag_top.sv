// Separate DE10-Nano cold ROM diagnostic image. No HPS/SDRAM/GPIO ports.
// KEY0 reset, KEY1 sends a genuine shell command; SW0 selects HELP/VERSION.
module atlas_rom_diag_top #(parameter integer DEBOUNCE_CYCLES=500000)(
    input wire CLOCK_50,
    input wire [1:0] KEY,
    input wire [0:0] SW,
    output wire [5:0] LED,
    output wire HDMI_TX_CLK,HDMI_TX_HS,HDMI_TX_VS,HDMI_TX_DE,
    output wire [23:0] HDMI_TX_D,
    inout wire HDMI_I2C_SCL,HDMI_I2C_SDA
);
    wire board_rst=~KEY[0];
    (* async_reg = "true" *) logic [2:0] reset_pipe=3'b111;
    always_ff @(posedge CLOCK_50 or posedge board_rst)
        if(board_rst)reset_pipe<=3'b111;else reset_pipe<={reset_pipe[1:0],1'b0};
    wire sys_rst=board_rst||(|reset_pipe);
    wire pix_clk,pix_rst;
    atlas_video_clock #(.PHASE_SHIFT_10NS(1)) clkgen(.clk_50mhz(CLOCK_50),.board_rst(sys_rst),.clk_25mhz(pix_clk),.pixel_rst(pix_rst));
    assign HDMI_TX_CLK=~pix_clk;
    (* async_reg = "true" *) logic [1:0] key_sync=2'b11,sw_sync=2'b00;
    localparam DB_BITS=DEBOUNCE_CYCLES>1?$clog2(DEBOUNCE_CYCLES):1;
    logic [DB_BITS-1:0] db_counter;
    logic stable_pressed,demo_press;
    wire pressed=~key_sync[1];
    always_ff @(posedge CLOCK_50)begin
        key_sync<={key_sync[0],KEY[1]};sw_sync<={sw_sync[0],SW[0]};
        if(sys_rst)begin db_counter<=0;stable_pressed<=0;demo_press<=0;end
        else begin
            demo_press<=0;
            if(pressed==stable_pressed)db_counter<=0;
            else if(db_counter==DB_BITS'(DEBOUNCE_CYCLES-1))begin
                db_counter<=0;stable_pressed<=pressed;demo_press<=pressed; // rising press only
            end else db_counter<=db_counter+1'b1;
        end
    end
    wire ready,failed,scl_low,sda_low;
    assign HDMI_I2C_SCL=scl_low?1'b0:1'bz;
    assign HDMI_I2C_SDA=sda_low?1'b0:1'bz;
    atlas_diag_hdmi_init hdmi(.clk(CLOCK_50),.rst(sys_rst),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
        .scl_low(scl_low),.sda_low(sda_low),.ready(ready),.failed(failed));
    wire boot_ready,shell_ready,boot_fail,demo_busy,demo_done;
    atlas_rom_diag_core core(.sys_clk(CLOCK_50),.sys_rst(sys_rst),.pixel_clk(pix_clk),.pixel_rst(pix_rst),
        .demo_press(demo_press),.demo_select(sw_sync[1]),.boot_ready(boot_ready),.shell_ready(shell_ready),
        .boot_fail(boot_fail),.demo_busy(demo_busy),.demo_done(demo_done),.hs(HDMI_TX_HS),.vs(HDMI_TX_VS),.de(HDMI_TX_DE),
        .rgb(HDMI_TX_D),.hcount(),.vcount());
    logic [24:0] heartbeat;
    always_ff @(posedge CLOCK_50)if(sys_rst)heartbeat<=0;else heartbeat<=heartbeat+1'b1;
    assign LED[0]=heartbeat[24];
    assign LED[1]=boot_ready;
    assign LED[2]=shell_ready;
    assign LED[3]=boot_fail|failed;
    assign LED[4]=demo_done;
    assign LED[5]=ready;
endmodule
