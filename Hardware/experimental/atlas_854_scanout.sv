// M3p3: 854x480 RGB332 source -> CEA 720p60 pixel raster.
// Experimental source-only profile, not a physical PLL/HDMI binding.
// Consume one-cycle tagged buffered words, not async or DDR acknowledgements.
// hcount/vcount and word addresses describe the pre-edge raster position;
// RGB, sync and DE are registered together on that edge. look_* describes
// the following position so synchronous row RAM can satisfy the lookup.
module atlas_854_scanout(
    input logic pixel_clk,pixel_rst,
    input logic [26:0] fb_base,
    output logic [10:0] hcount,
    output logic [9:0] vcount,
    output logic frame_start,
    output logic [15:0] frame_id,
    output logic [25:0] active_base,
    output logic config_error,
    output logic [9:0] source_x,
    output logic [8:0] source_y,source_floor,
    output logic [25:0] source_row_base,
    output logic source_release,
    output logic word_needed,
    output logic [25:0] word_addr,
    output logic look_needed,
    output logic [25:0] look_addr,
    output logic [9:0] look_x,
    output logic [8:0] look_y,look_index,
    output logic [15:0] look_frame,
    input logic word_valid,
    input logic [25:0] word_tag,
    input logic [15:0] word_frame,word_data,
    input logic sprite_valid,
    input logic [15:0] sprite_frame,
    input logic [9:0] sprite_x,
    input logic [8:0] sprite_y,
    input logic [7:0] sprite_pixel,
    output logic hsync,vsync,de,
    output logic [7:0] r,g,b,
    output logic underflow,pixel_miss,background_opaque
);
    // 74.25 MHz pixel clock, total 1650x750, positive sync. Only
    // counters/comparators and incremental rational arithmetic here:
    // sx=floor(x*427/640), sy=floor(y*2/3).
    logic [9:0] x_phase;
    logic [1:0] y_phase;
    wire [10:0] x_sum={1'b0,x_phase}+11'd427;
    wire x_step=x_sum>=11'd640;
    wire [9:0] x_remainder=x_step?10'(x_sum-11'd640):x_sum[9:0];
    wire [2:0] y_sum={1'b0,y_phase}+3'd2;
    wire y_step=y_sum>=3'd3;
    wire [1:0] y_remainder=y_step?2'(y_sum-3'd3):y_sum[1:0];

    wire line_end=hcount==11'd1649;
    wire [10:0] next_h=line_end?11'd0:hcount+1'b1;
    wire [9:0] next_v=line_end?(vcount==10'd749 ? 10'd0:vcount+1'b1):vcount;
    wire active=hcount<11'd1280&&vcount<10'd720;
    wire x_advance=hcount<11'd1279&&vcount<10'd720;
    wire y_advance=line_end&&vcount<10'd719;
    wire [9:0] next_x=x_advance?source_x+{9'b0,x_step}:10'd0;
    wire [8:0] next_y=y_advance?source_y+{8'b0,y_step}:source_y;
    wire [25:0] next_row_base=y_advance&&y_step?source_row_base+26'd427:source_row_base;
    wire [27:0] frame_last={1'b0,fb_base}+28'd204959;

    assign frame_start=!pixel_rst&&hcount==0&&vcount==10'd720;
    assign source_release=!pixel_rst&&hcount==11'd1279&&vcount<10'd720&&y_step;
    // A row remains live through both repeated physical lines. At the
    // last active pixel pulse release; watermark advances in blanking.
    // Vertical blank carries the next epoch's prefill floor zero.
    assign source_floor=pixel_rst||vcount>=10'd720 ? 9'd0:
        source_y+((hcount>=11'd1280&&y_step)?9'd1:9'd0);
    assign word_needed=!pixel_rst&&active&&!config_error;
    // Capture precisely the address requested for the following raster
    // sample on the RAM request edge. At the current sample this is
    // the expected tag. Do not repeat the row-base addition in the
    // late word-hit / sprite / RGB output path.
    logic [25:0] expected_word_addr;
    assign word_addr=word_needed?expected_word_addr:26'd0;
    assign look_needed=!pixel_rst&&!config_error&&next_h<11'd1280&&next_v<10'd720;
    assign look_x=look_needed?next_x:10'd0;
    assign look_y=look_needed?next_y:9'd0;
    assign look_index=look_needed?next_x[9:1]:9'd0;
    assign look_addr=look_needed?next_row_base+{17'b0,next_x[9:1]}:26'd0;
    assign look_frame=frame_id;

    wire word_hit=word_needed&&word_valid&&word_tag==word_addr&&word_frame==frame_id;
    wire sprite_hit=word_needed&&sprite_valid&&sprite_frame==frame_id&&
        sprite_x==source_x&&sprite_y==source_y;
    wire [7:0] background=word_hit?(source_x[0]?word_data[7:0]:word_data[15:8]):8'd0;
    wire [7:0] colour=sprite_hit?sprite_pixel:background;
    assign background_opaque=word_hit&&background!=0;
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)begin
            hcount<=0;vcount<=10'd720;source_x<=0;source_y<=0;x_phase<=0;y_phase<=0;
            frame_id<=0;active_base<=0;source_row_base<=0;config_error<=0;expected_word_addr<=0;
            hsync<=0;vsync<=0;de<=0;r<=0;g<=0;b<=0;underflow<=0;pixel_miss<=0;
        end else begin
            hcount<=next_h;vcount<=next_v;
            expected_word_addr<=look_addr;
            source_x<=next_x;x_phase<=x_advance?x_remainder:10'd0;
            if(y_advance)begin
                source_y<=next_y;y_phase<=y_remainder;source_row_base<=next_row_base;
            end
            hsync<=hcount>=11'd1390&&hcount<11'd1430;
            vsync<=vcount>=10'd725&&vcount<10'd730;
            de<=active;
            r<={colour[7:5],colour[7:5],colour[7:6]};
            g<={colour[4:2],colour[4:2],colour[4:3]};
            b<={4{colour[1:0]}};
            pixel_miss<=word_needed&&!word_hit;
            if(frame_start)begin
                frame_id<=frame_id+1'b1;active_base<=fb_base[25:0];source_row_base<=fb_base[25:0];
                source_y<=0;y_phase<=0;config_error<=frame_last>28'h3ffffff;
                underflow<=0;
            end else if(word_needed&&!word_hit)underflow<=1;
        end
    end
endmodule
