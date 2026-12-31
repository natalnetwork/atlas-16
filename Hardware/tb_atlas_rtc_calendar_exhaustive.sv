`timescale 1ns/1ps
// Independent Gregorian reference: check every 16-bit input of the
// February predicate, and actual register/time rollover in all legal years.
module tb_atlas_rtc_calendar_exhaustive;
    logic clk=0,rst=1,upd_en=0,upd_date=1;
    always #10 clk=~clk;
    logic [2:0] addr=0;
    logic [7:0] us=59,um=59,uh=23,ud=28,umo=2;
    logic [15:0] uy=0;
    wire [15:0] data;
    rtc #(.TICKS_PER_SEC(1)) dut(.clk(clk),.rst(rst),.reg_addr(addr),.reg_rdata(data),
        .upd_sec(us),.upd_min(um),.upd_hour(uh),.upd_en(upd_en),.upd_date(upd_date),.upd_day(ud),.upd_mon(umo),.upd_year(uy));
    integer checks=0,y,mo;
    function automatic integer feb(input integer year);
        feb=(year%4==0 && (year%100!=0 || year%400==0))?29:28;
    endfunction
    task ck(input logic valid,input string message);
        if(valid!==1'b1)$fatal(1,"%s year=%0d check=%0d data=%0d",message,y,checks,data);
        checks++;
    endtask
    task read_register(input logic [2:0] a,input logic [15:0] value);
        addr=a;#1;ck(data===value,"actual RTC register");
    endtask
    initial begin
        for(y=0;y<65536;y++)begin
            ck(dut.days_in_month(8'd2,16'(y))==8'(feb(y)),"Gregorian leap predicate exhaustive");
        end
        for(mo=0;mo<256;mo++)begin
            case(mo)
                2:ck(dut.days_in_month(8'(mo),16'd2000)==29,"February leap");
                4,6,9,11:ck(dut.days_in_month(8'(mo),16'd2000)==30,"30-day month");
                1,3,5,7,8,10,12:ck(dut.days_in_month(8'(mo),16'd2000)==31,"31-day month");
                default:ck(dut.days_in_month(8'(mo),16'd2000)==0,"invalid month");
            endcase
        end
        repeat(2)@(posedge clk);@(negedge clk);rst=0;
        for(y=1;y<=9999;y++)begin
            // Atomic host update, then exact one-tick autonomous rollover.
            uy=16'(y);upd_en=1;
            @(posedge clk);#1;
            read_register(0,59);read_register(3,28);read_register(4,2);read_register(5,16'(y));
            @(negedge clk);upd_en=0;@(posedge clk);#1;
            read_register(0,0);read_register(1,0);read_register(2,0);
            read_register(3,feb(y)==29?29:1);read_register(4,feb(y)==29?2:3);read_register(5,16'(y));
            @(negedge clk);
        end
        $display("PASS RTC calendar exhaustive %0d checks (65536 leap predicate years, 9999 actual rollover years)",checks);
        $finish;
    end
    initial begin #2000000;$fatal(1,"RTC exhaustive timeout");end
endmodule
