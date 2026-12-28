// Pixel-domain combinatorial sprite selection from a frame-stable
// tile/descriptor cache. 16 x 16x16 8bpp tiles, word cache read index
// per sprite; words supply high byte then low byte. Validity is tagged
// by frame and exact raster coordinate; no stale/monochrome overlay.
// Cache/Pipeline ownership and board memory mapping follow separately.
module atlas_sprite_compositor #(parameter integer WIDE_720=0, NATIVE_854=0, X_BITS=9+(WIDE_720||NATIVE_854), Y_BITS=8+(WIDE_720||NATIVE_854)) (
    input logic enabled,color_mode,background_opaque,
    input logic [9:0] hcount,vcount,
    input logic [15:0] frame_id,cache_frame,present,
    input logic [16*X_BITS-1:0] sprite_xs,
    input logic [16*Y_BITS-1:0] sprite_ys,
    input logic [16*8-1:0] sprite_keys,
    input logic [16*4-1:0] sprite_flags,
    output wire [16*7-1:0] tile_index,
    input wire [16*16-1:0] tile_words,
    output logic valid,
    output logic [7:0] pixel,
    output logic [15:0] sprite_frame,
    output logic [9:0] pixel_x,pixel_y
);
    wire inside_image=NATIVE_854?(hcount<854&&vcount<480):(WIDE_720?(hcount<720&&vcount<480):(hcount>=64&&hcount<576&&vcount>=112&&vcount<368));
    wire frame_ok=enabled&&color_mode&&inside_image&&frame_id==cache_frame;
    wire [9:0] img_x=hcount-((WIDE_720||NATIVE_854)?10'd0:10'd64);
    wire [9:0] img_y=vcount-((WIDE_720||NATIVE_854)?10'd0:10'd112);
    wire [15:0] candidate;
    wire [7:0] colors[0:15];
    genvar g;
    generate for(g=0;g<16;g=g+1)begin: spr
        wire [9:0] x=10'(sprite_xs[g*X_BITS+:X_BITS]);
        wire [9:0] y=10'(sprite_ys[g*Y_BITS+:Y_BITS]);
        wire [3:0] flags=sprite_flags[g*4+:4];
        wire [9:0] dx=img_x-x,dy=img_y-y;
        wire visible=frame_ok&&present[g]&&flags[0]&&img_x>=x&&img_y>=y&&dx<16&&dy<16;
        wire [3:0] tx=flags[1] ? 4'd15-dx[3:0] : dx[3:0];
        wire [3:0] ty=flags[2] ? 4'd15-dy[3:0] : dy[3:0];
        assign tile_index[g*7+:7]=visible ? {ty,tx[3:1]} : 7'd0;
        wire [15:0] word=tile_words[g*16+:16];
        assign colors[g]=tx[0] ? word[7:0] : word[15:8];
        assign candidate[g]=visible&&(colors[g]!=sprite_keys[g*8+:8])&&!(flags[3]&&background_opaque);
    end endgenerate
    integer j;
    always_comb begin
        valid=0;pixel=0;sprite_frame=cache_frame;pixel_x=hcount;pixel_y=vcount;
        for(j=0;j<16;j=j+1)if(!valid&&candidate[j])begin valid=1;pixel=colors[j];end
    end
endmodule
