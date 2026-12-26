// Development pixel clock: 50 MHz / 2. No PLL or HDMI timing claim.
// Cyclone V FPGA register configuration initialization must be verified in Quartus.
// Keep the divider running through reset: VGA has synchronous pixel-domain reset.
module atlas_video_clock (
    input  logic clk_50mhz,
    input  logic board_rst,
    output logic clk_25mhz,
    output logic pixel_rst
);
    logic clk_div = 1'b0;
    always_ff @(posedge clk_50mhz) clk_div <= ~clk_div;
    assign clk_25mhz = clk_div;

    // Assert immediately, release only after two pixel edges. Configuration
    // startup supplies the same two reset edges even without a key press.
    (* async_reg = "true" *) logic [1:0] reset_pipe = 2'b11;
    always_ff @(posedge clk_div or posedge board_rst) begin
        if (board_rst) reset_pipe <= 2'b11;
        else           reset_pipe <= {reset_pipe[0], 1'b0};
    end
    assign pixel_rst = reset_pipe[1];
endmodule
