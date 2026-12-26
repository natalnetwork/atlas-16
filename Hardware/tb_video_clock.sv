`timescale 1ns/1ps
module tb_video_clock;
    reg clk = 0;
    always #10 clk = ~clk;
    reg board_rst = 0;
    wire pix, pix_rst;
    atlas_video_clock dut(.clk_50mhz(clk), .board_rst(board_rst),
                          .clk_25mhz(pix), .pixel_rst(pix_rst));
    wire [9:0] ha, va, hb, vb;
    wire hsa, vsa, dea, hsb, vsb, deb, req;
    wire [23:0] rgb_a, rgb_b;
    wire [12:0] addr;
    wire [25:0] ext_addr;
    vga_ctrl_a a(.clk_25mhz(pix), .rst(pix_rst), .fb_rd_addr(addr),
                 .fb_rd_data(16'h8001), .hsync(hsa), .vsync(vsa), .de(dea),
                 .hdmi_d(rgb_a), .hcount(ha), .vcount(va));
    vga_controller b(.clk_25mhz(pix), .rst(pix_rst), .vga_mode(1'b0),
                     .fb_base(27'h0), .palette_0(8'h0), .palette_1(8'hff),
                     .word_addr(ext_addr), .word_needed(req), .frame_id(), .frame_start(),
                     .active_mode(), .active_base(), .config_error(), .underflow(), .pixel_miss(),
                     .word_valid(1'b0), .word_tag(26'h0), .word_frame(16'h0), .word_data(16'h0),
                     .hsync(hsb), .vsync(vsb), .de(deb),
                     .r(rgb_b[23:16]), .g(rgb_b[15:8]), .b(rgb_b[7:0]),
                     .hcount(hb), .vcount(vb), .sprite_pixel(8'h0),
                     .sprite_valid(1'b0), .sprite_frame(16'h0), .sprite_x(10'h0), .sprite_y(10'h0));
    integer checks = 0;
    integer x, y, i;
    task ck(input logic ok, input string message);
        begin
            checks = checks + 1;
            if (ok !== 1'b1) $fatal(1, "check %0d: %s", checks, message);
        end
    endtask
    task tick_pixel;
        begin
            @(posedge pix); #1;
        end
    endtask
    task check_reset;
        begin
            ck({ha,va,hb,vb} === 40'h0, "counters reset");
            ck({hsa,vsa,dea,rgb_a} === {3'b110,24'h0}, "Stage A blank reset");
            ck({hsb,vsb,deb,rgb_b,req} === {3'b110,24'h0,1'b0}, "extended blank reset");
        end
    endtask
    initial begin
        #1;
        ck(pix === 0 && pix_rst === 1, "deterministic configuration startup without key press");
        tick_pixel; check_reset;
        ck(pix_rst === 1, "first release edge remains reset");
        tick_pixel; check_reset;
        ck(pix_rst === 0, "second release edge releases reset");
        // Run a complete frame; Stage A outputs refer to pre-edge counters.
        for (i=0; i<420000; i=i+1) begin
            x = i % 800; y = i / 800;
            tick_pixel;
            ck({ha,va} === {hb,vb}, "both scan counters agree");
            ck(ha == ((i+1)%800) && va == (((i+1)/800)%525), "scan wrap");
            ck(hsa === !(x>=656 && x<752) && vsa === !(y>=490 && y<492), "sync timing");
            ck(dea === (x<640 && y<480), "active video");
            ck({hsb,vsb,deb} === {hsa,vsa,dea}, "extended sync and active video align");
            ck(rgb_b===24'h0,"unavailable extended buffer is black");
            ck(rgb_a === ((x>=64 && x<576 && y>=112 && y<368 &&
                (((x-64)%16)==0 || ((x-64)%16)==15)) ? 24'hffffff : 24'h0), "mono pixel");
            if (ha>=64 && ha<576 && va>=112 && va<368)
                ck(addr == (va-112)*32+(ha-64)/16, "framebuffer address");
        end
        // Assert and release between pixel edges, including a short reset pulse.
        for(i=0;i<90065;i=i+1) tick_pixel;
        ck(ha == 465 && va == 112, "reset during visible image");
        #3; board_rst=1; #1;
        ck(pix_rst === 1, "asynchronous reset assertion");
        #2; board_rst=0;
        tick_pixel; check_reset; ck(pix_rst === 1, "short pulse stretched");
        tick_pixel; check_reset; ck(pix_rst === 0, "reset release in pixel domain");
        tick_pixel; ck(ha == 1 && hb == 1, "resume");
        #3; board_rst=1;
        for(i=0;i<4;i=i+1) begin
            tick_pixel; check_reset; ck(pix_rst === 1, "pixel clock continues while reset held");
        end
        #3; board_rst=0;
        tick_pixel; check_reset; tick_pixel; check_reset;
        tick_pixel; ck(ha == 1 && hb == 1, "resume after held reset");
        $display("PASS video startup/reset and full frame: %0d checks",checks);
        $finish;
    end
    time last_edge = 0;
    always @(pix) begin
        if ($time > 10) ck($time-last_edge == 20, "half-period 20 ns");
        last_edge = $time;
    end
    initial begin #22000000; $fatal(1,"pixel clock timeout"); end
endmodule
