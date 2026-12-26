// Two independently owned scanline slots; system-side producer selects slot
// and fills it. Pixel side accepts only lines belonging to the CURRENT frame
// and active configuration. No prefill of future frame IDs before frame_start.
// Producer must abandon/drain old work at frame turnover (including wrap).
// A line offered during active display can serve remaining pixels, never
// shift the raster or replace a previously selected slot mid-line.
module atlas_vga_line_pool (
    input logic sys_clk,sys_rst,
    input logic [1:0] start,
    output logic [1:0] start_ready,
    input logic [51:0] line_base,
    input logic [31:0] line_frame,
    input logic [15:0] line_y,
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
    wire [15:0] pixel_y;
    wire [1:0] pixel_color,rd_valid,good_descriptor,match_line,release_slot,read_enable;
    logic [1:0] line_lock;
    wire [1:0] chosen;
    wire [9:0] next_x=hcount-10'd63;
    wire [9:0] current_y=vcount-10'd112;
    wire image_row=vcount>=112 && vcount<368;
    wire lookahead=!pixel_rst && !config_error && image_row && hcount>=63 && hcount<575;
    wire [7:0] read_index=active_mode?next_x[8:1]:{3'b0,next_x[8:4]};

    // First available exact line wins, then lock to that slot until line end.
    // Read once per pixel (including repeated words); registered response
    // from h=63 serves h=64, and h=574 serves h=575.
    assign chosen=(|line_lock)?(line_lock & match_line):
                  match_line[0]?2'b01:match_line[1]?2'b10:2'b00;
    assign read_enable=lookahead?chosen:2'b00;
    always_ff @(posedge pixel_clk) begin
        if(pixel_rst || frame_start || !image_row || hcount>=575) line_lock<=0;
        else if(lookahead && (|chosen)) line_lock<=chosen;
    end

    genvar i;
    generate for(i=0;i<2;i=i+1) begin: slots
        wire [7:0] y=pixel_y[8*i+:8];
        wire [15:0] row_offset=active_mode?{y,8'b0}:{3'b0,y,5'b0};
        wire [26:0] expected_base={1'b0,active_base}+{11'b0,row_offset};
        assign good_descriptor[i]=available[i] && !config_error &&
            pixel_frame[16*i+:16]==frame_id && pixel_color[i]==active_mode &&
            !expected_base[26] && pixel_base[26*i+:26]==expected_base[25:0];
        assign match_line[i]=good_descriptor[i] && image_row && y==current_y[7:0];
        // Drain bad frame/mode/base, behind-raster lines, and duplicate of
        // an already selected line. Keep ahead-of-raster lines of this frame.
        // Release on h=575: renderer consumes result from h=574 at same edge.
        assign release_slot[i]=available[i] && (frame_start || !good_descriptor[i] ||
            vcount>=368 || (image_row && ({2'b0,y}<current_y ||
              ({2'b0,y}==current_y && (hcount>=575 || ((|line_lock) && !line_lock[i]))))));
        atlas_vga_line_slot slot(
            .sys_clk(sys_clk),.sys_rst(sys_rst),.start(start[i]),.start_ready(start_ready[i]),
            .line_base(line_base[26*i+:26]),.line_frame(line_frame[16*i+:16]),
            .line_y(line_y[8*i+:8]),.line_color(line_color[i]),.fill_error(fill_error[i]),
            .put_valid(put_valid[i]),.put_ready(put_ready[i]),.put_data(put_data[16*i+:16]),
            .abort_fill(abort_fill[i]),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
            .available(available[i]),.pixel_base(pixel_base[26*i+:26]),
            .pixel_frame(pixel_frame[16*i+:16]),.pixel_line(pixel_y[8*i+:8]),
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
