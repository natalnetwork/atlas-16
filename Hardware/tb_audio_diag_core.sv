// Independent digital receiver for the diagnostic's I2C and I2S pins.
// A mocked ACK sink confirms sequence ownership; no actual HDMI/PLL chip.
`timescale 1ns/1ps
module tb_audio_diag_core;
    reg sys=0,mclk=0,osc=1,board_rst=1,locked=0,tone_enable=1;
    always #10 sys=~sys;
    always #41 if(osc)mclk=~mclk;
    wire hdmi_mclk,bclk,lrclk,data,scl_low,sda_low,ready,cfg_ready,clock_ready,fault;
    tri1 scl,sda;
    reg ack_drive=0,active=0,ack_enable=1;
    assign scl=scl_low?1'b0:1'bz;
    assign sda=(sda_low||ack_drive)?1'b0:1'bz;
    atlas_audio_diag_core #(.LEFT_HALF(47),.RIGHT_HALF(61),.I2C_HALF(8),.I2C_WAIT(20)) dut(
        .sys_clk(sys),.board_rst(board_rst),.pll_mclk(mclk),.pll_locked(locked),.tone_enable(tone_enable),
        .scl_in(scl),.sda_in(sda),.scl_low(scl_low),.sda_low(sda_low),.hdmi_mclk(hdmi_mclk),
        .hdmi_sclk(bclk),.hdmi_lrclk(lrclk),.hdmi_i2s0(data),.ready(ready),
        .config_ready(cfg_ready),.clock_ready(clock_ready),.fault_sticky(fault));
    integer transactions=0,count=0,checks=0,silent_slots=0,nonzero_slots=0,left_positive=0,right_positive=0,left_negative=0,right_negative=0;
    integer pos=0,slots=0;
    reg [15:0] word=0;
    reg start=0,last_lr=1;
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s at %t slot=%0d",msg,$time,slots);end
    endtask
    always @(negedge sda) if(scl&&!board_rst) begin active=1;count=0;end
    always @(posedge sda) if(scl&&active&&!board_rst) begin active=0;transactions=transactions+1;end
    always @(posedge scl) if(active&&!board_rst) count=count+1;
    always @(negedge scl) if(active&&!board_rst) ack_drive=ack_enable&&count<27&&count%9==8;
    always @(negedge clock_ready)begin start=0;last_lr=1;pos=0;word=0;end
    always @(posedge bclk) if(clock_ready&&!board_rst)begin
        if(!start)begin if(!lrclk)begin start=1;last_lr=0;pos=0;end end
        else if(lrclk!=last_lr)begin ck(pos==32,"slot contains 32 BCLK periods");last_lr=lrclk;pos=0;word=0;end
        if(start)begin
            if(pos==0||pos>16)ck(data==0,"I2S one-bit delay/padding");
            else word={word[14:0],data};
            if(pos==16)begin
                slots=slots+1;
                ck(word===0||word===16'h0800||word===16'hf800,"tone bounded +/-2048, or silence");
                if(word===0)silent_slots=silent_slots+1;
                else begin
                    nonzero_slots=nonzero_slots+1;
                    ck(cfg_ready&&ready,"no nonzero audio before complete I2C config");
                    if(!lrclk&&word==16'h0800)left_positive=left_positive+1;
                    if(!lrclk&&word==16'hf800)left_negative=left_negative+1;
                    if(lrclk&&word==16'h0800)right_positive=right_positive+1;
                    if(lrclk&&word==16'hf800)right_negative=right_negative+1;
                end
            end
            pos=pos+1;
        end
    end
    // Check both independent tone periods at the actual system mix sampled
    // before CDC, using an elapsed-edge counter independent of DUT counter.
    integer enabled_edges=0;
    always @(posedge sys)begin
        if(board_rst||!ready||!tone_enable)enabled_edges=0;
        else enabled_edges=enabled_edges+1;
        #1;
        if(ready&&tone_enable)begin
            ck(dut.mix_left===((enabled_edges/47)%2?16'h0800:16'hf800),"left test-tone half-period");
            ck(dut.mix_right===((enabled_edges/61)%2?16'h0800:16'hf800),"right test-tone half-period");
        end else ck(dut.mix_left===0&&dut.mix_right===0,"muted mix");
    end
    integer before_slots,before_nonzero;
    initial begin
        repeat(5)@(negedge sys);board_rst=0;
        repeat(10)@(negedge sys);ck(!clock_ready&&!cfg_ready&&!ready&&scl&&!sda_low&&transactions==0,"PLL unlock holds I2C inactive");
        locked=1;wait(clock_ready);wait(cfg_ready);#1;
        ck(ready&&transactions==47&&!fault&&silent_slots>0,"profile complete before tone, startup silence");
        wait(left_positive>0&&left_negative>0&&right_positive>0&&right_negative>0);
        // Mute then allow up to 2 whole stereo frames for committed pairs.
        @(negedge sys);tone_enable=0;before_slots=slots;wait(slots>=before_slots+4);before_nonzero=nonzero_slots;
        before_slots=slots;wait(slots>=before_slots+6);ck(nonzero_slots==before_nonzero,"switch mute persists through actual serial stream");
        // Re-enable then stop PLL during transfer. Outputs go idle; fault
        // stays sticky through lock/reconfiguration, tone remains muted.
        @(negedge sys);tone_enable=1;wait(nonzero_slots>before_nonzero);#7;locked=0;osc=0;
        repeat(8)@(negedge sys);ck(fault&&!ready&&!clock_ready&&!bclk&&lrclk&&!data&&!scl_low&&!sda_low,"PLL loss disables I2C and audio, latches fault");
        locked=1;osc=1;wait(clock_ready);wait(cfg_ready);#1;ck(fault&&!ready&&transactions==94,"reconfiguration cannot clear diagnostic fault");
        before_nonzero=nonzero_slots;before_slots=slots;wait(slots>=before_slots+8);ck(nonzero_slots==before_nonzero,"fault-muted after PLL restart");
        // Reset deliberately while disabled, inject a real bus NACK on
        // the next initialization; verify fail-closed and released pins.
        @(negedge sys);board_rst=1;active=0;ack_drive=0;ack_enable=0;
        repeat(5)@(negedge sys);ck(!fault&&!ready,"manual reset clears diagnostic fault");board_rst=0;
        wait(fault);#1;ck(!ready&&!cfg_ready&&!scl_low&&!sda_low&&transactions==95,"NACK causes sticky error and releases bus");
        before_nonzero=nonzero_slots;before_slots=slots;wait(slots>=before_slots+6);ck(nonzero_slots==before_nonzero,"NACK keeps serial audio silent");
        $display("PASS audio diagnostic core %0d checks slots=%0d I2C transactions=%0d",checks,slots,transactions);$finish;
    end
    initial begin #3000000;$fatal(1,"audio diagnostic timeout");end
endmodule
