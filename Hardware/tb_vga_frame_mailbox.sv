`timescale 1ns/1ps
module tb_vga_frame_mailbox #(parameter SYS_HALF=5, PIX_HALF=13);
    reg sys=0,pix=0,sr=1,pr=1,ready=0;
    always #(SYS_HALF) sys=~sys;
    always #(PIX_HALF) pix=~pix;
    reg mode=1;
    reg [26:0] base=27'h12345;
    wire frame_start,active_mode,config_error;
    wire [25:0] active_base;
    wire [15:0] frame_id;
    wire [9:0] h,v;
    wire valid,lost;
    wire [43:0] descriptor;
    integer checks=0,received=0;
    atlas_vga_frame_mailbox dut(.pixel_clk(pix),.pixel_rst(pr),.frame_start(frame_start),
        .active_mode(active_mode),.active_base(active_base),.frame_id(frame_id),.config_error(config_error),
        .sys_clk(sys),.sys_rst(sr),.sys_valid(valid),.sys_ready(ready),.sys_descriptor(descriptor),
        .sys_overrun(lost));
    vga_controller scan(.clk_25mhz(pix),.rst(pr),.vga_mode(mode),.fb_base(base),
        .palette_0(8'h00),.palette_1(8'hff),.word_needed(),.word_addr(),
        .frame_id(frame_id),.frame_start(frame_start),.active_mode(active_mode),
        .active_base(active_base),.config_error(config_error),.underflow(),.pixel_miss(),
        .word_valid(1'b0),.word_tag(26'b0),.word_frame(16'b0),.word_data(16'b0),
        .hsync(),.vsync(),.de(),.r(),.g(),.b(),.hcount(h),.vcount(v),
        .sprite_valid(1'b0),.sprite_pixel(8'b0),.sprite_frame(16'b0),.sprite_x(10'b0),.sprite_y(10'b0));
    function automatic [43:0] desc(input [15:0] f,input logic c,input [25:0] a,input logic err);
        desc={f,c,a,err};
    endfunction
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s check=%0d f=%0d",msg,checks,frame_id); end
    endtask
    task st; begin @(posedge sys); #1; end endtask
    task pt; begin @(posedge pix); #1; end endtask
    // Advance to a real renderer frame-start edge, then set h=1 on the
    // following edge so force/release cannot accidentally produce two starts.
    task boundary(input logic c,input [26:0] a);
        reg [15:0] previous;
        begin
            @(negedge pix); previous=frame_id; mode=c; base=a;
            force scan.h_cnt=10'd0; force scan.v_cnt=10'd0;
            pt; ck(frame_id===previous+16'd1,"renderer advanced epoch");
            release scan.h_cnt; release scan.v_cnt;
            force scan.h_cnt=10'd1;
            pt; release scan.h_cnt;
            repeat(3) pt;
        end
    endtask
    task expect_hold(input [43:0] expected);
        begin
            repeat(8) st;
            ck(valid && descriptor===expected,"held exact descriptor");
            repeat(4) begin st; ck(valid && descriptor===expected,"no change under backpressure"); end
        end
    endtask
    task consume(input [43:0] expected);
        begin
            wait(valid); #1;
            ck(descriptor===expected,"consume exact descriptor");
            @(negedge sys); ready=1;
            st; ck(!valid,"one transfer");
            @(negedge sys); ready=0; received=received+1;
        end
    endtask
    initial begin
        repeat(4) pt; ck(!valid&&!lost,"reset outputs");
        // Pixel goes first, even while sys endpoint held reset.
        @(negedge pix); pr=0;
        repeat(5) pt;
        ck(frame_id==1 && active_mode,"real first frame");
        @(negedge sys); sr=0;
        expect_hold(desc(1,1,26'h12345,0));
        // Raw shadow changes outside frame cannot alter descriptor.
        @(negedge pix); mode=0; base=27'h45678;
        expect_hold(desc(1,1,26'h12345,0));
        // One queued latest snapshot, overwrite it when another frame
        // arrives before old descriptor consumed; sticky overrun.
        boundary(0,27'h3ffe000);
        expect_hold(desc(1,1,26'h12345,0)); ck(!lost,"one pending no loss");
        boundary(1,27'h3ff0001);
        expect_hold(desc(1,1,26'h12345,0)); ck(lost,"overwrite pending visible");
        boundary(0,27'h1000);
        expect_hold(desc(1,1,26'h12345,0));
        consume(desc(1,1,26'h12345,0));
        consume(desc(4,0,26'h1000,0));
        repeat(10) st; ck(!valid&&lost,"latest only, loss sticky");
        boundary(1,27'h4000000);
        consume(desc(5,1,26'h0,1));
        repeat(5) pt;
        // Rapid back-to-back healthy frames with no lost transport.
        for(integer i=0;i<12;i=i+1) begin
            boundary(i[0],27'h1000+i[26:0]);
            consume(desc(16'd6+i[15:0],i[0],26'h1000+i[25:0],0));
            repeat(5) pt;
        end
        // A single queued frame is delivered after the held frame (no
        // skipped event); then test reset/rollover. Sticky loss stays set.
        boundary(0,27'h123);
        expect_hold(desc(18,0,26'h123,0));
        boundary(1,27'h234);
        expect_hold(desc(18,0,26'h123,0));
        consume(desc(18,0,26'h123,0));
        consume(desc(19,1,26'h234,0)); repeat(5) pt;
        // Frame counter rollover at actual renderer boundary.
        @(negedge pix); force scan.frame_id=16'hfffe; #1; release scan.frame_id;
        boundary(1,27'h20000); consume(desc(16'hffff,1,26'h20000,0)); repeat(5) pt;
        boundary(0,27'h30000); consume(desc(0,0,26'h30000,0)); repeat(5) pt;
        // Shared reset cancels held and pending. Stagger domain release.
        boundary(1,27'h11111); expect_hold(desc(1,1,26'h11111,0));
        boundary(0,27'h22222); expect_hold(desc(1,1,26'h11111,0));
        @(negedge sys); sr=1; pr=1; repeat(4) pt;
        ck(!valid&&!lost,"reset clears backpressure/loss");
        @(negedge sys); sr=0; repeat(8) st; ck(!valid&&!lost,"no stale publication");
        @(negedge pix); pr=0; repeat(5) pt;
        consume(desc(1,0,26'h22222,0));
        repeat(10) st; ck(!valid&&!lost,"clean restart");
        repeat(5) pt;
        boundary(1,27'h3ff0000); expect_hold(desc(2,1,26'h3ff0000,0));
        boundary(1,27'h3ff0001); expect_hold(desc(2,1,26'h3ff0000,0));
        ck(!lost,"one queued without overflow");
        consume(desc(2,1,26'h3ff0000,0));
        consume(desc(3,1,26'h3ff0001,1));
        repeat(10) st; ck(!lost&&!valid,"two queued deliveries are lossless");
        $display("PASS VGA frame mailbox clocks %0d/%0d ns %0d checks %0d consumed descriptors",2*SYS_HALF,2*PIX_HALF,checks,received); $finish;
    end
    initial begin #100000; $fatal(1,"timeout"); end
endmodule
