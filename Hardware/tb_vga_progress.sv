`timescale 1ns/1ps
module tb_vga_progress #(parameter SYS_HALF=5, PIX_HALF=13);
    reg sys=0,pix=0,sr=1,pr=1,fs=0;
    always #(SYS_HALF) sys=~sys;
    always #(PIX_HALF) pix=~pix;
    reg [15:0] epoch=0;
    reg [9:0] h=0,v=0;
    wire valid;
    wire [15:0] actual_epoch;
    wire [8:0] floor;
    atlas_vga_progress dut(.pixel_clk(pix),.pixel_rst(pr),.frame_start(fs),.frame_id(epoch),
        .hcount(h),.vcount(v),.sys_clk(sys),.sys_rst(sr),
        .progress_valid(valid),.progress_frame(actual_epoch),.progress_floor(floor));
    integer checks=0,i;
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"%s actual frame=%h floor=%0d",msg,actual_epoch,floor); end
    endtask
    task pt; begin @(posedge pix); #1; end endtask
    task st; begin @(posedge sys); #1; end endtask
    task position(input [15:0] f,input [9:0] x,input [9:0] y);
        begin @(negedge pix); epoch=f; h=x; v=y; fs=0; pt; end
    endtask
    task verify(input [15:0] f,input [8:0] y);
        begin repeat(8) pt; repeat(8) st;
            ck(valid&&actual_epoch==f&&floor==y,"coherent watermark");
        end
    endtask
    initial begin
        repeat(4) pt; ck(!valid,"reset invalidates");
        // Pixel release first; coalesce progress while system still reset.
        @(negedge pix); pr=0;
        position(16'hffff,0,0); position(16'hffff,574,112);
        position(16'hffff,575,112); position(16'hffff,799,112);
        position(16'hffff,0,135);
        @(negedge sys); sr=0;
        verify(16'hffff,23);
        position(16'hffff,574,136); verify(16'hffff,24);
        position(16'hffff,575,136); verify(16'hffff,24);
        position(16'hffff,576,136); verify(16'hffff,25);
        position(16'hffff,0,367); verify(16'hffff,255);
        position(16'hffff,575,367); verify(16'hffff,255);
        position(16'hffff,576,367); verify(16'hffff,256);
        position(16'hffff,799,524); verify(16'hffff,256);
        // Renderer has old epoch at the frame_start edge with h/v reset.
        @(negedge pix); h=0; v=0; fs=1; pt;
        repeat(8) st; ck(actual_epoch==16'hffff && floor==256,"do not send backwards old frame");
        position(0,1,0); verify(0,0);
        position(0,1,111); verify(0,0);
        position(0,1,112); verify(0,0);
        // Changes faster than round trip can omit intermediate floors,
        // but the latest coherent pair must converge when source stabilizes.
        for(i=0;i<40;i=i+1) position(0,799,112+i);
        verify(0,40);
        // Reset both ends with an offer pending; old pair not reused.
        position(16'h1234,1,180);
        @(negedge sys); sr=1; pr=1; repeat(4) pt;
        ck(!valid,"shared reset during traffic");
        @(negedge sys); sr=0; repeat(6) st; ck(!valid,"no stale after sys restart");
        @(negedge pix); pr=0; epoch=1; h=1; v=0; fs=0; verify(1,0);
        $display("PASS VGA progress clocks %0d/%0d ns %0d checks",2*SYS_HALF,2*PIX_HALF,checks);
        $finish;
    end
    initial begin #100000; $fatal(1,"progress timeout"); end
endmodule
