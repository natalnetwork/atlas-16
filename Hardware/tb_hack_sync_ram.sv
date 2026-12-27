// Exercise the synchronous embedded RAM contract and pixel lookahead on
// the actual modules, including every CPU RAM/framebuffer word.
`timescale 1ns/1ps
module tb_hack_sync_ram;
    reg clk=0,pixel_clk=0,rst=1,write_en=0;
    always #10 clk=~clk;
    always #20 pixel_clk=~pixel_clk;
    reg [15:0] address=0,data_in=0;
    wire [15:0] data_out,fb_data;
    wire [12:0] fb_addr;
    wire [23:0] rgb;
    wire hs,vs,de;
    wire [9:0] x,y;
    reg scan_rst=1;
    hack_ram #(.SYNC_READ(1)) dut(
        .clk(clk),.fb_rd_clk(pixel_clk),.rst(rst),.hack_plus(1'b1),
        .address(address),.data_in(data_in),.write_en(write_en),.data_out(data_out),
        .keyboard_in(16'h0061),.fb_addr(),.fb_data(),.fb_write(),
        .fb_rd_addr(fb_addr),.fb_rd_data(fb_data),.per_addr(),.per_data(),.per_write(),.per_read(16'h1234));
    vga_ctrl_a #(.SYNC_FB_READ(1)) scan(
        .clk_25mhz(pixel_clk),.rst(scan_rst),.fb_rd_addr(fb_addr),.fb_rd_data(fb_data),
        .hsync(hs),.vsync(vs),.de(de),.hdmi_d(rgb),.hcount(x),.vcount(y));
    integer checks=0,i,px,py,word_addr;
    reg [15:0] word_value;
    reg [23:0] want;
    function [15:0] pattern(input [15:0] a);
        pattern=(a*16'hd39b)^16'h5aa7;
    endfunction
    task ck(input logic ok,input string msg);
        checks=checks+1;
        if(ok!==1'b1)$fatal(1,"%s: addr=%h x=%d y=%d",msg,address,x,y);
    endtask
    initial begin
        repeat(2) @(negedge clk);rst=0;
        for(i=0;i<24576;i=i+1)begin
            @(negedge clk);address=i;data_in=pattern(i);write_en=1;
        end
        @(negedge clk);write_en=0;
        for(i=0;i<24576;i=i+1)begin
            address=i;
            @(posedge clk);#1;ck(data_out===pattern(i),"all CPU reads after fetch edge");
            @(negedge clk);
        end
        address=5; @(posedge clk);#1;
        ck(data_out===pattern(5),"registered word");
        #1;address=6;#1;ck(data_out===pattern(5),"read output holds between edges");
        @(posedge clk);#1;ck(data_out===pattern(6),"new word on edge");
        address=16'h6000;#1;ck(data_out===16'h0061,"keyboard still combinational");
        address=16'h6200;#1;ck(data_out===16'h1234,"MMIO still combinational");
        @(negedge pixel_clk);scan_rst=0;
        for(i=0;i<420000;i=i+1)begin
            px=i%800;py=i/800;want=0;
            if(px>=64&&px<576&&py>=112&&py<368)begin
                word_addr=16384+(py-112)*32+(px-64)/16;
                word_value=pattern(word_addr);
                want=word_value[(px-64)%16]?24'hffffff:0;
            end
            @(posedge pixel_clk);#1;
            ck(rgb===want,"exact pixel including word and line transitions");
            ck(hs===!(px>=656&&px<752)&&vs===!(py>=490&&py<492)&&de===(px<640&&py<480),"sync aligned");
        end
        $display("PASS synchronous RAM and full classic frame: %0d checks",checks);
        $finish;
    end
endmodule
