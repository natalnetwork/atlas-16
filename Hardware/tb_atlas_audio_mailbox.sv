`timescale 1ns/1ps
module tb_atlas_audio_mailbox #(parameter integer SYS_HALF=10,AUDIO_HALF=41);
    reg sys=0,mclk=0,sr=1,ar=1,ready=0;
    always #(SYS_HALF)sys=~sys;
    always #(AUDIO_HALF)mclk=~mclk;
    reg[15:0] left=0;
    wire[15:0] out_l,out_r;
    wire valid;
    atlas_audio_mailbox dut(.sys_clk(sys),.sys_rst(sr),.mix_left(left),.mix_right(~left),
        .audio_clk(mclk),.audio_rst(ar),.sample_valid(valid),.sample_ready(ready),.sample_left(out_l),.sample_right(out_r));
    always @(posedge sys)if(sr)left<=0;else left<=left+16'd1;
    integer checks=0,i;
    reg[15:0] held,prior=0;
    task ck(input logic ok,input string msg);
        begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s",msg);end
    endtask
    initial begin
        repeat(3)@(negedge sys);sr=0;repeat(3)@(negedge mclk);ar=0;
        for(i=0;i<60;i=i+1)begin
            wait(valid);@(negedge mclk);held=out_l;
            ck(out_r===~out_l&&out_l>prior,"coherent captured pair in order");
            repeat(i%7+1)begin @(negedge mclk);ck(valid&&out_l==held&&out_r===~held,"held pair survives stall");end
            prior=held;ready=1;@(posedge mclk);@(negedge mclk);ready=0;
        end
        // Shared reset while request or response can be outstanding.
        @(negedge sys);sr=1;ar=1;repeat(3)@(negedge sys);sr=0;repeat(3)@(negedge mclk);ar=0;
        wait(valid);@(negedge mclk);ck(out_r===~out_l,"coherent pair after reset");
        $display("PASS audio pair CDC %0d checks sys=%0d audio=%0d",checks,SYS_HALF,AUDIO_HALF);$finish;
    end
    initial begin #1000000;$fatal(1,"audio CDC timeout");end
endmodule
