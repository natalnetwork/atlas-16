// Native text-grid coordinate generator: 1280x720, 106x34 cells.
// No resampling, division or multiplication in the raster critical path.
// Independent of font shape, text RAM, and current qualified board top.
// Coordinates and cell address describe the pre-edge raster position;
// sync and DE are registered on that edge like the existing mapper.
module atlas_720_cell_coords(
    input logic pixel_clk,pixel_rst,
    output logic [10:0] hcount,
    output logic [9:0] vcount,
    output logic frame_start,in_grid,hsync,vsync,de,
    output logic [3:0] glyph_x,
    output logic [4:0] glyph_y,
    output logic [11:0] cell_addr
);
    logic [6:0] column;
    logic [11:0] row_base;
    wire line_end=hcount==11'd1649;
    wire active=hcount<11'd1280&&vcount<10'd720;
    // 4 pixels at each horizontal edge; 3 at each vertical edge.
    wire x_inside=hcount>=11'd4&&hcount<11'd1276;
    wire y_inside=vcount>=10'd3&&vcount<10'd717;
    assign frame_start=!pixel_rst&&hcount==0&&vcount==10'd720;
    assign in_grid=!pixel_rst&&x_inside&&y_inside;
    assign cell_addr=in_grid?row_base+{5'd0,column}:12'd0;

    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin
            hcount<=0;vcount<=10'd720;
            column<=0;row_base<=0;glyph_x<=0;glyph_y<=0;
            hsync<=0;vsync<=0;de<=0;
        end else begin
            hcount<=line_end?11'd0:hcount+1'b1;
            if(line_end)vcount<=vcount==10'd749 ? 10'd0:vcount+1'b1;
            hsync<=hcount>=11'd1390&&hcount<11'd1430;
            vsync<=vcount>=10'd725&&vcount<10'd730;
            de<=active;
            // Each active cell is 12 real pixels. The increment after
            // the last pixel is discarded in the right border.
            if(!x_inside)begin glyph_x<=0;column<=0;end
            else if(glyph_x==4'd11)begin glyph_x<=0;column<=column+1'b1;end
            else glyph_x<=glyph_x+1'b1;
            // At the last pixel of a physical line, prepare the next
            // glyph row. Each 21 physical lines advances 106 cells.
            if(line_end)begin
                if(vcount<10'd3||vcount>=10'd716)begin
                    row_base<=0;glyph_y<=0;
                end else if(glyph_y==5'd20)begin
                    row_base<=row_base+12'd106;glyph_y<=0;
                end else glyph_y<=glyph_y+1'b1;
            end
        end
    end
endmodule
