// Test fixture only. Do not include in Quartus sources: the board needs
// generated Altera PLL IP with actual reference/output frequency reports.
`timescale 1ns/1ps
module atlas_audio_pll(input wire refclk,rst,output reg outclk_0=0,locked=0);
    integer edges=0;
    always @(posedge refclk or posedge rst)begin
        if(rst)begin locked<=0;edges<=0;end
        else if(!locked)begin
            if(edges==7)locked<=1;
            else edges<=edges+1;
        end
    end
    always #40.69 begin if(rst)outclk_0=0;else outclk_0=~outclk_0;end
endmodule
