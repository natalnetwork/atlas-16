`timescale 1ns/1ps
module tb_atlas_854_text_mode;
 localparam N=3604;
 reg sys_clk=0,pixel_clk=0,sys_rst=1,pixel_rst=1;
 always #10 sys_clk=~sys_clk;
 always #6.734006734 pixel_clk=~pixel_clk;
 reg stage_start=0,stage_put=0,stage_commit=0,stage_abort=0;
 reg [15:0] stage_data=0;
 wire stage_ready,put_ready,pending,reject,front_valid,front_bank;
 wire [11:0] stage_count;
 wire [10:0] hcount;wire [9:0] vcount;wire [9:0] source_x;wire [8:0] source_y;
 wire hs,vs,de;wire [7:0] r,g,b;
 atlas_854_text_mode #(.FONT_FILE("atlas_text8x14.hex")) dut(.*);
 reg [15:0] words_a[0:N-1],words_b[0:N-1];reg [7:0] independent_font[0:4095];
 integer checks=0,committed=0,shown=0,used=0,black_frames=0,frame_a=0,frame_b=0;
 integer fh,eh=0,ev=720,x,y,cx,cy,idx,pixel_count=0;reg [15:0] cell_word;
 reg [7:0] glyph,color;reg in_grid;
 reg [26:0] exp0=0,exp1=0,exp2=0;
 reg [7:0] rb,gb,bb;
 function automatic [7:0] pal(input integer k);begin
  case(k)
   0:pal=8'h00;1:pal=8'h02;2:pal=8'h10;3:pal=8'h12;
   4:pal=8'h80;5:pal=8'h82;6:pal=8'h94;7:pal=8'hb6;
   8:pal=8'h49;9:pal=8'h03;10:pal=8'h1c;11:pal=8'h1f;
   12:pal=8'he0;13:pal=8'he3;14:pal=8'hfc;15:pal=8'hff;
   default:pal=0;
  endcase
 end endfunction
 task ck(input logic yes,input string why);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s at %t raster=%0d,%0d shown=%0d",why,$time,eh,ev,shown);end endtask
 task sys_tick;begin @(posedge sys_clk);#0.001;end endtask
 task command(input integer op,input [15:0] value);begin
   @(negedge sys_clk);stage_start=(op==0);stage_put=(op==1);stage_commit=(op==2);stage_abort=(op==3);stage_data=value;
   sys_tick();@(negedge sys_clk);stage_start=0;stage_put=0;stage_commit=0;stage_abort=0;
 end endtask
 task frame(input integer n);begin
   wait(stage_ready);command(0,0);ck(put_ready&&stage_count==0,"stage starts");
   for(integer i=0;i<N;i=i+1)begin
     ck(put_ready,"stage ready each cell_word");command(1,n==1?words_a[i]:words_b[i]);ck(stage_count==i+1,"exact accepted cell_word count");
   end
   ck(!put_ready,"full buffer");command(1,16'hffff);ck(reject&&stage_count==N,"extra cell_word rejected");
   committed=n;command(2,0);ck(pending&&!stage_ready,"pending publication freezes writes");
   command(0,0);ck(pending&&reject,"start while pending rejected");
 end endtask
 initial begin
   $readmemh("cells-a.hex",words_a);$readmemh("cells-b.hex",words_b);
   $readmemh("independent-font.hex",independent_font);
   fh=$fopen("actual-frame.ppm","wb");ck(fh!=0,"frame file");$fwrite(fh,"P6\n1280 720\n255\n");
   repeat(6)sys_tick();@(negedge sys_clk);sys_rst=0;@(negedge pixel_clk);pixel_rst=0;
   ck(stage_ready,"ready after shared reset");command(0,0);command(1,16'h0f41);command(2,0);
   ck(reject&&!pending&&stage_count==1&&!front_valid,"partial commit not published");
   command(3,0);ck(stage_ready&&!pending,"abort releases stage");
   frame(1);wait(front_valid);wait(!pending);wait(vcount==10'd90&&hcount==11'd0);
   frame(2);wait(front_bank==0&&front_valid);wait(!pending);
   // Invalid, conflicting commands (start + commit) must not change front.
   @(negedge sys_clk);stage_start=1;stage_commit=1;sys_tick();
   ck(reject&&stage_ready&&!pending,"conflicting controls rejected");
   @(negedge sys_clk);stage_start=0;stage_commit=0;
   wait(frame_b==1);repeat(5)sys_tick();
   ck(frame_a==1&&frame_b==1&&black_frames>=1,"complete black and two exact visible frames");
   ck(pixel_count==921600,"real captured image size");$fclose(fh);
   $display("PASS real 854-text raster %0d checks, %0d captured pixels, %0d black frame(s), 2 complete published frames",checks,pixel_count,black_frames);$finish;
 end
 always @(posedge pixel_clk)begin
   if(pixel_rst)begin eh=0;ev=720;exp0=0;exp1=0;exp2=0;shown=0;end
   else begin
     ck(hcount==eh&&vcount==ev,"exact raster counters");
     x=eh*427/640;y=ev*2/3;
     if(eh<1280&&ev<720)ck(source_x==x&&source_y==y,"exact rational source mapping");
     if(eh==0&&ev==720)shown=committed;
     in_grid=eh<1280&&ev<720&&x>=3&&x<851&&y>=2&&y<478&&shown!=0;
     color=(eh<1280&&ev<720&&shown!=0)?8'h02:8'd0;
     if(in_grid)begin
       cx=(x-3)/8;cy=(y-2)/14;idx=cy*106+cx;
       cell_word=shown==1?words_a[idx]:words_b[idx];glyph=independent_font[cell_word[7:0]*16+(y-2)%14];
       color=glyph[7-((x-3)%8)]?pal(cell_word[11:8]):pal(cell_word[15:12]);
     end
     exp2=exp1;exp1=exp0;exp0={eh>=1390&&eh<1430,ev>=725&&ev<730,eh<1280&&ev<720,
      color[7:5],color[7:5],color[7:6],color[4:2],color[4:2],color[4:3],{4{color[1:0]}}};
     #0.001;ck({hs,vs,de,r,g,b}===exp2,"exact delayed RGB/sync pixel");
     // Output corresponds to two earlier edges; capture frame A output
     // starting after two active pixels, including its trailing two.
     if(shown==1&&de)begin $fwrite(fh,"%c%c%c",r,g,b);pixel_count=pixel_count+1;end
     if(eh==1279&&ev==719)begin
       if(shown==0)black_frames=black_frames+1;
       else if(shown==1)frame_a=frame_a+1;
       else if(shown==2)frame_b=frame_b+1;
     end
     if(eh==1649)begin eh=0;ev=ev==749?0:ev+1;end else eh=eh+1;
   end
 end
 initial begin #90000000;$fatal(1,"text raster timeout");end
endmodule
