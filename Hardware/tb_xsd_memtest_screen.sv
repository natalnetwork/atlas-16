`timescale 1ns/1ps
module tb_xsd_memtest_screen;
    reg pix=0,rst=1;always #20 pix=~pix;
    reg [246:0] snapshot=0;
    wire snap,hs,vs,de;
    wire [23:0] rgb;
    wire [9:0] h,v;
    atlas_xsd_memtest_screen dut(.pix_clk(pix),.pix_rst(rst),.snapshot(snapshot),.snapshot_request(snap),
        .hs(hs),.vs(vs),.de(de),.rgb(rgb),.hcount(h),.vcount(v));
    integer checks=0,x,y,requests=0,painted=0;
    logic [319:0] line;
    task ck(input logic good,input string msg);begin checks=checks+1;if(good!==1'b1)$fatal(1,"%s x=%0d y=%0d",msg,x,y);end endtask
    initial begin
        snapshot={3'd3,2'd2,26'h1234567,32'h10000000,32'h08000000,32'h00000003,
            26'h0123456,16'ha5a5,16'hffff,2'd0,26'h3fedcba,16'h0f81,16'h1234,2'd3};
        repeat(3)@(negedge pix);rst=0;
        #1;
        line=dut.textline(2);ck(line[319-:168]==" STATE: DONE - ERRORS","state text");
        line=dut.textline(3);ck(line[319-:104]==" PATTERN: 3/4","pattern text");
        line=dut.textline(4);ck(line[319-:184]==" WORD ADDRESS: 01234567","address text");
        line=dut.textline(7);ck(line[319-:176]==" ERRORS:      00000003","error count");
        line=dut.textline(9);ck(line[319-:272]==" FIRST WORD:  00123456  PATTERN: 1","first failure text");
        line=dut.textline(10);ck(line[319-:240]==" EXPECTED: A5A5   ACTUAL: FFFF","first expected/actual");
        line=dut.textline(12);ck(line[319-:272]==" LAST WORD:   03FEDCBA  PATTERN: 4","last failure text");
        line=dut.textline(13);ck(line[319-:240]==" EXPECTED: 0F81   ACTUAL: 1234","last expected/actual");
        for(y=0;y<525;y=y+1)for(x=0;x<800;x=x+1)begin
            @(posedge pix);ck(h==x&&v==y,"exact raster");
            if(snap)begin requests=requests+1;ck(x==0&&y==480,"snapshot blanking only");end
            #1;ck(hs===!(x>=656&&x<752)&&vs===!(y>=490&&y<492)&&de===(x<640&&y<480),"sync and data enable");
            if(x>=640||y>=480)ck(rgb==0,"black blanking");
            else if(rgb!=24'h102030)painted=painted+1;
            // Glyph A first row mask 01110: leftmost pixel blank, second cyan.
            if(y==2&&x==18)ck(rgb==24'h102030,"glyph leading space");
            if(y==2&&x==20)ck(rgb==24'h4fd8ff,"title glyph lit");
            if(y==260&&x==527)ck(rgb==24'h40a8ff,"write bar full");
            if(y==310&&x==271)ck(rgb==24'h50d890,"verify bar half");
            if(y==310&&x==272)ck(rgb==24'h304050,"verify bar stops");
        end
        ck(requests==1&&painted>10000,"visible text and progress");
        $display("PASS XSD HDMI screen %0d checks, exact raster, hex text, glyphs and progress bars",checks);$finish;
    end
    initial begin #20000000;$fatal(1,"screen timeout");end
endmodule
