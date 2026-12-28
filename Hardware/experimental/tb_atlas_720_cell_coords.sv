`timescale 1ns/1ps
// Independent arithmetic reference for an exact native-grid video raster.
module tb_atlas_720_cell_coords;
 logic pixel_clk=0;always #5 pixel_clk=~pixel_clk;
 logic pixel_rst=1;
 wire [10:0] hcount;
 wire [9:0] vcount;
 wire frame_start,in_grid,hsync,vsync,de;
 wire [3:0] glyph_x;
 wire [4:0] glyph_y;
 wire [11:0] cell_addr;
 atlas_720_cell_coords dut(.*);
 integer checks=0,grid_pixels=0,rows=0,frames=0;
 task check(input logic condition,input string msg);
   checks=checks+1;
   if(condition!==1'b1)$fatal(1,"%s h=%0d v=%0d t=%t",msg,hcount,vcount,$time);
 endtask
 integer x,y,eh,ev;
 logic expected_grid,expected_hs,expected_vs,expected_de;
 initial begin
   repeat(3) @(posedge pixel_clk);
   #1;check(hcount==0&&vcount==720&&!de&&!hsync&&!vsync,"reset begins in blanking");
   @(negedge pixel_clk);pixel_rst=0;
   wait(hcount==0&&vcount==0);
   for(ev=0;ev<750;ev++)for(eh=0;eh<1650;eh++)begin
     @(posedge pixel_clk);
     check(hcount==eh&&vcount==ev,"raster counters");
     expected_grid=eh>=4&&eh<1276&&ev>=3&&ev<717;
     expected_hs=eh>=1390&&eh<1430;
     expected_vs=ev>=725&&ev<730;
     expected_de=eh<1280&&ev<720;
     check(in_grid==expected_grid,"native cell bounds");
     check(frame_start==(eh==0&&ev==720),"publish exactly start of blank");
     if(expected_grid)begin
       x=eh-4;y=ev-3;grid_pixels++;
       check(glyph_x==x%12&&glyph_y==y%21,"exact glyph offsets");
       check(cell_addr==(y/21)*106+x/12,"exact native cell word");
       if(eh==4&&glyph_y==0)rows++;
     end else check(cell_addr==0,"no address outside grid");
     if(frame_start)frames++;
     #1;check(hsync==expected_hs&&vsync==expected_vs&&de==expected_de,"registered sync alignment");
   end
   check(grid_pixels==1272*714&&rows==34&&frames==1,"full frame totals");
   @(negedge pixel_clk);pixel_rst=1;
   @(posedge pixel_clk);#1;check(hcount==0&&vcount==720&&!de,"repeat reset");
   $display("PASS native 720p cell grid %0d checks, %0d grid pixels, %0d rows",checks,grid_pixels,rows);
   $finish;
 end
 initial begin #20000000;$fatal(1,"timeout");end
endmodule
