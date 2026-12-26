// Full raster and data scoreboard independent of the renderer's address output.
// Data represents an already fetched word in the PIXEL clock domain, not an
// SDRAM transaction. Deliberately stale/missing tags must never shift pixels.
`timescale 1ns/1ps
module tb_scanout;
    reg clk=0; always #5 clk=~clk;
    reg rst=1,mode=1;
    reg [26:0] base=27'h3ff0000;
    reg [7:0] p0=8'h1c,p1=8'he3;
    reg word_valid=0,sprite_valid=0;
    reg [25:0] word_tag=0;
    reg [15:0] word_frame=0,word_data=0,sprite_frame=0;
    reg [9:0] sprite_x=0,sprite_y=0;
    reg [7:0] sprite_pixel=0;
    wire word_needed,active_mode,config_error,underflow,pixel_miss,frame_start;
    wire [25:0] word_addr,active_base;
    wire [15:0] frame_id;
    wire hs,vs,de,background_opaque;
    wire [23:0] rgb;
    wire [9:0] h,v;
    vga_controller dut(.clk_25mhz(clk),.rst(rst),.vga_mode(mode),.fb_base(base),
        .palette_0(p0),.palette_1(p1),.word_needed(word_needed),.word_addr(word_addr),
        .frame_id(frame_id),.frame_start(frame_start),.active_mode(active_mode),
        .active_base(active_base),.config_error(config_error),.underflow(underflow),.pixel_miss(pixel_miss),
        .word_valid(word_valid),.word_tag(word_tag),.word_frame(word_frame),.word_data(word_data),
        .hsync(hs),.vsync(vs),.de(de),.r(rgb[23:16]),.g(rgb[15:8]),.b(rgb[7:0]),.hcount(h),.vcount(v),
        .background_opaque(background_opaque),.sprite_pixel(sprite_pixel),.sprite_valid(sprite_valid),.sprite_frame(sprite_frame),
        .sprite_x(sprite_x),.sprite_y(sprite_y));
    integer checks=0,pixels=0,misses=0;
    task ck(input logic ok,input string msg);
        begin checks=checks+1; if(ok!==1'b1) $fatal(1,"%s h=%0d v=%0d frame=%0d",msg,h,v,frame_id); end
    endtask
    function automatic [23:0] expand(input [7:0] c);
        integer r,g,b;
        begin r=(c>>5)&7; g=(c>>2)&7; b=c&3;
            expand={8'(r*32+r*4+r/2),8'(g*32+g*4+g/2),8'(b*85)};
        end
    endfunction
    task tick; begin @(posedge clk); #1; @(negedge clk); #1; end endtask
    task frame_check(input logic color,input [26:0] fbase,input [7:0] fp0,input [7:0] fp1,
                     input [15:0] epoch,input logic invalid,input integer count,input logic change_mid);
        integer i,x,y,ix,iy,index,miss_kind;
        reg inside_image,miss,sticky,sprite_hit;
        reg [25:0] expected_addr;
        reg [15:0] expected_word;
        reg [7:0] expected_color;
        reg [23:0] expected_rgb;
        begin
            sticky=0; #1;
            for(i=0;i<count;i=i+1) begin
                x=i%800; y=i/800; ix=x-64; iy=y-112;
                inside_image=x>=64&&x<576&&y>=112&&y<368;
                ck(h==x&&v==y,"raster position");
                ck(frame_start==(i==0),"frame start exactly once");
                if(change_mid && i==150000) begin
                    mode=0; base=27'h3ffe000; p0=8'h03; p1=8'hfc;
                end
                index=color?(iy*256+ix/2):(iy*32+ix/16);
                expected_addr=fbase+index;
                // Independent deterministic distinct byte/bit pattern.
                expected_word=(index*16'h9e37)^16'h936a;
                word_tag=expected_addr; word_frame=epoch; word_data=expected_word; word_valid=inside_image;
                sprite_valid=0; sprite_frame=epoch; sprite_x=x; sprite_y=y; sprite_pixel=8'hd6;
                miss=0; sprite_hit=0;
                if(inside_image) begin
                    // Single missing pixel, wrong address pixel, old frame
                    // with same address, then valid recovery without x drift.
                    miss_kind=(ix==7&&iy==0)?1:(ix==8&&iy==0)?2:(ix==9&&iy==0)?3:0;
                    if(miss_kind==1) word_valid=0;
                    if(miss_kind==2) word_tag=word_tag+1;
                    if(miss_kind==3) word_frame=epoch-1;
                    miss=miss_kind!=0 && !invalid;
                    // A valid tagged sprite overrides only this pixel;
                    // stale coordinate/frame may not change compositing.
                    if(iy==1&&(ix==4||ix==5||ix==6)) begin
                        sprite_valid=1;
                        if(ix==5) sprite_x=x-1;
                        if(ix==6) sprite_frame=epoch-1;
                        sprite_hit=ix==4;
                    end
                    // Correct sprite may overlay missing background; retain miss.
                    if(ix==7 && iy==0) begin sprite_valid=1; sprite_hit=1; end
                end else if(x==63&&y==112) begin sprite_valid=1; end
                #1;
                ck(word_needed==(inside_image&&!invalid),"pixel buffer lookup qualification");
                if(inside_image&&!invalid) begin
                    ck(word_addr===expected_addr,"word address at raster coordinate");
                    ck(active_base==fbase[25:0] && active_mode==color && frame_id==epoch,"latched configuration");
                end else ck(word_addr==0,"no address outside active valid image");
                expected_color=color?((ix&1)?expected_word[7:0]:expected_word[15:8]):
                    (expected_word[ix&15]?fp1:fp0);
                ck(background_opaque===(inside_image&&!invalid&&!miss&&expected_color!=0),
                   "background opacity independent of sprite and stale/missing data");
                expected_rgb=24'h0;
                if(inside_image&&!invalid) begin
                    if(sprite_hit) expected_rgb=expand(sprite_pixel);
                    else if(!miss) expected_rgb=expand(expected_color);
                    pixels=pixels+1;
                end
                if(miss) begin sticky=1; misses=misses+1; end
                tick;
                ck(hs==!(x>=656&&x<752)&&vs==!(y>=490&&y<492),"sync aligned");
                ck(de==(x<640&&y<480),"DE aligned");
                ck(rgb===expected_rgb,"RGB at original raster coordinate");
                ck(pixel_miss===miss,"missing pixel diagnostic aligned");
                ck(underflow===sticky,"sticky per-frame underflow");
                ck(config_error===invalid && frame_id==epoch,"frame configuration/error");
            end
        end
    endtask
    initial begin
        tick; ck({hs,vs,de,rgb,pixel_miss,underflow}=={3'b110,24'b0,2'b00},"reset outputs");
        rst=0;
        frame_check(1,27'h3ff0000,8'h1c,8'he3,1,0,420000,1);
        // new mono configuration was requested halfway through the old frame
        frame_check(0,27'h3ffe000,8'h03,8'hfc,2,0,420000,0);
        // Overflow even though starting address itself fits 26 bits.
        mode=1; base=27'h3ffff00;
        frame_check(1,27'h3ffff00,8'h03,8'hfc,3,1,150000,0);
        // Reset in active image, then bit26 set independently.
        rst=1; tick; ck(h==0&&v==0&&rgb==0&&!word_needed&&!underflow,"reset in active image");
        rst=0; base=27'h4000000;
        frame_check(1,27'h4000000,8'h03,8'hfc,1,1,91000,0);
        ck(pixels==262144 && misses==6,"two full images and exact misses");
        $display("PASS tagged scanout %0d checks, %0d image pixels, %0d injected misses",checks,pixels,misses); $finish;
    end
    initial begin #15000000; $fatal(1,"scanout timeout"); end
endmodule
