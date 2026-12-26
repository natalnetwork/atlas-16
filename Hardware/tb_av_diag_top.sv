// Actual board diagnostic top. Independent timing and RGB checks; simple
// I2C ACK sink only, not a physical HDMI receiver. HF3 changes clock phase.
`timescale 1ns/1ps
module tb_av_diag_top;
    reg clk=0;
    always #10 clk=~clk;
    reg [0:0] key=0;
    reg [3:0] sw=4'b1110; // color, stress, slower backend
    wire [5:0] led;
    wire hdmi_clk,hs,vs,de,mclk,bclk,lrclk,data;
    wire [23:0] rgb;
    tri1 scl,sda;
    reg ack_drive=0,active=0;
    assign sda=ack_drive?1'b0:1'bz;
    atlas_av_diag_top #(.I2C_HALF(8),.I2C_WAIT(20)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),.LED(led),
        .HDMI_TX_CLK(hdmi_clk),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),
        .HDMI_TX_D(rgb),.HDMI_I2C_SCL(scl),.HDMI_I2C_SDA(sda),
        .HDMI_MCLK(mclk),.HDMI_SCLK(bclk),.HDMI_LRCLK(lrclk),.HDMI_I2S0(data));
    integer count=0,transactions=0,checks=0,pixels=0,x,y;
    integer audio_bits=0,nonzero_bits=0,before_bits,before_nonzero;
    reg [7:0] tile;
    task ck(input logic yes,input string msg);
        begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s at %t (%0d,%0d)",msg,$time,x,y);end
    endtask
    function automatic [23:0] expected(input [7:0] c);
        expected={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
    endfunction
    always @(negedge sda) if(scl&&key[0])begin active=1;count=0;end
    always @(posedge sda) if(scl&&active&&key[0])begin active=0;transactions=transactions+1;end
    always @(posedge scl) if(active&&key[0]) count=count+1;
    always @(negedge scl) if(active&&key[0]) ack_drive=count<27&&count%9==8;
    always @(posedge bclk) if(key[0])begin
        audio_bits=audio_bits+1;
        if(data)begin ck(led[5],"nonzero I2S only after one transmitter configuration");nonzero_bits=nonzero_bits+1;end
    end
    time previous_pixel_edge=0;
    always @(dut.pix_clk) if($time>0)begin
        // Both actual pixel clock transitions must originate on a reference
        // FALLING edge. No coincident positive system clock transitions.
        ck(clk===0&&($time%20)==0,"pixel divider phase is reference falling edge");
        if(previous_pixel_edge!=0)ck($time-previous_pixel_edge==20,"25 MHz 50% duty cycle");
        previous_pixel_edge=$time;
        #1;ck(hdmi_clk===~dut.pix_clk,"HDMI forwarded inverse pixel clock");
    end
    initial begin
        repeat(5)@(negedge clk);#3;key=1;
        wait(!dut.pix_rst);#1;
        ck(dut.options==3'b110,"switch options captured");
        for(y=0;y<525;y=y+1)for(x=0;x<800;x=x+1)begin
            @(posedge dut.pix_clk);#1;
            ck(de===(x<640&&y<480)&&hs===!(x>=656&&x<752)&&vs===!(y>=490&&y<492),"actual top sync/de");
            if(x>=64&&x<576&&y>=112&&y<368)begin
                tile=((y-112)/16)*16+(x-64)/32;
                ck(rgb===expected(tile),"all tiles exact at board pins");pixels=pixels+1;
            end else ck(rgb===0,"black border at board pins");
        end
        @(posedge dut.pix_clk);#1;
        ck(led[1]&&!led[2]&&!led[3]&&led[4]&&led[5],"good frame, no errors, lock and config ACK");
        ck(pixels==131072&&transactions==47&&nonzero_bits>100,"one full image, complete audio configuration, audible-test data");
        // SW3 live mute after synchronization, without altering frame mode.
        sw[3]=0;before_bits=audio_bits;wait(audio_bits>=before_bits+128);
        before_bits=audio_bits;before_nonzero=nonzero_bits;wait(audio_bits>=before_bits+128);
        ck(nonzero_bits==before_nonzero&&led[5]&&led[4],"live mute preserves clock/config");
        $display("PASS AV board wrapper %0d checks pixels=%0d I2C writes=%0d I2S bits=%0d",checks,pixels,transactions,audio_bits);$finish;
    end
    initial begin #18000000;$fatal(1,"AV top timeout");end
endmodule
