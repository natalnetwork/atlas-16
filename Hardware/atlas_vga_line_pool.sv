// Two independently owned scanline slots; system-side producer selects slot
// and fills it. Pixel side accepts only lines belonging to the CURRENT frame
// and active configuration. No prefill of future frame IDs before frame_start.
// Producer must abandon/drain old work at frame turnover (including wrap).
// A line offered during active display can serve remaining pixels, never
// shift the raster or replace a previously selected slot mid-line.
module atlas_vga_line_pool #(parameter integer WIDE_720=0, ROW_BITS=8+WIDE_720, INDEX_BITS=8+WIDE_720) (
    input logic sys_clk,sys_rst,
    input logic [1:0] start,
    output logic [1:0] start_ready,
    input logic [51:0] line_base,
    input logic [31:0] line_frame,
    input logic [2*ROW_BITS-1:0] line_y,
    input logic [1:0] line_color,
    output logic [1:0] fill_error,
    input logic [1:0] put_valid,
    output logic [1:0] put_ready,
    input logic [31:0] put_data,
    input logic [1:0] abort_fill,

    input logic pixel_clk,pixel_rst,
    input logic [15:0] frame_id,
    input logic frame_start,active_mode,
    input logic [25:0] active_base,
    input logic config_error,
    input logic [9:0] hcount,vcount,
    output logic [1:0] available,
    output logic word_valid,
    output logic [25:0] word_tag,
    output logic [15:0] word_frame,word_data
);
    wire [51:0] pixel_base,rd_tag;
    wire [31:0] pixel_frame,rd_frame,rd_data;
    wire [2*ROW_BITS-1:0] pixel_y;
    wire [1:0] pixel_color,rd_valid,good_descriptor,match_line,release_slot,read_enable;
    logic [1:0] line_lock;
    wire [1:0] chosen;
    localparam integer H_TOTAL=WIDE_720?858:800;
    wire [9:0] image_x=WIDE_720?(active_mode?10'd0:10'd104):10'd64;
    wire [9:0] image_y=WIDE_720&&active_mode?10'd0:10'd112;
    wire [9:0] image_w=WIDE_720&&active_mode?10'd720:10'd512;
    wire [9:0] image_h=WIDE_720&&active_mode?10'd480:10'd256;
    wire [9:0] look_h=hcount==H_TOTAL-1?10'd0:hcount+10'd1;
    wire [9:0] look_v=hcount!=H_TOTAL-1?vcount:(vcount==524?10'd0:vcount+10'd1);
    wire [9:0] next_x=look_h-image_x;
    wire [9:0] target_y=look_v-image_y;
    wire [9:0] current_y=vcount-image_y;
    wire image_row=vcount>=image_y && vcount<image_y+image_h;
    wire target_row=look_v>=image_y && look_v<image_y+image_h;
    wire lookahead=!pixel_rst && !config_error && target_row &&
                   look_h>=image_x && look_h<image_x+image_w;
    wire [INDEX_BITS-1:0] read_index=active_mode?INDEX_BITS'(next_x>>1):INDEX_BITS'(next_x>>4);

    // In the wide profile h=857 of the preceding line reads x=0,
    // including the transition from vertical blank to visible row zero.
    assign chosen=(|line_lock)?(line_lock & match_line):
                  match_line[0]?2'b01:match_line[1]?2'b10:2'b00;
    assign read_enable=lookahead?chosen:2'b00;
    always_ff @(posedge pixel_clk) begin
        if(pixel_rst || frame_start || !lookahead) line_lock<=0;
        else if(|chosen) line_lock<=chosen;
    end

    genvar i;
    generate for(i=0;i<2;i=i+1) begin: slots
        wire [ROW_BITS-1:0] y=pixel_y[ROW_BITS*i+:ROW_BITS];
        wire [17:0] wide_y=18'(y);
        wire [17:0] row_offset=active_mode?(WIDE_720?((wide_y<<8)+(wide_y<<6)+(wide_y<<5)+(wide_y<<3)):(wide_y<<8)):(wide_y<<5);
        wire [26:0] expected_base={1'b0,active_base}+27'(row_offset);
        assign good_descriptor[i]=available[i] && !config_error &&
            pixel_frame[16*i+:16]==frame_id && pixel_color[i]==active_mode &&
            10'(y)<image_h && !expected_base[26] && pixel_base[26*i+:26]==expected_base[25:0];
        assign match_line[i]=good_descriptor[i] && target_row && 10'(y)==target_y;
        // Blank before the wide frame's visible row zero retains new rows.
        // Retire old/current last pixel, but do not drop the next-row
        // slot during line-boundary lookahead.
        wire after_image=vcount>=image_y+image_h && (!WIDE_720||vcount<480);
        assign release_slot[i]=available[i] && (frame_start || !good_descriptor[i] ||
            after_image || (image_row && (10'(y)<current_y ||
              (10'(y)==current_y && (hcount>=image_x+image_w-1 || ((|line_lock) && !line_lock[i]))))));
        atlas_vga_line_slot #(.WIDE_720(WIDE_720)) slot(
            .sys_clk(sys_clk),.sys_rst(sys_rst),.start(start[i]),.start_ready(start_ready[i]),
            .line_base(line_base[26*i+:26]),.line_frame(line_frame[16*i+:16]),
            .line_y(line_y[ROW_BITS*i+:ROW_BITS]),.line_color(line_color[i]),.fill_error(fill_error[i]),
            .put_valid(put_valid[i]),.put_ready(put_ready[i]),.put_data(put_data[16*i+:16]),
            .abort_fill(abort_fill[i]),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
            .available(available[i]),.pixel_base(pixel_base[26*i+:26]),
            .pixel_frame(pixel_frame[16*i+:16]),.pixel_line(pixel_y[ROW_BITS*i+:ROW_BITS]),
            .pixel_color(pixel_color[i]),.read_enable(read_enable[i]),.read_index(read_index),
            .read_valid(rd_valid[i]),.read_tag(rd_tag[26*i+:26]),.read_frame(rd_frame[16*i+:16]),
            .read_data(rd_data[16*i+:16]),.release_slot(release_slot[i]));
    end endgenerate

    // At most one read per pixel edge. No mux of unsynchronized RAM data.
    assign word_valid=rd_valid[0]^rd_valid[1];
    assign word_tag=word_valid?(rd_valid[0]?rd_tag[25:0]:rd_tag[51:26]):26'b0;
    assign word_frame=word_valid?(rd_valid[0]?rd_frame[15:0]:rd_frame[31:16]):16'b0;
    assign word_data=word_valid?(rd_valid[0]?rd_data[15:0]:rd_data[31:16]):16'b0;
endmodule
