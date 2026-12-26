`timescale 1ns/1ps
// Independent raw-HPS command/ROM strobe monitor, including adjacent
// staging writes. HALT is a loader hold/reset, not a debugger pause.
module tb_hps_mailbox_loader;
    reg clk=0,rst=1,wr=0;
    always #10 clk=~clk;
    reg [4:0] addr=0;
    reg [31:0] wd=0;
    wire [31:0] rd;
    wire cpu_reset,cpu_halt,rom_wr;
    wire [14:0] rom_addr;
    wire [15:0] rom_data;
    hps_mailbox dut(.clk(clk),.rst(rst),.hps_addr(addr),.hps_wdata(wd),.hps_write(wr),.hps_read(1'b1),.hps_rdata(rd),
        .cpu_rst(cpu_reset),.cpu_halt(cpu_halt),.rom_wr_addr(rom_addr),.rom_wr_data(rom_data),.rom_wr_en(rom_wr),
        .rtc_sec(),.rtc_min(),.rtc_hour(),.rtc_update(),.rtc_update_date(),.rtc_day(),.rtc_mon(),.rtc_year(),
        .kbd_key(),.mouse_x(),.mouse_y(),.mouse_btn(),.pad_btn(),.pad_left(),.pad_right(),.pad_trg(),.cmd_done(1'b1));
    integer checks=0,loads=0,resets=0;
    reg [14:0] saved_addr[0:15];
    reg [15:0] saved_data[0:15];
    task ck(input logic good,input string msg);begin checks=checks+1;if(good!==1'b1)$fatal(1,"%s t=%t",msg,$time);end endtask
    always @(posedge clk)if(!rst)begin
        if(rom_wr)begin
            saved_addr[loads]=rom_addr;saved_data[loads]=rom_data;loads=loads+1;
            ck(cpu_halt,"loader hold remains during ROM write");
        end
        if(cpu_reset)resets=resets+1;
    end
    task tick;begin @(posedge clk);#1;end endtask
    task write_reg(input [4:0] a,input[31:0] v);
        begin @(negedge clk);addr=a;wd=v;wr=1;tick;@(negedge clk);wr=0;repeat(2)tick;end
    endtask
    initial begin
        repeat(3)tick;@(negedge clk);rst=0;tick;ck(!cpu_halt,"normal boot");
        write_reg(0,4);repeat(10)tick;ck(cpu_halt,"persistent HALT across idle");
        @(negedge clk);addr=1;#1;ck(rd[1:0]==2'b11,"halt acknowledged in status");
        write_reg(2,15'h1234);write_reg(3,16'hdead);
        // Keep write asserted on successive, different transactions.
        @(negedge clk);addr=0;wd=2;wr=1;tick;
        @(negedge clk);addr=2;wd=15'h4321;tick;
        @(negedge clk);addr=3;wd=16'hbeef;tick;
        @(negedge clk);addr=0;wd=2;tick;
        @(negedge clk);addr=5;wd=16'h0041;tick;
        @(negedge clk);wr=0;repeat(4)tick;
        ck(loads==2&&saved_addr[0]==15'h1234&&saved_data[0]==16'hdead&&saved_addr[1]==15'h4321&&saved_data[1]==16'hbeef,
           "one exact ROM snapshot per command despite adjacent staging");
        write_reg(0,1);repeat(4)tick;ck(resets==1&&cpu_halt,"RESET one pulse, hold persists");
        write_reg(0,6);repeat(4)tick;ck(!cpu_halt,"explicit RUN releases loader");
        @(negedge clk);addr=1;#1;ck(rd[1:0]==1,"run status");
        write_reg(0,4);repeat(4)tick;ck(cpu_halt,"second halt");
        @(negedge clk);rst=1;repeat(2)tick;ck(!cpu_halt&&!rom_wr&&!cpu_reset,"board reset clears hold and pulses");
        $display("PASS HPS mailbox persistent loader %0d checks, %0d writes %0d reset pulses",checks,loads,resets);$finish;
    end
    initial begin #200000;$fatal(1,"mailbox timeout");end
endmodule
