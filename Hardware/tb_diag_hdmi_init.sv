`timescale 1ns/1ps
module tb_diag_hdmi_init #(parameter AUDIO_PROFILE=0, WIDE_720=0, HD_720P=0);
    reg clk=0,rst=1;
    always #10 clk=~clk;
    wire scl_low,sda_low,ready,failed;
    tri1 scl;
    tri1 sda;
    reg ack_drive=0,ack_enable=1,stretch=0;
    assign scl=scl_low||stretch?1'b0:1'bz;
    assign sda=sda_low||ack_drive?1'b0:1'bz;
    atlas_diag_hdmi_init #(.HALF_PERIOD(8),.WAIT_TICKS(20),.AUDIO_PROFILE(AUDIO_PROFILE),.WIDE_720(WIDE_720),.HD_720P(HD_720P)) dut(.clk(clk),.rst(rst),
        .scl_in(scl),.sda_in(sda),.scl_low(scl_low),.sda_low(sda_low),.ready(ready),.failed(failed));
    reg active=0;
    integer count=0,transactions=0,checks=0;
    reg [23:0] received=0;
    reg [15:0] expected_regs[0:50];
    integer j;
    localparam TRANSACTIONS=(HD_720P&&AUDIO_PROFILE)?50:HD_720P?37:(AUDIO_PROFILE?47:(WIDE_720?34:31));
    task ck(input logic yes,input string msg);
        begin checks=checks+1; if(yes!==1'b1) $fatal(1,"%s count=%0d transactions=%0d",msg,count,transactions); end
    endtask
    always @(negedge sda) if(scl && !rst) begin
        active=1; count=0; received=0;
    end
    always @(posedge sda) if(scl && active && !rst) begin
        active=0;
        if(ack_enable) begin
            ck(count==28,"24 data bits + 3 ACKs + STOP rising SCL");
            ck(received==={8'h72,expected_regs[transactions]},"exact register write");
            transactions=transactions+1;
        end
    end
    always @(posedge scl) if(active && !rst) begin
        if(count<27 && count%9!=8) received={received[22:0],sda};
        count=count+1;
    end
    always @(negedge scl) if(active && !rst) ack_drive=ack_enable && count<27 && count%9==8;
    task reset;
        begin @(negedge clk); rst=1; active=0; ack_drive=0; count=0; transactions=0;
            repeat(5) @(posedge clk); @(negedge clk); rst=0;
        end
    endtask
    initial begin
        expected_regs[0]=16'h9803; expected_regs[1]=16'h0100; expected_regs[2]=16'h0218;
        expected_regs[3]=16'h0300; expected_regs[4]=16'h1470; expected_regs[5]=16'h1520;
        expected_regs[6]=16'h1630; expected_regs[7]=16'h1846; expected_regs[8]=16'h4080;
        expected_regs[9]=16'h4110; expected_regs[10]=16'h49a8; expected_regs[11]=16'h5510;
        expected_regs[12]=16'h5608; expected_regs[13]=16'h96f6; expected_regs[14]=16'h7307;
        expected_regs[15]=16'h761f; expected_regs[16]=16'h9803; expected_regs[17]=16'h9902;
        expected_regs[18]=16'h9ae0; expected_regs[19]=16'h9c30; expected_regs[20]=16'h9d61;
        expected_regs[21]=16'ha2a4; expected_regs[22]=16'ha3a4; expected_regs[23]=16'ha504;
        expected_regs[24]=16'hab40; expected_regs[25]=16'haf16; expected_regs[26]=16'hba60;
        expected_regs[27]=16'hd1ff; expected_regs[28]=16'hde10; expected_regs[29]=16'he460;
        expected_regs[30]=16'hfa7d;
        if(WIDE_720&&!AUDIO_PROFILE)begin
            expected_regs[12]=16'h5618;
            for(j=30;j>=0;j=j-1) expected_regs[j+1]=expected_regs[j];
            expected_regs[0]=16'h4411;
            expected_regs[32]=16'h1700;
            expected_regs[33]=16'h3b00;
        end
        if(HD_720P)begin
            expected_regs[12]=16'h5628;
            for(j=30;j>=0;j=j-1) expected_regs[j+1]=expected_regs[j];
            expected_regs[0]=16'h4401;
            expected_regs[32]=16'h1702;
            expected_regs[33]=16'h3b80;
            expected_regs[34]=16'h5708;
            expected_regs[35]=16'h4a80;
            expected_regs[36]=16'h4411;
        end
        if(AUDIO_PROFILE&&!HD_720P)begin
            // Audio disabled before any legacy video writes; complete
            // stereo LPCM settings before N/CTS and sample packets enabled.
            for(j=30;j>=0;j=j-1) expected_regs[j+1]=expected_regs[j];
            expected_regs[0]=16'h4411;
            expected_regs[32]=16'h0a01; expected_regs[33]=16'h0b2e;
            expected_regs[34]=16'h0c84; expected_regs[35]=16'h0e01;
            expected_regs[36]=16'h1220; expected_regs[37]=16'h1300;
            expected_regs[38]=16'h1402; expected_regs[39]=16'h4aa0;
            expected_regs[40]=16'h7301; expected_regs[41]=16'h7400;
            expected_regs[42]=16'h7500; expected_regs[43]=16'h7600;
            expected_regs[44]=16'h7700; expected_regs[45]=16'h4a80;
            expected_regs[46]=16'h4479;
        end
        if(HD_720P&&AUDIO_PROFILE)begin
            // Common HD video settings remain at 0..34; append complete
            // stereo LPCM settings without an intermediate packet enable.
            expected_regs[35]=16'h0a01; expected_regs[36]=16'h0b2e;
            expected_regs[37]=16'h0c84; expected_regs[38]=16'h0e01;
            expected_regs[39]=16'h1220; expected_regs[40]=16'h1300;
            expected_regs[41]=16'h1402; expected_regs[42]=16'h4aa0;
            expected_regs[43]=16'h7301; expected_regs[44]=16'h7400;
            expected_regs[45]=16'h7500; expected_regs[46]=16'h7600;
            expected_regs[47]=16'h7700; expected_regs[48]=16'h4a80;
            expected_regs[49]=16'h4479;
        end
        reset; wait(ready||failed); #1; ck(ready&&!failed&&transactions==TRANSACTIONS,"successful complete config");
        ck(!scl_low&&!sda_low,"lines released at completion");
        ack_enable=0; reset; wait(ready||failed); #1;
        ck(failed&&!ready&&!scl_low&&!sda_low,"NACK releases bus and flags error");
        ack_enable=1; stretch=1; reset; wait(ready||failed); #1;
        ck(failed&&!ready&&!scl_low&&!sda_low,"stuck SCL timeout releases drivers");
        $display("PASS diagnostic HDMI init audio=%0d wide=%0d 720p=%0d %0d checks (logic-only slave fixture)",AUDIO_PROFILE,WIDE_720,HD_720P,checks); $finish;
    end
    initial begin #2000000; $fatal(1,"diagnostic I2C timeout"); end
endmodule
