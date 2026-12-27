// Simulation-only port fixture, NOT a Cyclone V PLL implementation.
// Never include this in a Quartus project or physical package.
`timescale 1ns/1ps
module atlas_pixel_pll(input wire refclk,rst,output wire outclk_0,output wire locked);
    reg osc=0;
    reg [3:0] ref_seen=0;
    always #18.5185 osc=~osc;
    always @(posedge refclk or posedge rst)
        if(rst)ref_seen<=0;
        else ref_seen<={ref_seen[2:0],1'b1};
    assign locked=ref_seen[3];
    assign outclk_0=rst?1'b0:osc;
endmodule
