// Real loader/cache/compositor, independent burst pattern, two full
// rasters with descriptor update between frames. No FPGA timing claim.
`timescale 1ns/1ps
module tb_atlas_sprite_pipeline;
    reg sys=0,pix=0,sr=1,pr=1,wr=0;
    always #10 sys=~sys;always #20 pix=~pix;
    reg[6:0] ra=0;reg[15:0] wd=0;
    reg[9:0] h=0,v=0;
    reg[15:0] frame=0;
    wire fs=!pr&&h==0&&v==0;
    always@(posedge pix)begin
        if(pr)begin h<=0;v<=0;frame<=0;end
        else begin
            if(fs)frame<=frame+1;
            if(h==799)begin h<=0;v<=v==524 ? 0 : v+1;end
            else h<=h+1;
        end
    end
    wire req_valid,rsp_ready,valid,sys_fault,deadline_miss;
    wire bg_opaque=h[0];
    wire[25:0] req_addr;
    wire[5:0] req_len;
    wire[7:0] pixel;
    wire[15:0] tag,tile_errors;
    wire[9:0] sx,sy;
    reg pending=0;reg[25:0] addr;reg[5:0] left;
    integer tick=0,reqs=0,beats=0,checks=0,hits=0,i,j,x,y,n,dx,dy,tx,ty,base;
    reg found;
    reg[7:0] expected;
    reg[15:0] w;
    wire req_ready=!pending&&tick%5!=0;
    wire rsp_valid=pending&&tick%7!=0;
    wire rsp_last=left==1;
    function automatic[15:0] word_pattern(input[25:0] a);
        word_pattern={8'(a[7:0]^8'h55),8'(a[7:0]^8'haa)};
    endfunction
    wire[15:0] rsp_data=word_pattern(addr);
    atlas_sprite_pipeline dut(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
        .reg_addr(ra),.reg_wdata(wd),.reg_write(wr),.frame_start(fs),.frame_id(frame),
        .active_mode(1'b1),.config_error(1'b0),.hcount(h),.vcount(v),.background_opaque(bg_opaque),
        .sprite_valid(valid),.sprite_pixel(pixel),.sprite_frame(tag),.sprite_x(sx),.sprite_y(sy),
        .sys_fault(sys_fault),.deadline_miss(deadline_miss),.tile_errors(tile_errors),
        .mem_req_valid(req_valid),.mem_req_ready(req_ready),.mem_req_addr(req_addr),.mem_req_len(req_len),
        .mem_rsp_valid(rsp_valid),.mem_rsp_ready(rsp_ready),.mem_rsp_data(rsp_data),.mem_rsp_error(1'b0),.mem_rsp_last(rsp_last));
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s frame=%0d h=%0d v=%0d",msg,frame,h,v);end
    endtask
    always@(posedge sys)begin
        if(sr)begin tick=0;pending<=0;left<=0;end
        else begin
            tick=tick+1;
            if(req_valid&&req_ready)begin pending<=1;addr<=req_addr;left<=req_len;reqs=reqs+1;end
            if(rsp_valid&&rsp_ready)begin
                beats=beats+1;
                if(rsp_last)begin pending<=0;left<=0;end
                else begin addr<=addr+1;left<=left-1;end
            end
        end
    end
    task reg_write(input[6:0] a,input[15:0]d);
        begin @(negedge sys);ra=a;wd=d;wr=1;@(posedge sys);@(negedge sys);wr=0;end
    endtask
    // Test layout: sprite0 and sprite1 overlap at image origin, others
    // distributed across 16-pixel tiles; odd sprites behind nonzero bg,
    // flip bits derived from sprite number. Sprite0 X changes NEXT frame.
    function automatic integer xoff(input integer s,input integer f);
        if(s==0)xoff=f==1?0:32;
        else if(s==1)xoff=8;
        else xoff=s*16;
    endfunction
    function automatic integer yoff(input integer s);
        yoff=s<2?0:32;
    endfunction
    function automatic[3:0] fl(input integer s);
        fl={s[0],s[1],s[0],1'b1};
    endfunction
    always@(negedge pix)if(!pr&&frame!=0)begin
        found=0;expected=0;
        if(h>=64&&h<576&&v>=112&&v<368)begin
            x=int'(h)-64;y=int'(v)-112;
            for(n=0;n<16;n=n+1)begin
                dx=x-xoff(n,int'(frame));dy=y-yoff(n);
                if(!found&&dx>=0&&dx<16&&dy>=0&&dy<16&&(!(n%2)||!bg_opaque))begin
                    tx=(n%2)?15-dx:dx;ty=((n/2)%2)?15-dy:dy;
                    base=32'h100000+n*128+ty*8+tx/2;
                    w=word_pattern(26'(base));
                    if((tx%2?w[7:0]:w[15:8])!=0)begin expected=tx%2?w[7:0]:w[15:8];found=1;end
                end
            end
        end
        ck(valid==found,"exact sprite presence");
        if(found)begin
            ck(pixel===expected&&tag==frame&&sx==h&&sy==v,"composited pixel exact lookahead tag");
            hits=hits+1;
        end
        ck(!sys_fault&&!deadline_miss&&tile_errors==0,"no sprite/cache/protocol deadline fault");
    end
    initial begin
        repeat(4)@(negedge sys);sr=0;
        // Hold pixel reset during initial register programming.
        for(i=0;i<16;i=i+1)begin
            reg_write(7'(i*8),16'(xoff(i,1)));reg_write(7'(i*8+1),16'(yoff(i)));
            reg_write(7'(i*8+2),16'(32'h100000+i*128));reg_write(7'(i*8+3),16'h0010);
            reg_write(7'(i*8+4),{12'b0,fl(i)});reg_write(7'(i*8+5),0);
        end
        @(negedge pix);pr=0;
        wait(req_valid);reg_write(0,32); // current snapshot retained, next frame updates
        wait(frame==2&&h==799&&v==524);@(negedge pix);
        ck(reqs==256&&beats==4096&&hits>3000,"all 16 tiles each of two frames");
        $display("PASS sprite frame pipeline %0d checks %0d sprite pixels req=%0d beats=%0d",checks,hits,reqs,beats);$finish;
    end
    initial begin #35000000;$fatal(1,"sprite full frame timeout");end
endmodule
