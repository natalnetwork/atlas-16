// Isolated FPGA graphics diagnostic, NOT production SDRAM controller.
// Synthesizable read-only RGB332 tile pattern and two synthetic contenders.
// No external memory, HPS, CPU or expansion-pin drive needed. At reset
// select mode/load/slow via stable synchronized switches in board wrapper.
// Burst pipeline and RR arbiter are the production RTL, backend is a
// bounded diagnostic service generator, NOT physical SDRAM.
module atlas_video_diag_core (
    input logic sys_clk,sys_rst,pixel_clk,pixel_rst,
    input logic mode_color,stress_enable,slow_enable,
    output logic hs,vs,de,
    output logic [23:0] rgb,
    output logic [15:0] frame_id,
    output logic [9:0] hcount,vcount,
    output logic pixel_miss,
    output logic last_frame_good,sticky_miss,sticky_error,
    output logic competitor0_seen,competitor1_seen
);
    wire frame_start,active_mode,config_error,underflow;
    wire [25:0] active_base,word_tag;
    wire [15:0] word_frame,word_data;
    wire word_valid;
    wire vq,vr,vv,vready,ve,vlast;
    wire [25:0] va;
    wire [5:0] vlen;
    wire [15:0] vd;
    wire prefetch_error,prefetch_fault;
    wire protocol_fault;

    vga_controller scan(
        .clk_25mhz(pixel_clk),.rst(pixel_rst),.vga_mode(mode_color),.fb_base(27'h0),
        .palette_0(8'h00),.palette_1(8'hff),.word_needed(),.word_addr(),.frame_id(frame_id),
        .frame_start(frame_start),.active_mode(active_mode),.active_base(active_base),
        .config_error(config_error),.underflow(underflow),.pixel_miss(pixel_miss),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .hsync(hs),.vsync(vs),.de(de),.r(rgb[23:16]),.g(rgb[15:8]),.b(rgb[7:0]),
        .hcount(hcount),.vcount(vcount),.sprite_valid(1'b0),.sprite_pixel(8'b0),
        .sprite_frame(16'b0),.sprite_x(10'b0),.sprite_y(10'b0)
    );
    atlas_vga_pipeline #(.BURST_WORDS(16)) pipeline(
        .sys_clk(sys_clk),.sys_rst(sys_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_rst),
        .frame_start(frame_start),.active_mode(active_mode),.active_base(active_base),.frame_id(frame_id),
        .config_error(config_error),.hcount(hcount),.vcount(vcount),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .busy(),.frame_error(prefetch_error),.fault(prefetch_fault),
        .mem_req_valid(vq),.mem_req_ready(vr),.mem_req_addr(va),.mem_req_len(vlen),
        .mem_rsp_valid(vv),.mem_rsp_ready(vready),.mem_rsp_data(vd),
        .mem_rsp_error(ve),.mem_rsp_last(vlast),.mem_protocol_fault(protocol_fault)
    );

    // Address-derived diagnostic picture, no external memory semantics.
    // Color: 16x16 grid, 32x16 pixels per tile, all RGB332 byte combinations.
    // Mono: 16-pixel-wide / 16-line-high checkerboard of solid words.
    function automatic [15:0] pattern(input [25:0] a,input logic c);
        reg [7:0] tile;
        begin
            tile={a[15:12],a[7:4]};
            pattern=c?{tile,tile}:((a[0]^a[9])?16'hffff:16'h0000);
        end
    endfunction
    logic cq0,cq1,cp0,cp1;
    logic [25:0] ca0,ca1;
    wire cr0,cr1,cv0,cv1,ce0,ce1,cl0,cl1;
    wire [15:0] cd0,cd1;
    logic contender_error;
    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin
            cq0<=0; cq1<=0; cp0<=0; cp1<=0;
            ca0<=26'h140000; ca1<=26'h180000;
            competitor0_seen<=0; competitor1_seen<=0; contender_error<=0;
        end else begin
            if(stress_enable&&!cq0&&!cp0) cq0<=1;
            if(stress_enable&&!cq1&&!cp1) cq1<=1;
            if(cq0&&cr0) begin cq0<=0; cp0<=1; end
            if(cq1&&cr1) begin cq1<=0; cp1<=1; end
            if(cv0&&cp0) begin
                if(ce0||!cl0||cd0!=pattern(ca0,mode_color)) contender_error<=1;
                cp0<=0; ca0<=ca0+1'b1; competitor0_seen<=1;
            end
            if(cv1&&cp1) begin
                if(ce1||!cl1||cd1!=pattern(ca1,mode_color)) contender_error<=1;
                cp1<=0; ca1<=ca1+1'b1; competitor1_seen<=1;
            end
        end
    end

    wire mq,mr,mw,rv,rr,rlast,re;
    wire [25:0] ma;
    wire [5:0] mlen;
    wire [15:0] md,rd;
    atlas_mem_burst_arbiter #(.MASTERS(3),.MAX_BURST(32)) bus(
        .clk(sys_clk),.rst(sys_rst),.req_valid({vq,cq1,cq0}),.req_ready({vr,cr1,cr0}),
        .req_addr({va,ca1,ca0}),.req_write(3'b0),.req_wdata(48'b0),.req_len({vlen,6'd1,6'd1}),
        .rsp_valid({vv,cv1,cv0}),.rsp_ready({vready,cp1,cp0}),.rsp_rdata({vd,cd1,cd0}),
        .rsp_error({ve,ce1,ce0}),.rsp_last({vlast,cl1,cl0}),
        .mem_req_valid(mq),.mem_req_ready(mr),.mem_req_addr(ma),.mem_req_write(mw),
        .mem_req_wdata(md),.mem_req_len(mlen),.mem_rsp_valid(rv),.mem_rsp_ready(rr),
        .mem_rsp_rdata(rd),.mem_rsp_error(re),.mem_rsp_last(rlast),.protocol_fault(protocol_fault)
    );
    // Diagnostic service: fast registered first beat or 3-cycle added initial
    // latency and periodic 1-cycle interbeat/request gaps. The phase counter
    // deliberately small, no physical device parameters. A valid beat holds
    // its address/data/last/error until accepted.
    logic pending,beat_valid,bad_cmd;
    logic [25:0] addr;
    logic [5:0] left;
    logic [1:0] delay_cycles;
    logic [2:0] phase;
    assign mr=!sys_rst&&!pending&&(!slow_enable||phase!=0);
    assign rv=!sys_rst&&pending&&beat_valid;
    assign rd=bad_cmd?16'b0:pattern(addr,mode_color);
    assign re=bad_cmd;
    assign rlast=bad_cmd||left==1;
    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin pending<=0; beat_valid<=0; bad_cmd<=0; addr<=0; left<=0; delay_cycles<=0; phase<=0; end
        else begin
            phase<=phase==6?3'd0:phase+1'b1;
            if(mq&&mr) begin
                pending<=1; addr<=ma; left<=mlen; bad_cmd<=mw||mlen==0||mlen>32;
                delay_cycles<=slow_enable?2'd3:2'd0; beat_valid<=!slow_enable;
            end else if(pending) begin
                if(delay_cycles!=0) delay_cycles<=delay_cycles-1'b1;
                else if(rv&&rr) begin
                    if(rlast) begin pending<=0; beat_valid<=0; end
                    else begin addr<=addr+1'b1; left<=left-1'b1; beat_valid<=!slow_enable||phase!=0; end
                end else if(!beat_valid&&(!slow_enable||phase!=0)) beat_valid<=1;
            end
        end
    end

    logic seen_frame;
    always_ff @(posedge pixel_clk) begin
        if(pixel_rst) begin seen_frame<=0; last_frame_good<=0; sticky_miss<=0; end
        else begin
            if(frame_start) begin
                if(seen_frame) last_frame_good<=!underflow;
                seen_frame<=1;
            end
            if(underflow) sticky_miss<=1;
        end
    end
    always_ff @(posedge sys_clk) begin
        if(sys_rst) sticky_error<=0;
        else if(prefetch_error||prefetch_fault||protocol_fault||contender_error) sticky_error<=1;
    end
endmodule
