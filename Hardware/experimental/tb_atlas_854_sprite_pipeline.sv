`timescale 1ns/1ps
// Actual source-rational lookahead, sprite loader/cache/compositor,
// actual graphics scanout. Tile memory fixture, not DDR physical test.
module tb_atlas_854_sprite_pipeline #(parameter ATOMIC=0);
    reg sys=0,pix=0,sr=1,pr=1,wr=0;
    always #10 sys=~sys;always #6.734 pix=~pix;
    reg [6:0] ra=0;reg [15:0] wd=0;
    wire [10:0] h;
    wire [9:0] v,x_now,x_look;
    wire [8:0] y_now,y_look;
    wire [15:0] frame;
    wire fs,current_valid,look_valid;
    wire [25:0] word_addr;
    wire req_valid,rsp_ready,valid,sys_fault,deadline_miss,bg_opaque;
    wire [25:0] req_addr;
    wire [5:0] req_len;
    wire [7:0] pixel,r,g,b;
    wire [15:0] tag,tile_errors;
    wire [9:0] sx,sy;
    reg pending=0;reg [25:0] addr;reg [5:0] left;
    integer tick=0,reqs=0,beats=0,checks=0,hits=0,i,n,dx,dy,tx,ty,base,x,y;
    reg found;reg [7:0] expected,bg;
    reg [15:0] w;
    wire req_ready=!pending&&tick%5!=0;
    wire rsp_valid=pending&&tick%7!=0;
    wire rsp_last=left==1;
    function automatic [15:0] word_pattern(input [25:0] a);
        word_pattern={8'(a[7:0]^8'h55),8'(a[7:0]^8'haa)};
    endfunction
    function automatic [23:0] rgb332(input [7:0] c);
        rgb332={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    wire [15:0] rsp_data=word_pattern(addr);
    atlas_854_scanout scan(.pixel_clk(pix),.pixel_rst(pr),.fb_base(27'd0),
      .hcount(h),.vcount(v),.frame_start(fs),.frame_id(frame),.active_base(),.config_error(),
      .source_x(x_now),.source_y(y_now),.source_floor(),.source_row_base(),.source_release(),
      .word_needed(current_valid),.word_addr(word_addr),.look_needed(look_valid),.look_addr(),
      .look_x(x_look),.look_y(y_look),.look_index(),.look_frame(),
      .word_valid(1'b1),.word_tag(word_addr),.word_frame(frame),.word_data(16'h0001),
      .sprite_valid(valid),.sprite_frame(tag),.sprite_x(sx),.sprite_y(sy[8:0]),.sprite_pixel(pixel),
      .hsync(),.vsync(),.de(),.r(r),.g(g),.b(b),.underflow(),.pixel_miss(),.background_opaque(bg_opaque));
    atlas_sprite_pipeline #(.NATIVE_854(1),.CURSOR_ATOMIC(ATOMIC)) dut(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
      .reg_addr(ra),.reg_wdata(wd),.reg_write(wr),.cursor_disable(1'b0),.frame_start(fs),.frame_id(frame),
      .active_mode(1'b1),.config_error(1'b0),.hcount(x_now),.vcount({1'b0,y_now}),.background_opaque(bg_opaque),
      .native_current_valid(current_valid),.native_look_valid(look_valid),.native_look_x(x_look),.native_look_y({1'b0,y_look}),
      .native_first_active(h==0&&v==0),
      .sprite_valid(valid),.sprite_pixel(pixel),.sprite_frame(tag),.sprite_x(sx),.sprite_y(sy),
      .sys_fault(sys_fault),.deadline_miss(deadline_miss),.tile_errors(tile_errors),
      .mem_req_valid(req_valid),.mem_req_ready(req_ready),.mem_req_addr(req_addr),.mem_req_len(req_len),
      .mem_rsp_valid(rsp_valid),.mem_rsp_ready(rsp_ready),.mem_rsp_data(rsp_data),.mem_rsp_error(1'b0),.mem_rsp_last(rsp_last));
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s frame=%0d h=%0d v=%0d source=%0d,%0d",msg,frame,h,v,x_now,y_now);end
    endtask
    always@(posedge sys)begin
        if(sr)begin tick=0;pending<=0;left<=0;end
        else begin
            tick=tick+1;
            if(req_valid&&req_ready)begin
                ck(req_addr>=26'h100000&&req_addr<26'h100800&&req_len==16,"tile burst address");
                pending<=1;addr<=req_addr;left<=req_len;reqs=reqs+1;
            end
            if(rsp_valid&&rsp_ready)begin
                beats=beats+1;
                if(rsp_last)begin pending<=0;left<=0;end
                else begin addr<=addr+1;left<=left-1;end
            end
        end
    end
    task reg_write(input [6:0] a,input [15:0] d);
        begin @(negedge sys);ra=a;wd=d;wr=1;@(posedge sys);@(negedge sys);wr=0;end
    endtask
    function automatic integer xpos(input integer s,input integer f);
        if(s==0)xpos=f==1?0:32;
        else if(s==1)xpos=8;
        else if(s==15)xpos=846;
        else xpos=600+(s-2)*16;
    endfunction
    function automatic integer ypos(input integer s);
        if(s<2)ypos=0;else if(s==15)ypos=474;else ypos=32;
    endfunction
    function automatic [3:0] flags(input integer s);
        flags={s[0],s[1],s[0],1'b1};
    endfunction
    always @(posedge pix)if(!pr&&frame!=0)begin
        found=0;expected=0;bg=0;
        if(h<1280&&v<720)begin
            x=h*427/640;y=v*2/3;
            ck(x_now==x&&y_now==y,"actual rational source coordinate");
            bg=x%2;expected=bg;
            for(n=0;n<16;n=n+1)begin
                dx=x-xpos(n,int'(frame));dy=y-((ATOMIC&&n==0&&frame==2)?16:ypos(n));
                if(!found&&dx>=0&&dx<16&&dy>=0&&dy<16&&(!(n%2)||!bg))begin
                    tx=(n%2)?15-dx:dx;ty=((n/2)%2)?15-dy:dy;
                    base=32'h100000+n*128+ty*8+tx/2;
                    w=word_pattern(26'(base));
                    if((tx%2?w[7:0]:w[15:8])!=0)begin expected=tx%2?w[7:0]:w[15:8];found=1;end
                end
            end
        end
        ck(valid==found,"exact scaled sprite presence");
        if(found)begin
            ck(pixel===expected&&tag==frame&&sx==x_now&&sy==y_now,"sprite pixel/tag/coordinate with repeats");
            hits=hits+1;
        end
        ck(!sys_fault&&!deadline_miss&&tile_errors==0,"no sprite deadline/protocol fault");
        #1;ck({r,g,b}===rgb332(expected),"actual composited scaler pixel");
    end
    initial begin
        repeat(4)@(negedge sys);sr=0;
        for(i=0;i<16;i=i+1)begin
            reg_write(7'(i*8),16'(xpos(i,1)));reg_write(7'(i*8+1),16'(ypos(i)));
            reg_write(7'(i*8+2),16'(32'h100000+i*128));reg_write(7'(i*8+3),16'h0010);
            reg_write(7'(i*8+4),{12'b0,flags(i)});reg_write(7'(i*8+5),0);
        end
        if(ATOMIC)reg_write(6,16'hc016);
        @(negedge pix);pr=0;
        wait(req_valid);reg_write(0,32);
        if(ATOMIC)begin
            ck(dut.xs[9:0]==0&&dut.ys[8:0]==0,"shadow x remains invisible");
            reg_write(1,16);
            ck(dut.xs[9:0]==0&&dut.ys[8:0]==0,"shadow y remains invisible");
            reg_write(6,16'hc016);
        end
        wait(frame==2&&h==1649&&v==719);@(negedge pix);
        ck(reqs==256&&beats==4096&&hits>5000,"all 16 tiles per frame and visible overlay");
        $display("PASS native 854 sprite raster %0d checks %0d scaled sprite pixels req=%0d beats=%0d",checks,hits,reqs,beats);$finish;
    end
    initial begin #40000000;$fatal(1,"native sprite timeout");end
endmodule
