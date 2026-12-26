`timescale 1ns/1ps
module tb_diag_hdmi_init;
    reg clk=0,rst=1;
    always #10 clk=~clk;
    wire scl_low,sda_low,ready,failed;
    tri1 scl;
    tri1 sda;
    reg ack_drive=0,ack_enable=1,stretch=0;
    assign scl=scl_low||stretch?1'b0:1'bz;
    assign sda=sda_low||ack_drive?1'b0:1'bz;
    atlas_diag_hdmi_init #(.HALF_PERIOD(8),.WAIT_TICKS(20)) dut(.clk(clk),.rst(rst),
        .scl_in(scl),.sda_in(sda),.scl_low(scl_low),.sda_low(sda_low),.ready(ready),.failed(failed));
    reg active=0;
    integer count=0,transactions=0,checks=0;
    reg [23:0] received=0;
    reg [15:0] expected_regs[0:30];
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
        reset; wait(ready||failed); #1; ck(ready&&!failed&&transactions==31,"successful complete config");
        ck(!scl_low&&!sda_low,"lines released at completion");
        ack_enable=0; reset; wait(ready||failed); #1;
        ck(failed&&!ready&&!scl_low&&!sda_low,"NACK releases bus and flags error");
        ack_enable=1; stretch=1; reset; wait(ready||failed); #1;
        ck(failed&&!ready&&!scl_low&&!sda_low,"stuck SCL timeout releases drivers");
        $display("PASS diagnostic HDMI init %0d checks (logic-only slave fixture)",checks); $finish;
    end
    initial begin #2000000; $fatal(1,"diagnostic I2C timeout"); end
endmodule
