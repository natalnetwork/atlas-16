// Sprite register snapshot + Q16 tile DMA + frame-tagged dual-bank
// pixel cache + coordinate compositor. System/pixel domains share
// board/mode reset with independently released synchronizers.
module atlas_sprite_pipeline #(parameter integer WIDE_720=0, NATIVE_854=0, X_BITS=9+(WIDE_720||NATIVE_854), Y_BITS=8+(WIDE_720||NATIVE_854), CURSOR_ATOMIC=0) (
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic [6:0] reg_addr,
    input logic [15:0] reg_wdata,
    input logic reg_write,
    input logic cursor_disable, // only opt-in native cursor profile
    input logic frame_start,
    input logic [15:0] frame_id,
    input logic active_mode,config_error,
    input logic [9:0] hcount,vcount,
    input logic background_opaque,
    // Opt-in rational scaler provides logical current/next coordinates;
    // physical pixel repeats cannot be approximated as x+1.
    input logic native_current_valid,native_look_valid,native_first_active,
    input logic [9:0] native_look_x,native_look_y,
    output logic sprite_valid,
    output logic [7:0] sprite_pixel,
    output logic [15:0] sprite_frame,
    output logic [9:0] sprite_x,sprite_y,
    output logic sys_fault,deadline_miss,
    output logic [15:0] tile_errors,
    output logic mem_req_valid,
    input logic mem_req_ready,
    output logic [25:0] mem_req_addr,
    output logic [5:0] mem_req_len,
    input logic mem_rsp_valid,
    output logic mem_rsp_ready,
    input logic [15:0] mem_rsp_data,
    input logic mem_rsp_error,mem_rsp_last
);
    logic [15:0] regs[0:127];
    logic [15:0] cursor_live[0:5];
    localparam ATOMIC_CURSOR=CURSOR_ATOMIC&&NATIVE_854;
    always_ff @(posedge sys_clk)begin
        if(sys_rst)begin
            for(integer r=0;r<128;r=r+1)regs[r]<=0;
            for(integer r=0;r<6;r=r+1)cursor_live[r]<=0;
        end else begin
            if(reg_write&&reg_addr[2:0]<6)regs[reg_addr]<=reg_wdata;
            // Sprite zero shadow registers publish all six words atomically.
            // No legacy behavior change; other sprites retain immediate writes.
            if(ATOMIC_CURSOR)begin
                if(cursor_disable)begin
                    for(integer r=0;r<6;r=r+1)begin regs[r]<=0;cursor_live[r]<=0;end
                end else if(reg_write&&reg_addr==7'h06&&reg_wdata==16'hc016)
                    for(integer r=0;r<6;r=r+1)cursor_live[r]<=regs[r];
            end
        end
    end
    wire [16*27-1:0] bases;
    wire [16*X_BITS-1:0] xs;
    wire [16*Y_BITS-1:0] ys;
    wire [16*8-1:0] keys;
    wire [16*4-1:0] flags;
    genvar n;
    generate for(n=0;n<16;n=n+1)begin: attrs
        if(n==0&&ATOMIC_CURSOR)begin: atomic
            assign xs[n*X_BITS+:X_BITS]=cursor_live[0][X_BITS-1:0];
            assign ys[n*Y_BITS+:Y_BITS]=cursor_live[1][Y_BITS-1:0];
            assign bases[n*27+:27]={|cursor_live[3][15:10],cursor_live[3][9:0],cursor_live[2]};
            assign flags[n*4+:4]=cursor_live[4][3:0];
            assign keys[n*8+:8]=cursor_live[5][7:0];
        end else begin: immediate
            assign xs[n*X_BITS+:X_BITS]=regs[n*8][X_BITS-1:0];
            assign ys[n*Y_BITS+:Y_BITS]=regs[n*8+1][Y_BITS-1:0];
            assign bases[n*27+:27]={|regs[n*8+3][15:10],regs[n*8+3][9:0],regs[n*8+2]};
            assign flags[n*4+:4]=regs[n*8+4][3:0];
            assign keys[n*8+:8]=regs[n*8+5][7:0];
        end
    end endgenerate
    wire frame_valid,frame_ready,overrun;
    wire [43:0] desc;
    atlas_vga_frame_mailbox frames(.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_start(frame_start),
        .active_mode(active_mode),.active_base(26'b0),.frame_id(frame_id),.config_error(config_error),
        .sys_clk(sys_clk),.sys_rst(sys_rst),.sys_valid(frame_valid),.sys_ready(frame_ready),
        .sys_descriptor(desc),.sys_overrun(overrun));
    wire stage_ready,stage_start,stage_abort,stage_commit,stage_we,pub_valid,loader_fault,cache_fault;
    wire [3:0] stage_sprite;
    wire [6:0] stage_index;
    wire [15:0] stage_data,pub_frame,pub_present,pub_errors;
    wire [16*X_BITS-1:0] pub_x;
    wire [16*Y_BITS-1:0] pub_y;
    wire [16*8-1:0] pub_keys;
    wire [16*4-1:0] pub_flags;
    // Cache reserved at stage_start, always able to accept that
    // bank's final publication; no additional publish stall needed.
    atlas_sprite_tile_loader #(.WIDE_720(WIDE_720),.X_BITS(X_BITS),.Y_BITS(Y_BITS)) loader(.clk(sys_clk),.rst(sys_rst),
        .frame_valid(frame_valid),.frame_ready(frame_ready),.frame_id(desc[43:28]),
        .frame_color(desc[27]),.frame_error(desc[0]),.tile_bases(bases),.sprite_xs(xs),.sprite_ys(ys),
        .sprite_flags(flags),.sprite_keys(keys),.stage_ready(stage_ready),.stage_start(stage_start),
        .stage_abort(stage_abort),.stage_commit(stage_commit),.stage_we(stage_we),.stage_sprite(stage_sprite),
        .stage_index(stage_index),.stage_data(stage_data),.publish_valid(pub_valid),.publish_ready(!cache_fault),
        .publish_frame(pub_frame),.publish_present(pub_present),.publish_errors(pub_errors),
        .publish_xs(pub_x),.publish_ys(pub_y),.publish_flags(pub_flags),.publish_keys(pub_keys),
        .busy(),.protocol_fault(loader_fault),.mem_req_valid(mem_req_valid),.mem_req_ready(mem_req_ready),
        .mem_req_addr(mem_req_addr),.mem_req_len(mem_req_len),.mem_rsp_valid(mem_rsp_valid),.mem_rsp_ready(mem_rsp_ready),
        .mem_rsp_data(mem_rsp_data),.mem_rsp_error(mem_rsp_error),.mem_rsp_last(mem_rsp_last));
    assign sys_fault=overrun||loader_fault||cache_fault;
    always_ff @(posedge sys_clk)begin
        if(sys_rst)tile_errors<=0;
        else if(stage_commit)tile_errors<=tile_errors|pub_errors;
    end

    wire cache_active,read_valid;
    wire [15:0] cache_frame,cache_present,read_tag;
    wire [16*X_BITS-1:0] cache_x;
    wire [16*Y_BITS-1:0] cache_y;
    wire [16*8-1:0] cache_keys;
    wire [16*4-1:0] cache_flags;
    wire [9:0] result_x,result_y;
    wire [16*16-1:0] words;
    wire [16*7-1:0] lookup;
    // Compute next raster coordinate one pixel earlier, so synchronous
    // cache read data/tag are ready at the actual renderer pixel.
    wire [9:0] next_h=NATIVE_854?native_look_x:(hcount==(WIDE_720?857:799) ? 10'd0 : hcount+10'd1);
    wire [9:0] next_v=NATIVE_854?native_look_y:(hcount!=(WIDE_720?857:799) ? vcount : (vcount==524 ? 10'd0 : vcount+10'd1));
    atlas_sprite_cache #(.WIDE_720(WIDE_720),.X_BITS(X_BITS),.Y_BITS(Y_BITS)) cache(.sys_clk(sys_clk),.sys_rst(sys_rst),.stage_ready(stage_ready),.stage_start(stage_start),
        .stage_abort(stage_abort),.stage_commit(stage_commit),.stage_we(stage_we),.stage_sprite(stage_sprite),
        .stage_index(stage_index),.stage_data(stage_data),.publish_frame(pub_frame),.publish_present(pub_present),
        .publish_xs(pub_x),.publish_ys(pub_y),.publish_flags(pub_flags),.publish_keys(pub_keys),.cache_fault(cache_fault),
        .pixel_clk(pixel_clk),.pixel_rst(pixel_rst),.frame_start(frame_start),.frame_id(frame_id),.color_mode(active_mode),
        .active_valid(cache_active),.active_frame(cache_frame),.active_present(cache_present),
        .active_xs(cache_x),.active_ys(cache_y),.active_flags(cache_flags),.active_keys(cache_keys),
        .read_enable(cache_active&&(!NATIVE_854||native_look_valid)),.read_frame(frame_id),.read_x(next_h),.read_y(next_v),.read_indices(lookup),
        .read_valid(read_valid),.result_frame(read_tag),.result_x(result_x),.result_y(result_y),.read_words(words));
    atlas_sprite_compositor #(.WIDE_720(WIDE_720),.NATIVE_854(NATIVE_854),.X_BITS(X_BITS),.Y_BITS(Y_BITS)) lookahead(.enabled(cache_active&&(!NATIVE_854||native_look_valid)),.color_mode(active_mode),.background_opaque(1'b0),
        .hcount(next_h),.vcount(next_v),.frame_id(frame_id),.cache_frame(cache_frame),.present(cache_present),
        .sprite_xs(cache_x),.sprite_ys(cache_y),.sprite_flags(cache_flags),.sprite_keys(cache_keys),
        .tile_index(lookup),.tile_words(256'b0),.valid(),.pixel(),.sprite_frame(),.pixel_x(),.pixel_y());
    atlas_sprite_compositor #(.WIDE_720(WIDE_720),.NATIVE_854(NATIVE_854),.X_BITS(X_BITS),.Y_BITS(Y_BITS)) compose(.enabled(cache_active&&read_valid&&read_tag==frame_id&&result_x==hcount&&result_y==vcount&&(!NATIVE_854||native_current_valid)),
        .color_mode(active_mode),.background_opaque(background_opaque),.hcount(hcount),.vcount(vcount),
        .frame_id(frame_id),.cache_frame(cache_frame),.present(cache_present),.sprite_xs(cache_x),.sprite_ys(cache_y),
        .sprite_flags(cache_flags),.sprite_keys(cache_keys),.tile_index(),.tile_words(words),
        .valid(sprite_valid),.pixel(sprite_pixel),.sprite_frame(sprite_frame),.pixel_x(sprite_x),.pixel_y(sprite_y));
    always_ff @(posedge pixel_clk)begin
        if(pixel_rst)deadline_miss<=0;
        else if(active_mode&&!config_error&&(NATIVE_854?native_first_active:(hcount==(WIDE_720?0:64)&&vcount==(WIDE_720?0:112)))&&!(cache_active&&cache_frame==frame_id))
            deadline_miss<=1;
    end
endmodule
