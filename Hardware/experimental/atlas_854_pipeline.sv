// Fixed 854x480 color path: existing coherent frame mailbox, logical
// source watermark CDC, aligned Q32 bursts and three tagged row stores.
// Read-only logical 26-bit word master. Physical DDR/CDC still unverified.
module atlas_854_pipeline(
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic frame_start,
    input logic [25:0] active_base,
    input logic [15:0] frame_id,
    input logic config_error,
    input logic [8:0] source_y,source_floor,
    input logic source_release,
    input logic look_needed,
    input logic [8:0] look_y,look_index,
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
    wire [2:0] slot_start,slot_start_ready,slot_fill_error,slot_put_valid,slot_put_ready,slot_abort;
    wire [77:0] slot_base;
    wire [47:0] slot_frame,slot_put_data;
    wire [26:0] slot_y;
    atlas_vga_frame_mailbox frame_mailbox(
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_start(frame_start),
        .active_mode(1'b1),.active_base(active_base),.frame_id(frame_id),.config_error(config_error),
        .sys_clk(sys_clk),.sys_rst(sys_rst),.sys_valid(desc_valid),.sys_ready(desc_ready),
        .sys_descriptor(descriptor),.sys_overrun(desc_overrun));
    atlas_854_progress progress(
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_start(frame_start),.frame_id(frame_id),.source_floor(source_floor),
        .sys_clk(sys_clk),.sys_rst(sys_rst),.progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor));
    atlas_854_burst_prefetch prefetch(
        .clk(sys_clk),.rst(sys_rst),.frame_valid(desc_valid),.frame_ready(desc_ready),.frame_descriptor(descriptor),
        .frame_overrun(desc_overrun),.progress_valid(progress_valid),.progress_frame(progress_frame),.progress_floor(progress_floor),
        .bus_protocol_fault(mem_protocol_fault),.busy(busy),.frame_error(frame_error),.fault(fault),
        .slot_start(slot_start),.slot_start_ready(slot_start_ready),.slot_base(slot_base),.slot_frame(slot_frame),
        .slot_y(slot_y),.slot_fill_error(slot_fill_error),.slot_put_valid(slot_put_valid),.slot_put_ready(slot_put_ready),
        .slot_put_data(slot_put_data),.slot_abort(slot_abort),
        .mem_req_valid(mem_req_valid),.mem_req_ready(mem_req_ready),.mem_req_addr(mem_req_addr),.mem_req_len(mem_req_len),
        .mem_rsp_valid(mem_rsp_valid),.mem_rsp_ready(mem_rsp_ready),.mem_rsp_data(mem_rsp_data),
        .mem_rsp_error(mem_rsp_error),.mem_rsp_last(mem_rsp_last));
    atlas_854_line_pool pool(
        .sys_clk(sys_clk),.sys_rst(sys_rst),.start(slot_start),.start_ready(slot_start_ready),
        .line_base(slot_base),.line_frame(slot_frame),.line_y(slot_y),.fill_error(slot_fill_error),
        .put_valid(slot_put_valid),.put_ready(slot_put_ready),.put_data(slot_put_data),.abort_fill(slot_abort),
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_id(frame_id),.frame_start(frame_start),
        .active_base(active_base),.config_error(config_error),.source_y(source_y),.source_floor(source_floor),
        .source_release(source_release),.look_needed(look_needed),.look_y(look_y),.look_index(look_index),
        .available(),.word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data));
endmodule
