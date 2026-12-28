// Simulation-only: behavioral 74.25 MHz clock and controllable lock loss.
// Not a Quartus synthesis source or a substitute for real IP.
`timescale 1ns/1ps
module atlas_text_pixel_pll(input wire refclk,rst,output reg outclk_0=0,output wire locked);
 reg [3:0] startup=0;
 reg sim_force_unlock=0;
 always #6.734006734 outclk_0=~outclk_0;
 always @(posedge refclk or posedge rst)if(rst)startup<=0;else if(!startup[3])startup<=startup+1'b1;
 assign locked=startup[3]&&!rst&&!sim_force_unlock;
endmodule
