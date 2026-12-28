// Experimental common 720p raster: native 106x34 text and the actual
// DDR-fed 854x480 RGB332 scanout, with frame-safe source selection.
// The host must provide one qualified pixel clock and coordinated
// system/pixel reset. The 26-bit read-only master uses the real row
// prefetch and frame tag contract. No physical board binding here.
// Both rasters run continuously, so a source change cannot restart sync.
module atlas_720_shared_display #(
    parameter FONT_FILE="atlas_native12x21.hex",
    parameter USE_LITERAL_FONT=0
)(
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    // CPU loader/halt/reset is NOT a video-domain reset. Abandon a
    // partial text stage and request text at a safe boundary, while
    // already accepted publications/DDR reads drain normally.
    input logic client_hold,
    input logic [26:0] fb_base,
    input logic text_select,text_write,
    input logic [1:0] text_offset,
    input logic [15:0] text_wdata,
    output logic [15:0] text_rdata,
    input logic mode_select,mode_write,mode_offset,
    input logic [15:0] mode_wdata,
    output logic [15:0] mode_rdata,
    // Logical frame and source coordinates (not delayed HDMI outputs).
    output logic [10:0] hcount,
    output logic [9:0] vcount,source_x,
    output logic [8:0] source_y,source_floor,
    output logic frame_start,config_error,source_release,word_needed,
    output logic [15:0] frame_id,
    output logic [25:0] active_base,word_addr,
    output logic underflow,pixel_miss,background_opaque,
    // Same frame-tagged sprite interface as the graphics source.
    input logic sprite_valid,
    input logic [15:0] sprite_frame,
    input logic [9:0] sprite_x,
    input logic [8:0] sprite_y,
    input logic [7:0] sprite_pixel,
    output logic sprite_look_valid,
    output logic [9:0] sprite_look_x,
    output logic [8:0] sprite_look_y,
    // Raw graphics output and native text coordinates for diagnostics.
    output logic graphics_hs,graphics_vs,graphics_de,
    output logic [23:0] graphics_rgb,
    output logic [10:0] text_h,
    output logic [9:0] text_v,
    output logic text_front_valid,
    // Sole display output: coherent native timing, two-cycle alignment.
    output logic hs,vs,de,
    output logic [23:0] rgb,
    output logic video_busy,frame_error,video_fault,
    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic [5:0] mem_req_len,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error,mem_rsp_last,mem_protocol_fault
);
    wire [25:0] source_row_base,look_addr,word_tag;
    wire look_needed,word_valid;
    wire [8:0] look_y,look_index;
    wire [9:0] look_x;
    assign {sprite_look_valid,sprite_look_x,sprite_look_y}={look_needed,look_x,look_y};
    wire [15:0] look_frame,word_frame,word_data;
    atlas_854_scanout scan(
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.fb_base(fb_base),
        .hcount(hcount),.vcount(vcount),.frame_start(frame_start),.frame_id(frame_id),
        .active_base(active_base),.config_error(config_error),.source_x(source_x),.source_y(source_y),
        .source_floor(source_floor),.source_row_base(source_row_base),.source_release(source_release),
        .word_needed(word_needed),.word_addr(word_addr),.look_needed(look_needed),.look_addr(look_addr),
        .look_x(look_x),.look_y(look_y),.look_index(look_index),.look_frame(look_frame),.word_valid(word_valid),
        .word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .sprite_valid(sprite_valid),.sprite_frame(sprite_frame),.sprite_x(sprite_x),.sprite_y(sprite_y),
        .sprite_pixel(sprite_pixel),.hsync(graphics_hs),.vsync(graphics_vs),.de(graphics_de),
        .r(graphics_rgb[23:16]),.g(graphics_rgb[15:8]),.b(graphics_rgb[7:0]),.underflow(underflow),
        .pixel_miss(pixel_miss),.background_opaque(background_opaque));
    atlas_854_pipeline pipeline(
        .sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .frame_start(frame_start),.active_base(active_base),.frame_id(frame_id),.config_error(config_error),
        .source_y(source_y),.source_floor(source_floor),.source_release(source_release),
        .look_needed(look_needed),.look_y(look_y),.look_index(look_index),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .busy(video_busy),.frame_error(frame_error),.fault(video_fault),
        .mem_req_valid(mem_req_valid),.mem_req_ready(mem_req_ready),.mem_req_addr(mem_req_addr),
        .mem_req_len(mem_req_len),.mem_rsp_valid(mem_rsp_valid),.mem_rsp_ready(mem_rsp_ready),
        .mem_rsp_data(mem_rsp_data),.mem_rsp_error(mem_rsp_error),.mem_rsp_last(mem_rsp_last),
        .mem_protocol_fault(mem_protocol_fault));

    wire start,put,commit,abort,abort_req,ready,put_ready,pending,reject,front_bank;
    assign abort=abort_req||(client_hold&&!pending&&!ready);
    wire [15:0] stage_data;
    wire [11:0] stage_count;
    wire text_hs,text_vs,text_de;
    wire [23:0] text_rgb;
    atlas_854_text_mmio text_regs(
        .clk(sys_clk),.rst(sys_rst||client_hold),.cpu_select(text_select),.cpu_write(text_write),
        .cpu_addr(text_offset),.cpu_wdata(text_wdata),.cpu_rdata(text_rdata),
        .stage_start(start),.stage_put(put),.stage_commit(commit),.stage_abort(abort_req),
        .stage_data(stage_data),.stage_ready(ready),.put_ready(put_ready),
        .pending(pending),.reject(reject),.stage_count(stage_count));
    atlas_720_text_mode #(.FONT_FILE(FONT_FILE),.USE_LITERAL_FONT(USE_LITERAL_FONT)) text_plane(
        .sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .stage_start(start),.stage_put(put),.stage_commit(commit),.stage_abort(abort),
        .stage_data(stage_data),.stage_ready(ready),.put_ready(put_ready),
        .pending(pending),.reject(reject),.stage_count(stage_count),
        .front_valid(text_front_valid),.front_bank(front_bank),.hcount(text_h),.vcount(text_v),
        .hs(text_hs),.vs(text_vs),.de(text_de),
        .r(text_rgb[23:16]),.g(text_rgb[15:8]),.b(text_rgb[7:0]));
    wire mode_request,guest_request,mode_busy,mode_reject,active_mode;
    wire recover=client_hold&&!mode_busy&&active_mode;
    assign mode_request=guest_request||recover;
    wire [15:0] requested_mode,guest_mode;
    assign requested_mode=recover?16'd0:guest_mode;
    atlas_720_display_mmio mode_regs(
        .rst(sys_rst||client_hold),.cpu_select(mode_select),.cpu_write(mode_write),.cpu_offset(mode_offset),
        .cpu_wdata(mode_wdata),.cpu_rdata(mode_rdata),.request(guest_request),
        .requested_mode(guest_mode),.busy(mode_busy),.reject(mode_reject),.active_mode(active_mode));
    atlas_720_display_select selector(
        .sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .request(mode_request),.requested_mode(requested_mode),.frame_start(frame_start),
        .text_hs(text_hs),.text_vs(text_vs),.text_de(text_de),.text_rgb(text_rgb),.graphics_rgb(graphics_rgb),
        .busy(mode_busy),.reject(mode_reject),.active_mode(active_mode),.hs(hs),.vs(vs),.de(de),.rgb(rgb));
endmodule
