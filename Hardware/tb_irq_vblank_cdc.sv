`timescale 1ns/1ps
module tb_irq_vblank_cdc #(parameter integer SYS_HALF=10,PIX_HALF=26);
    reg sys=0,pix=0,sr=1,pr=1,vstart=0;
    always #(SYS_HALF) sys=~sys;
    always #(PIX_HALF) pix=~pix;
    wire pulse;
    atlas_irq_vblank dut(.sys_clk(sys),.sys_rst(sr),.pixel_clk(pix),.pixel_rst(pr),
        .vblank_start(vstart),.irq_event(pulse));
    integer emitted=0,received=0,checks=0,i,before_count;
    reg prior_pulse=0;
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s sent=%0d got=%0d",msg,emitted,received);end
    endtask
    always @(posedge sys) if(!sr) begin
        ck(!(pulse&&prior_pulse),"one-cycle event");prior_pulse<=pulse;
        if(pulse)received=received+1;
    end else prior_pulse<=0;
    task send;
        begin @(negedge pix);vstart=1;@(posedge pix);emitted=emitted+1;
            @(negedge pix);vstart=0;repeat(6)@(negedge sys);
            ck(received==emitted,"each slow event delivered exactly once");end
    endtask
    initial begin
        repeat(4)@(negedge sys);sr=0;repeat(3)@(negedge pix);pr=0;
        repeat(8)@(negedge sys);ck(received==0,"no startup pulse");
        for(i=0;i<21;i=i+1)begin send;repeat(i%4+2)@(negedge pix);end
        before_count=received;
        // Both domains share board reset, release at separate edges.
        @(negedge pix);pr=1;@(negedge sys);sr=1;
        repeat(3)@(negedge sys);sr=0;repeat(3)@(negedge pix);pr=0;
        repeat(8)@(negedge sys);ck(received==before_count,"no reset-induced phantom pulse");
        repeat(5)send;
        $display("PASS IRQ VBlank CDC %0d checks %0d events sys=%0d pix=%0d",checks,received,SYS_HALF,PIX_HALF);$finish;
    end
    initial begin #100000;$fatal(1,"VBlank CDC timeout");end
endmodule
