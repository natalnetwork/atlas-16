// =============================================================================
// vga_controller.sv — Rasterpositionsgenauer Atlas-16 Scanout
// 640x480 aktiver Rasterbereich, 512x256 Bild zentriert, 800x525 total.
// 1bpp: Hack-Layout (Bit 0 links), zwei RGB332-Paletteinträge.
// 8bpp: zwei Pixel pro Wort, High-Byte links (Blitter/Sprite-Vertrag).
// Autor: Sebastian Schwiebert | Lizenz: MIT | SV IEEE 1800-2005
//
// This consumes already-buffered words in the PIXEL clock domain, not SDRAM
// acknowledgements. word_needed/word_addr describe the current pixel lookup;
// they are NOT DMA valid/ready signals. The buffer must supply the matching
// address and frame tag by this pixel's edge, or the background is black.
// No pixel/raster stalls, no shifting after underrun. Frame inputs must be
// coherent and stable in this clock domain at frame_start; CDC/commit and
// prefetch are separate. Frame ID wraps; buffer ownership must invalidate old
// entries on reset/reuse, not retain stale words across wrap.
// =============================================================================
module vga_controller #(parameter integer WIDE_720=0) (
    input logic clk_25mhz,rst,
    input logic vga_mode,
    input logic [26:0] fb_base,
    input logic [7:0] palette_0,palette_1,

    output logic word_needed,
    output logic [25:0] word_addr,
    output logic [15:0] frame_id,
    output logic frame_start,active_mode,
    output logic [25:0] active_base,
    output logic config_error,underflow,pixel_miss,

    input logic word_valid,
    input logic [25:0] word_tag,
    input logic [15:0] word_frame,word_data,

    output logic hsync,vsync,de,
    output logic [7:0] r,g,b,
    output logic [9:0] hcount,vcount,
    output logic background_opaque,

    input logic [7:0] sprite_pixel,
    input logic sprite_valid,
    input logic [15:0] sprite_frame,
    input logic [9:0] sprite_x,sprite_y
);
    logic [9:0] h_cnt,v_cnt;
    logic [9:0] x_relative,y_relative;
    logic [9:0] img_x;
    logic [7:0] img_y;
    logic [25:0] wide_line_base;
    logic inside_image,pixel_active,word_hit,sprite_hit;
    logic [15:0] word_offset;
    logic [27:0] input_last;
    logic [7:0] active_palette_0,active_palette_1,pixel_color,base_color;

    assign hcount=h_cnt;
    assign vcount=v_cnt;
    // Wide frame begins at vertical blank, giving line 0 and sprites
    // a full blanking interval before the very first visible pixel.
    localparam integer H_TOTAL=WIDE_720?858:800;
    wire [9:0] image_x=WIDE_720?(active_mode?10'd0:10'd104):10'd64;
    wire [9:0] image_y=WIDE_720&&active_mode?10'd0:10'd112;
    wire [9:0] image_width=WIDE_720&&active_mode?10'd720:10'd512;
    wire [9:0] image_height=WIDE_720&&active_mode?10'd480:10'd256;
    assign frame_start=!rst && h_cnt==0 && v_cnt==(WIDE_720?480:0);
    assign input_last={1'b0,fb_base}+(vga_mode?(WIDE_720?28'd172799:28'd65535):28'd8191);
    assign pixel_active=h_cnt<(WIDE_720?720:640) && v_cnt<480;
    assign inside_image=h_cnt>=image_x && h_cnt<image_x+image_width && v_cnt>=image_y && v_cnt<image_y+image_height;
    assign x_relative=h_cnt-image_x;
    assign y_relative=v_cnt-image_y;
    assign img_x=x_relative;
    assign img_y=y_relative[7:0];
    // Exact position addresses, independent of successful/failed preceding
    // lookups. Entire frame checked before truncating to 26-bit word port.
    assign word_offset=active_mode?{img_y,img_x[8:1]}:{3'b0,img_y,img_x[8:4]};
    assign word_needed=!rst && inside_image && !config_error;
    wire [25:0] wide_addr=wide_line_base+(active_mode?{17'b0,img_x[9:1]}:{20'b0,img_x[9:4]});
    assign word_addr=word_needed?(WIDE_720?wide_addr:active_base+{10'b0,word_offset}):26'b0;
    assign word_hit=word_needed && word_valid && word_frame==frame_id && word_tag==word_addr;
    assign sprite_hit=word_needed && sprite_valid && sprite_frame==frame_id &&
                      sprite_x==h_cnt && sprite_y==v_cnt;
    // Opacity depends ONLY on the tagged background, not on the
    // sprite result; avoid a combinational loop through compositing.
    assign base_color=!word_hit ? 8'h00 : active_mode ?
        (img_x[0]?word_data[7:0]:word_data[15:8]) :
        (word_data[img_x[3:0]]?active_palette_1:active_palette_0);
    assign background_opaque=word_hit && base_color!=8'h00;
    assign pixel_color=sprite_hit?sprite_pixel:base_color;

    always_ff @(posedge clk_25mhz) begin
        if(rst) begin
            h_cnt<=0; v_cnt<=WIDE_720?10'd480:10'd0; hsync<=1; vsync<=1; de<=0;
            r<=0; g<=0; b<=0;
            frame_id<=0; active_mode<=0; active_base<=0; wide_line_base<=0;
            active_palette_0<=0; active_palette_1<=8'hff;
            config_error<=0; underflow<=0; pixel_miss<=0;
        end else begin
            if(h_cnt==H_TOTAL-1) begin
                h_cnt<=0;
                v_cnt<=v_cnt==524?10'd0:v_cnt+1'b1;
                if(WIDE_720&&v_cnt>=image_y&&v_cnt<image_y+image_height-1)
                    wide_line_base<=wide_line_base+(active_mode?26'd360:26'd32);
            end else h_cnt<=h_cnt+1'b1;

            // Same edge as RGB: all outputs refer to pre-edge raster coords.
            hsync<=!(h_cnt>=(WIDE_720?736:656) && h_cnt<(WIDE_720?798:752));
            vsync<=!(v_cnt>=(WIDE_720?489:490) && v_cnt<(WIDE_720?495:492));
            de<=pixel_active;
            r<={pixel_color[7:5],pixel_color[7:5],pixel_color[7:6]};
            g<={pixel_color[4:2],pixel_color[4:2],pixel_color[4:3]};
            b<={4{pixel_color[1:0]}};

            // Configuration is latched for a whole frame. No attempt to
            // synchronize multi-bit CPU registers in this module.
            if(frame_start) begin
                frame_id<=frame_id+1'b1;
                active_mode<=vga_mode;
                active_base<=fb_base[25:0]; wide_line_base<=fb_base[25:0];
                active_palette_0<=palette_0;
                active_palette_1<=palette_1;
                config_error<=input_last>28'h3ffffff;
                underflow<=0;
            end else if(word_needed && !word_hit) underflow<=1;
            pixel_miss<=word_needed && !word_hit;
        end
    end
endmodule
