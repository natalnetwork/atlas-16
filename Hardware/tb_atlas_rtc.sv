// Accelerated reference-clock RTC, Gregorian calendar and atomic HPS updates.
`timescale 1ns/1ps
module tb_atlas_rtc;
    reg clk=0,rst=1,upd_en=0,upd_date=0;
    always #10 clk=~clk;
    reg[2:0] addr=0;
    reg[7:0] us=0,um=0,uh=0,ud=0,umo=0;
    reg[15:0] uy=0;
    wire[15:0] data;
    rtc #(.TICKS_PER_SEC(16)) dut(.clk(clk),.rst(rst),.reg_addr(addr),.reg_rdata(data),
        .upd_sec(us),.upd_min(um),.upd_hour(uh),.upd_en(upd_en),.upd_date(upd_date),.upd_day(ud),.upd_mon(umo),.upd_year(uy));
    integer checks=0;
    task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s addr=%0d data=%0d at %t",msg,addr,data,$time);end endtask
    task tick;begin @(posedge clk);#1;end endtask
    task read_check(input[2:0] a,input[15:0] exp);begin addr=a;#1;ck(data===exp,"RTC binary register");end endtask
    task check_time(input[7:0] s,m,h,d,mo,input[15:0] y);begin
        read_check(0,{8'b0,s});read_check(1,{8'b0,m});read_check(2,{8'b0,h});
        read_check(3,{8'b0,d});read_check(4,{8'b0,mo});read_check(5,y);
    end endtask
    task set_time(input[7:0] s,m,h,d,mo,input[15:0] y,input logic date_valid);
        begin @(negedge clk);us=s;um=m;uh=h;ud=d;umo=mo;uy=y;upd_date=date_valid;upd_en=1;tick;#1;upd_en=0;end
    endtask
    task next_second;begin repeat(16)tick;end endtask
    initial begin
        repeat(4)tick;@(negedge clk);rst=0;check_time(0,0,0,1,1,2026);
        set_time(59,59,23,28,2,2028,1);check_time(59,59,23,28,2,2028);
        repeat(15)tick;check_time(59,59,23,28,2,2028);tick;check_time(0,0,0,29,2,2028);
        set_time(59,59,23,29,2,2000,1);next_second;check_time(0,0,0,1,3,2000);
        set_time(59,59,23,28,2,1900,1);next_second;check_time(0,0,0,1,3,1900);
        set_time(59,59,23,30,4,2026,1);next_second;check_time(0,0,0,1,5,2026);
        set_time(59,59,23,31,12,2026,1);next_second;check_time(0,0,0,1,1,2027);
        set_time(59,59,23,31,12,9999,1);next_second;check_time(0,0,0,1,1,1);
        // Legacy time-only update leaves calendar immutable.
        set_time(7,8,9,0,0,0,0);check_time(7,8,9,1,1,1);
        // Invalid date/time updates rejected atomically.
        set_time(16,30,12,29,2,1900,1);check_time(7,8,9,1,1,1);
        set_time(60,0,0,1,1,2026,1);check_time(7,8,9,1,1,1);
        set_time(7,60,9,1,1,2026,1);check_time(7,8,9,1,1,1);
        set_time(7,8,24,1,1,2026,1);check_time(7,8,9,1,1,1);
        set_time(7,8,9,1,13,2026,1);check_time(7,8,9,1,1,1);
        // Valid update restarts exact subsecond clock phase.
        repeat(5)tick;set_time(0,0,0,1,6,2027,1);repeat(15)tick;check_time(0,0,0,1,6,2027);tick;check_time(1,0,0,1,6,2027);
        read_check(6,0);read_check(7,0);
        $display("PASS RTC Gregorian/atomic update %0d checks",checks);$finish;
    end
    initial begin #20000;$fatal(1,"RTC timeout");end
endmodule
