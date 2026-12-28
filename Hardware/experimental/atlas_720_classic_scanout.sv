// Fixed CEA 720p output for Classic Hack screen, centered at exact 2x.
// Original 512x256, LSB-left screen word layout; the 128x104 margins
// and two-cycle output stages do not change CPU memory/ISA semantics.
// Input screen RAM has synchronous pixel-clock read. No DDR dependency.
module atlas_720_classic_scanout(
    input logic pixel_clk,pixel_rst,
    output logic [12:0] fb_rd_addr,
    input logic [15:0] fb_rd_data,
    output logic [10:0] hcount,
    output logic [9:0] vcount,
    output logic hs,vs,de,
    output logic [23:0] rgb
);
    wire in_image=hcount>=11'd128&&hcount<11'd1152&&vcount>=10'd104&&vcount<10'd616;
    wire [10:0] relative_x=hcount-11'd128;
    wire [9:0] relative_y=vcount-10'd104;
    wire [8:0] sx=relative_x[9:1];
    wire [7:0] sy=relative_y[8:1];
    assign fb_rd_addr=(!pixel_rst&&in_image)?{sy,sx[8:4]}:13'd0;
    logic in0,pixel1;
    logic [3:0] bit0;
    logic hs0,vs0,de0,hs1,vs1,de1;
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin
            hcount<=0;vcount<=10'd720;
            in0<=0;bit0<=0;pixel1<=0;hs0<=0;vs0<=0;de0<=0;hs1<=0;vs1<=0;de1<=0;
            hs<=0;vs<=0;de<=0;rgb<=0;
        end else begin
            if(hcount==11'd1649)begin
                hcount<=0;
                vcount<=vcount==10'd749 ? 10'd0:vcount+1'b1;
            end else hcount<=hcount+1'b1;
            in0<=in_image;bit0<=sx[3:0];
            pixel1<=in0&&fb_rd_data[bit0];
            hs0<=hcount>=11'd1390&&hcount<11'd1430;
            vs0<=vcount>=10'd725&&vcount<10'd730;
            de0<=hcount<11'd1280&&vcount<10'd720;
            hs1<=hs0;vs1<=vs0;de1<=de0;
            hs<=hs1;vs<=vs1;de<=de1;rgb<={24{pixel1}};
        end
    end
endmodule
