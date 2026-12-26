// Actual board diagnostic top. Independent timing and RGB checks; simple
// I2C ACK sink only, not a physical HDMI receiver. HF3 changes clock phase.
`timescale 1ns/1ps
module tb_video_diag_top_phase;
    reg clk=0;
    always #10 clk=~clk;
    reg [0:0] key=0;
    reg [2:0] sw=3'b110; // color, stress, slower backend
    wire [5:0] led;
    wire hdmi_clk,hs,vs,de;
    wire [23:0] rgb;
    tri1 scl,sda;
    reg ack_drive=0,active=0;
    assign sda=ack_drive?1'b0:1'bz;
    atlas_video_diag_top dut(.CLOCK_50(clk),.KEY(key),.SW(sw),.LED(led),
        .HDMI_TX_CLK(hdmi_clk),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),
        .HDMI_TX_D(rgb),.HDMI_I2C_SCL(scl),.HDMI_I2C_SDA(sda));
    integer count=0,transactions=0,checks=0,pixels=0,x,y;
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
        ck(led[1]&&!led[2]&&!led[3]&&led[4]&&led[5],"good frame, no errors, both competitors, config ACK");
        ck(pixels==131072&&transactions==31,"one full image and complete unchanged video configuration");
        $display("PASS HF3 diagnostic top phase, %0d checks %0d pixels %0d I2C writes",checks,pixels,transactions);$finish;
    end
    initial begin #18000000;$fatal(1,"HF3 top timeout");end
endmodule
