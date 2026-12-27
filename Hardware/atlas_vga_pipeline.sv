// Logical video read master: active pixel-frame descriptor -> system
// prefetch -> independently owned scanline pool -> tagged pixel lookup.
// Both domains share board reset assertion and domain-local release.
// Memory port is a read-only 26-bit WORD-address request/response interface;
// connect req_write=0 and req_wdata=0 at the common memory arbiter. No claim
// of physical SDRAM/BRAM timing or real-time service guarantees.
module atlas_vga_pipeline #(parameter integer BURST_WORDS=1, WIDE_720=0, ROW_BITS=8+WIDE_720, NATIVE_LINE_ALIGN=0) (
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic frame_start,active_mode,
    input logic [25:0] active_base,
    input logic [15:0] frame_id,
    input logic config_error,
    input logic [9:0] hcount,vcount,
    output logic word_valid,
    output logic [25:0] word_tag,
    output logic [15:0] word_frame,word_data,
    output logic busy,frame_error,fault,
    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic [5:0] mem_req_len,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error,mem_rsp_last,mem_protocol_fault
);
    wire desc_valid,desc_ready,desc_overrun;
    wire [43:0] descriptor;
    wire progress_valid;
    wire [15:0] progress_frame;
    wire [8:0] progress_floor;
    wire [1:0] slot_start,slot_start_ready,slot_color,slot_fill_error;
    wire [1:0] slot_put_valid,slot_put_ready,slot_abort;
    wire [51:0] slot_base;
    wire [31:0] slot_frame,slot_put_data;
    wire [2*ROW_BITS-1:0] slot_y;
    atlas_vga_frame_mailbox frame_mailbox(
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_start(frame_start),
        .active_mode(active_mode),.active_base(active_base),.frame_id(frame_id),
        .config_error(config_error),.sys_clk(sys_clk),.sys_rst(sys_rst),
        .sys_valid(desc_valid),.sys_ready(desc_ready),.sys_descriptor(descriptor),.sys_overrun(desc_overrun)
    );
    atlas_vga_progress #(.WIDE_720(WIDE_720)) raster_progress(
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_start(frame_start),.frame_id(frame_id),
        .active_mode(active_mode),.hcount(hcount),.vcount(vcount),.sys_clk(sys_clk),.sys_rst(sys_rst),
        .progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor)
    );
    // Keep Single-Word path selectable until the burst end-to-end and top
    // integration gates pass. Same slot/renderer/frame-boundary contracts.
    generate
    if(BURST_WORDS==1&&!WIDE_720) begin: legacy_fetch
        assign mem_req_len=6'd1;
    atlas_vga_prefetch prefetch(
        .clk(sys_clk),.rst(sys_rst),.frame_valid(desc_valid),.frame_ready(desc_ready),
        .frame_descriptor(descriptor),.frame_overrun(desc_overrun),
        .progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor),.busy(busy),
        .frame_error(frame_error),.fault(fault),.slot_start(slot_start),.slot_start_ready(slot_start_ready),
        .slot_base(slot_base),.slot_frame(slot_frame),.slot_y(slot_y),.slot_color(slot_color),
        .slot_fill_error(slot_fill_error),.slot_put_valid(slot_put_valid),.slot_put_ready(slot_put_ready),
        .slot_put_data(slot_put_data),.slot_abort(slot_abort),
        .mem_req_valid(mem_req_valid),.mem_req_ready(mem_req_ready),.mem_req_addr(mem_req_addr),
        .mem_rsp_valid(mem_rsp_valid),.mem_rsp_ready(mem_rsp_ready),
        .mem_rsp_data(mem_rsp_data),.mem_rsp_error(mem_rsp_error)
    );
    end else begin: burst_fetch
    atlas_vga_burst_prefetch #(.BURST_WORDS(BURST_WORDS),.WIDE_720(WIDE_720),.NATIVE_LINE_ALIGN(NATIVE_LINE_ALIGN)) prefetch(
        .clk(sys_clk),.rst(sys_rst),.frame_valid(desc_valid),.frame_ready(desc_ready),
        .frame_descriptor(descriptor),.frame_overrun(desc_overrun),
        .progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor),
        .bus_protocol_fault(mem_protocol_fault),.busy(busy),
        .frame_error(frame_error),.fault(fault),.slot_start(slot_start),.slot_start_ready(slot_start_ready),
        .slot_base(slot_base),.slot_frame(slot_frame),.slot_y(slot_y),.slot_color(slot_color),
        .slot_fill_error(slot_fill_error),.slot_put_valid(slot_put_valid),.slot_put_ready(slot_put_ready),
        .slot_put_data(slot_put_data),.slot_abort(slot_abort),
        .mem_req_valid(mem_req_valid),.mem_req_ready(mem_req_ready),.mem_req_addr(mem_req_addr),.mem_req_len(mem_req_len),
        .mem_rsp_valid(mem_rsp_valid),.mem_rsp_ready(mem_rsp_ready),
        .mem_rsp_data(mem_rsp_data),.mem_rsp_error(mem_rsp_error),.mem_rsp_last(mem_rsp_last)
    );
    end
    endgenerate
    atlas_vga_line_pool #(.WIDE_720(WIDE_720)) pool(
        .sys_clk(sys_clk),.sys_rst(sys_rst),.start(slot_start),.start_ready(slot_start_ready),
        .line_base(slot_base),.line_frame(slot_frame),.line_y(slot_y),.line_color(slot_color),
        .fill_error(slot_fill_error),.put_valid(slot_put_valid),.put_ready(slot_put_ready),
        .put_data(slot_put_data),.abort_fill(slot_abort),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .frame_id(frame_id),.frame_start(frame_start),.active_mode(active_mode),.active_base(active_base),
        .config_error(config_error),.hcount(hcount),.vcount(vcount),.available(),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data)
    );
endmodule
