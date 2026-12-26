// Digital I2S transport test, ideal audio clock, no actual transmitter.
`timescale 1ns/1ps
module tb_atlas_hdmi_audio_bridge;
    reg sys=0,mclk=0,sr=1,ar=1;
    always #10 sys=~sys;
    always #41 mclk=~mclk;
    reg[15:0] mix_l=0;
    always @(posedge sys)if(sr)mix_l<=0;else mix_l<=mix_l+16'd1;
    wire bclk,lrclk,data,fault;
    atlas_hdmi_audio_bridge dut(.sys_clk(sys),.sys_rst(sr),.mix_left(mix_l),.mix_right(~mix_l),
        .audio_mclk(mclk),.audio_rst(ar),.i2s_bclk(bclk),.i2s_lrclk(lrclk),.i2s_data(data),.transport_fault_event(fault));
    integer frames=0,checked=0,checks=0,pos=0,faults=0;
    reg started=0,last_lr=1;
    reg[15:0] expect_l=0,expect_r=0,w;
    task ck(input logic ok,input string msg);begin checks=checks+1;if(ok!==1'b1)$fatal(1,"%s frame=%0d pos=%0d",msg,frames,pos);end endtask
    always @(posedge sys)if(!sr&&fault)faults=faults+1;
    always @(posedge mclk)if(!ar&&dut.pair_ready)begin
        frames=frames+1;
        if(dut.pair_valid)begin expect_l=dut.pair_l;expect_r=dut.pair_r;ck(expect_r===~expect_l,"coherent accepted stereo pair");end
        else begin expect_l=0;expect_r=0;end
    end
    always @(posedge bclk)if(!ar)begin
        if(!started)begin if(!lrclk)begin started=1;last_lr=0;pos=0;end end
        else if(lrclk!=last_lr)begin ck(pos==32,"32 bits one channel");last_lr=lrclk;pos=0;end
        if(started)begin
            w=lrclk?expect_r:expect_l;
            if(pos==0||pos>16)ck(data==0,"I2S padding");
            else ck(data===w[16-pos],"actual coherent serialized pair");
            pos=pos+1;checked=checked+1;
        end
    end
    initial begin
        repeat(3)@(negedge sys);sr=0;repeat(3)@(negedge mclk);ar=0;
        wait(checked>=320);@(negedge mclk);
        ck(faults==0,"startup silence is not transport underrun; subsequent frames full");
        // Deliberate post-start missing frame, then recovery.
        force dut.pair_valid=0;
        wait(frames>=6);@(negedge mclk);release dut.pair_valid;
        wait(faults==1);wait(checked>=512);@(negedge mclk);
        ck(faults==1&&checked>=512,"single transport error crosses to sys, recovers");
        $display("PASS HDMI I2S bridge %0d checks %0d serialized bits %0d fault events",checks,checked,faults);$finish;
    end
    initial begin #300000;$fatal(1,"HDMI audio bridge timeout");end
endmodule
