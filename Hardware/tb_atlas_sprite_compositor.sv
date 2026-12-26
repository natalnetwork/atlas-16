`timescale 1ns/1ps
module tb_atlas_sprite_compositor;
    reg enabled=1,color_mode=1,bg_opaque=0;
    reg[9:0] h=64,v=112;
    reg[15:0] frame=1,tag=1,present=0;
    reg[16*9-1:0] xs=0;
    reg[16*8-1:0] ys=0,keys=0;
    reg[16*4-1:0] flags=0;
    wire[16*7-1:0] index;
    wire[16*16-1:0] words;
    wire valid;
    wire[7:0] pixel;
    wire[15:0] sprite_frame;
    wire[9:0] sx,sy;
    atlas_sprite_compositor dut(.enabled(enabled),.color_mode(color_mode),.background_opaque(bg_opaque),
        .hcount(h),.vcount(v),.frame_id(frame),.cache_frame(tag),.present(present),
        .sprite_xs(xs),.sprite_ys(ys),.sprite_flags(flags),.sprite_keys(keys),
        .tile_index(index),.tile_words(words),.valid(valid),.pixel(pixel),
        .sprite_frame(sprite_frame),.pixel_x(sx),.pixel_y(sy));
    function automatic [15:0] wt(input integer spr,input integer off);
        wt={8'(spr*17+off*2+1),8'(spr*17+off*2+2)};
    endfunction
    generate for(genvar g=0;g<16;g=g+1)begin:c
        assign words[g*16+:16]=wt(g,int'(index[g*7+:7]));
    end endgenerate
    integer checks=0,i,x,y,fx,fy,off;
    reg[15:0] w;
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s x=%0d y=%0d",msg,h,v);end
    endtask
    task set_sprite(input integer n,input[8:0] x0,input[7:0]y0,input[3:0]f,input[7:0]key);
        begin present[n]=1;xs[n*9+:9]=x0;ys[n*8+:8]=y0;flags[n*4+:4]=f;keys[n*8+:8]=key;end
    endtask
    initial begin
        #1;ck(!valid,"absent tiles transparent");
        set_sprite(0,0,0,1,0);
        for(fx=0;fx<2;fx=fx+1)for(fy=0;fy<2;fy=fy+1)begin
            flags[3:0]=4'(1+2*fx+4*fy);
            for(y=0;y<16;y=y+1)for(x=0;x<16;x=x+1)begin
                h=10'(64+x);v=10'(112+y);#1;
                off=(fy?15-y:y)*8+(fx?15-x:x)/2;w=wt(0,off);
                // Key zero may match deterministic pattern on some offsets.
                ck(index[6:0]==off,"exact flip and tile word index");
                ck(pixel===(((fx?15-x:x)%2)?w[7:0]:w[15:8]) || !valid,"exact high-low byte order");
                if(((fx?15-x:x)%2?w[7:0]:w[15:8])!=0)ck(valid&&sprite_frame==frame&&sx==h&&sy==v,"exact tagged hit");
                else ck(!valid,"zero key transparent");
            end
        end
        h=64;v=112;flags[3:0]=1;keys[7:0]=1;#1;ck(!valid,"transparent key");
        set_sprite(1,0,0,1,0);#1;ck(valid&&pixel==18,"lower-priority unoccluded");
        keys[7:0]=0;#1;ck(valid&&pixel==1,"sprite zero highest");
        flags[3:0]=9;bg_opaque=1;#1;ck(valid&&pixel==18,"behind sprite skipped with opaque bg");
        bg_opaque=0;#1;ck(valid&&pixel==1,"behind sprite shows on bg zero");
        present=0;set_sprite(15,511,255,1,255);h=575;v=367;#1;
        ck(valid&&pixel==0,"right bottom clipped pixel"); // wt(15,0)=0, key adjusted below
        h=64;v=112;#1;ck(!valid,"no wrap to top-left");
        h=576;v=367;#1;ck(!valid,"right edge outside image");
        h=575;v=368;#1;ck(!valid,"bottom edge outside image");
        h=575;v=367;tag=2;#1;ck(!valid,"stale frame transparent");
        tag=1;color_mode=0;#1;ck(!valid,"monochrome sprite inert");
        color_mode=1;enabled=0;#1;ck(!valid,"disabled sprite inert");
        enabled=1;present=0;h=64;v=112;
        for(i=0;i<16;i=i+1)set_sprite(i,0,0,1,255);
        // Highest eligible sprite is deterministic through all 16.
        for(i=0;i<16;i=i+1)begin #1;ck(valid&&pixel==8'(i*17+1),"all priorities");present[i]=0;end
        #1;ck(!valid,"all tiles removed");
        $display("PASS sprite compositor %0d checks",checks);$finish;
    end
endmodule
