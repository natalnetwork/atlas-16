`timescale 1ns/1ps
module tb_atlas_720_classic_scanout;
    reg pixel_clk=0,pixel_rst=1;always #7 pixel_clk=~pixel_clk;
    wire [12:0] fb_rd_addr;
    reg [15:0] fb_rd_data=0;
    wire [10:0] hcount;
    wire [9:0] vcount;
    wire hs,vs,de;wire [23:0] rgb;
    atlas_720_classic_scanout dut(.*);
    function automatic [15:0] pattern(input [12:0] a);
       pattern={a[4:0],a[12:8],6'b101101}^{a[7:0],a[12:5]};
    endfunction
    // Synchronous screen read, not an async LUT approximation.
    always @(posedge pixel_clk)fb_rd_data<=pattern(fb_rd_addr);
    integer checks=0,x,y,f,sx,sy,image_pixels=0;
    reg [15:0] w;reg pix;
    reg [26:0] exp0=0,exp1=0,exp2=0;
    task ck(input logic value,input string msg);
      if(value!==1'b1)$fatal(1,"%s h=%0d v=%0d",msg,hcount,vcount);else checks=checks+1;
    endtask
    initial begin
      repeat(4)@(posedge pixel_clk);#1;ck(!de&&rgb==0&&hcount==0&&vcount==720,"reset blank");
      @(negedge pixel_clk);pixel_rst=0;
      for(f=0;f<750;f=f+1)begin
       y=(f+720)%750;
       for(x=0;x<1650;x=x+1)begin
        @(posedge pixel_clk);ck(hcount==x&&vcount==y,"exact 720p raster");pix=0;
        if(x>=128&&x<1152&&y>=104&&y<616)begin
          sx=(x-128)/2;sy=(y-104)/2;
          ck(fb_rd_addr==sy*32+sx/16,"exact original Hack word address");
          w=pattern(13'(sy*32+sx/16));pix=w[sx%16];image_pixels=image_pixels+1;
        end else ck(fb_rd_addr==0,"outside image has deterministic safe address");
        exp2=exp1;exp1=exp0;exp0={x>=1390&&x<1430,y>=725&&y<730,x<1280&&y<720,{24{pix}}};
        #1;ck({hs,vs,de,rgb}===exp2,"pixel and sync two-cycle latency");
       end
      end
      ck(image_pixels==524288,"exact 2x 512x256 image");
      @(negedge pixel_clk);pixel_rst=1;@(posedge pixel_clk);#1;
      ck(!de&&rgb==0&&hcount==0&&vcount==720,"in-flight reset");
      $display("PASS native 720p Classic scanout %0d checks %0d image pixels",checks,image_pixels);$finish;
    end
    initial begin #40000000;$fatal(1,"classic raster timeout");end
endmodule
