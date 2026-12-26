`timescale 1ns/1ps
module tb_video_diag_core;
    reg sys=0,pix=0,sr=1,pr=1;
    always #10 sys=~sys; always #20 pix=~pix;
    wire hs,vs,de,miss,good,sm,se,c0,c1;
    wire [23:0] rgb;
    wire [15:0] fid;
    wire [9:0] h,v;
    atlas_video_diag_core dut(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
        .mode_color(1'b1),.stress_enable(1'b1),.slow_enable(1'b1),
        .hs(hs),.vs(vs),.de(de),.rgb(rgb),.frame_id(fid),.hcount(h),.vcount(v),
        .pixel_miss(miss),.last_frame_good(good),.sticky_miss(sm),.sticky_error(se),
        .competitor0_seen(c0),.competitor1_seen(c1));
    integer x,y,checks=0,pixels=0;
    reg [7:0] tile;
    function automatic [23:0] expected(input [7:0] c);
        expected={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"%s h=%0d v=%0d",msg,h,v); end
    endtask
    initial begin
        repeat(4) @(posedge pix); @(negedge sys); sr=0; @(negedge pix); pr=0;
        for(y=0;y<525;y=y+1) for(x=0;x<800;x=x+1) begin
            @(posedge pix); ck(h==x&&v==y,"raster correct"); #1;
            ck(de===(x<640&&y<480)&&hs===!(x>=656&&x<752)&&vs===!(y>=490&&y<492),"sync/de");
            if(x>=64&&x<576&&y>=112&&y<368) begin
                tile=((y-112)/16)*16+(x-64)/32;
                ck(rgb===expected(tile)&&!miss,"all 256 tiles exact under contention"); pixels=pixels+1;
            end else ck(rgb===0&&!miss,"black border");
        end
        @(posedge pix); #1;
        ck(fid==2&&good&&!sm&&!se&&c0&&c1,"board LED diagnostic success");
        $display("PASS video diagnostic core %0d checks %0d image pixels",checks,pixels);
        $finish;
    end
    initial begin #18000000; $fatal(1,"diagnostic timeout"); end
endmodule
