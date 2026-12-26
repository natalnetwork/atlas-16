// Board-facing digital link with an abstract clock source. Exercise lost
// PLL lock while MCLK is stopped; no actual PLL/ADV7513 sink in this test.
`timescale 1ns/1ps
module tb_atlas_hdmi_audio_link #(parameter SYS_HALF=10,AUDIO_HALF=41);
    reg sys=0,mclk=0,osc=1,board_rst=1,locked=0;
    always #SYS_HALF sys=~sys;
    always #AUDIO_HALF if(osc)mclk=~mclk;
    reg [15:0] ml=16'h1234,mr=16'hfedc;
    wire out_mclk,bclk,lrclk,data,ready,fault;
    atlas_hdmi_audio_link dut(.sys_clk(sys),.board_rst(board_rst),.pll_mclk(mclk),.pll_locked(locked),
        .mix_left(ml),.mix_right(mr),.hdmi_mclk(out_mclk),.hdmi_sclk(bclk),.hdmi_lrclk(lrclk),.hdmi_i2s0(data),
        .clock_ready(ready),.fault_event(fault));
    integer checks=0,faults=0,decoded=0,pos=0;
    reg enabled=0,start=0,last_lr=1;
    reg [15:0] word_expected;
    task ck(input logic ok,input string msg);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s decoded=%0d pos=%0d",msg,decoded,pos);end endtask
    time last_sys_edge=0;
    always @(posedge sys)begin last_sys_edge=$time;if(!board_rst&&fault)faults=faults+1;end
    always @(posedge fault)begin #1;ck($time-last_sys_edge==1,"fault is system-clock registered, not an async lock edge");end
    always @(posedge mclk or negedge mclk)begin #1;ck(out_mclk===mclk,"forwarded MCLK not combinationally gated");end
    always @(posedge bclk) if(enabled)begin
        if(!start)begin if(!lrclk)begin start=1;last_lr=0;pos=0;end end
        else if(lrclk!=last_lr)begin ck(pos==32,"32 BCLK slot bits");last_lr=lrclk;pos=0;end
        if(start)begin
            word_expected=lrclk?mr:ml;
            if(pos==0||pos>16)ck(!data,"I2S one-bit delay and zero padding");
            else ck(data===word_expected[16-pos],"coherent fresh signed sample at physical link pins");
            pos=pos+1;decoded=decoded+1;
        end
    end
    task idle_check;
        begin #1;ck(!bclk&&lrclk&&!data,"link outputs idle during unlock or reset");end
    endtask
    initial begin
        #2;idle_check;repeat(4)@(negedge sys);board_rst=0;
        repeat(10)@(negedge sys);ck(!ready,"unlocked never qualifies");idle_check;
        @(negedge sys);locked=1;wait(ready);ck(!fault,"lock acquisition no fault");
        wait(dut.bridge.stream_started);@(negedge bclk); // accepted first data pair
        // Start scoreboard at next genuine left slot boundary.
        wait(lrclk);enabled=1;wait(decoded>=256);enabled=0;
        // Lose lock off both clock edges and stop MCLK completely.
        #7;locked=0;osc=0;idle_check;
        repeat(8)@(negedge sys);ck(!ready&&faults==1,"single lock-loss fault while MCLK stopped");
        repeat(20)@(negedge sys);ck(faults==1,"no repeated loss fault");
        ml=16'h82c7;mr=16'h30a9;decoded=0;start=0;last_lr=1;pos=0;
        // Relock while MCLK is still stopped must not release system-ready.
        locked=1;repeat(10)@(negedge sys);ck(!ready,"no ready without audio edges");idle_check;
        osc=1;wait(ready);wait(dut.bridge.stream_started);@(negedge bclk);wait(lrclk);enabled=1;
        wait(decoded>=256);enabled=0;ck(faults==1,"clean restart, no stale samples or spurious fault");
        // Board reset deliberately suppresses lock-loss event.
        #7;board_rst=1;idle_check;repeat(8)@(negedge sys);ck(!ready&&faults==1,"board reset no loss fault");
        $display("PASS qualified HDMI audio link %0d checks sys=%0d audio=%0d, lock loss/relock, clean digital samples",checks,SYS_HALF,AUDIO_HALF);$finish;
    end
    initial begin #800000;$fatal(1,"audio link timeout");end
endmodule
