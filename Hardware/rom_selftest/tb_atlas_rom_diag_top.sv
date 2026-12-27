`timescale 1ns/1ps
// Board wrapper logic, not the physical HDMI receiver. ACK sink only.
module tb_atlas_rom_diag_top;
    reg clk=0;always #10 clk=~clk;
    reg [1:0] key=2'b10;
    reg [0:0] sw=0;
    wire [5:0] led;wire hdmi_clk,hs,vs,de;wire [23:0] rgb;
    tri1 scl,sda;reg ack_drive=0,active=0;
    assign sda=ack_drive?1'b0:1'bz;
    atlas_rom_diag_top #(.DEBOUNCE_CYCLES(5)) dut(.CLOCK_50(clk),.KEY(key),.SW(sw),.LED(led),
        .HDMI_TX_CLK(hdmi_clk),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
        .HDMI_I2C_SCL(scl),.HDMI_I2C_SDA(sda));
    integer count=0,transactions=0,checks=0,presses=0;
    task ck(input logic good,input string msg);
        if(good!==1'b1)$fatal(1,"%s t=%t led=%b",msg,$time,led);else checks=checks+1;
    endtask
    task cycles(input integer n);repeat(n)@(negedge clk);endtask
    always @(negedge sda)if(scl&&key[0])begin active=1;count=0;end
    always @(posedge sda)if(scl&&active&&key[0])begin active=0;transactions=transactions+1;end
    always @(posedge scl)if(active&&key[0])count=count+1;
    always @(negedge scl)if(active&&key[0])ack_drive=count<27&&count%9==8;
    time previous_pixel_edge=0;
    always @(dut.pix_clk)if($time>0)begin
        ck(clk===0&&($time%20)==0,"falling-edge video clock divider");
        if(previous_pixel_edge!=0)ck($time-previous_pixel_edge==20,"25MHz 50% duty cycle");
        previous_pixel_edge=$time;#1;ck(hdmi_clk===~dut.pix_clk,"inverted HDMI clock");
    end
    always @(posedge clk)if(!dut.sys_rst&&dut.demo_press)presses<=presses+1;
    initial begin
        cycles(5);#3;key=2'b11;
        wait(led[1]&&led[2]&&led[5]);#1;ck(!led[3]&&transactions==31,"native cold boot and full I2C init");
        // Brief switch bounce must not start a command.
        @(negedge clk);key[1]=0;cycles(2);key[1]=1;cycles(10);
        ck(presses==0,"short bounce rejected");
        sw[0]=1;cycles(6);key[1]=0;
        wait(led[4]);#1;ck(presses==1&&dut.core.ram_inst.ram[187]==1&&dut.core.ram_inst.ram[188]==2,"VERSION from real DIP/button path");
        cycles(1000);ck(presses==1&&dut.core.ram_inst.ram[187]==1,"held button cannot repeat");
        key[1]=1;cycles(10);sw[0]=0;cycles(6);key[1]=0;
        wait(!led[4]);wait(led[4]);#1;ck(presses==2&&dut.core.ram_inst.ram[187]==2&&dut.core.ram_inst.ram[188]==1,"HELP from real DIP/button path");
        ck(led[1]&&led[2]&&!led[3]&&led[4]&&led[5],"panel diagnostics");
        $display("PASS AtlasOS ROM board wrapper checks=%0d presses=%0d I2C=%0d",checks,presses,transactions);$finish;
    end
    initial begin #80000000;$fatal(1,"board ROM test watchdog");end
endmodule
