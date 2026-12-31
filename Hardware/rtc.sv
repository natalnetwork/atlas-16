// =============================================================================
// rtc.sv — Echtzeituhr (Real-Time Clock)
//
// Die Zeit wird vom HPS/Linux über die Mailbox eingestellt.
// Der FPGA-Teil zählt Sekunden selbstständig weiter (50 MHz Referenztakt).
//
// Register-Offsets (relativ zu 0x6410):
//   0: RTC_SEC  (0–59)
//   1: RTC_MIN  (0–59)
//   2: RTC_HOUR (0–23)
//   3: RTC_DAY  (1–31)
//   4: RTC_MON  (1–12)
//   5: RTC_YEAR
//
// Autor:  Sebastian Schwiebert
// Lizenz: MIT
// HDL:    SystemVerilog IEEE 1800-2005
// =============================================================================
module rtc #(parameter integer TICKS_PER_SEC=50_000_000)(
    input logic clk,rst,
    input logic [2:0] reg_addr,
    output logic [15:0] reg_rdata,
    input logic [7:0] upd_sec,upd_min,upd_hour,
    input logic upd_en,upd_date,
    input logic [7:0] upd_day,upd_mon,
    input logic [15:0] upd_year
);
    localparam integer COUNT_BITS=TICKS_PER_SEC>1?$clog2(TICKS_PER_SEC):1;
    logic [COUNT_BITS-1:0] tick_cnt;
    logic [7:0] sec,min,hour,day,mon;
    logic [15:0] year;
    // Proleptic Gregorian calendar, binary unsigned fields 1..9999.
    function automatic [7:0] days_in_month(input [7:0] month,input [15:0] y);
        logic leap;
        logic [13:0] q;
        logic [8:0] reduced;
        logic divisible25;
        begin
            // y=4*q for a candidate leap year; century iff 25 divides
            // q, and the 400-year exception iff q is also divisible by four.
            // 128 == 3 (mod 25), so splitting q into seven-bit halves
            // reduces divisibility to a bounded 0..508 lookup.
            q=y[15:2];
            reduced={2'b0,q[6:0]}+{2'b0,q[13:7]}+{1'b0,q[13:7],1'b0};
            case(reduced)
                9'd0,9'd25,9'd50,9'd75,9'd100,9'd125,9'd150,9'd175,9'd200,9'd225,9'd250,9'd275,9'd300,9'd325,9'd350,9'd375,9'd400,9'd425,9'd450,9'd475,9'd500:divisible25=1;
                default:divisible25=0;
            endcase
            leap=(y[1:0]==0)&&(!divisible25||(q[1:0]==0));
            case(month)
                2:days_in_month=leap?8'd29:8'd28;
                4,6,9,11:days_in_month=30;
                1,3,5,7,8,10,12:days_in_month=31;
                default:days_in_month=0;
            endcase
        end
    endfunction
    wire valid_time=upd_sec<60&&upd_min<60&&upd_hour<24;
    wire valid_date=upd_year>=1&&upd_year<=9999&&upd_mon>=1&&upd_mon<=12&&
        upd_day>=1&&upd_day<=days_in_month(upd_mon,upd_year);
    wire valid_update=upd_en&&valid_time&&(!upd_date||valid_date);
    always_ff @(posedge clk)begin
        if(rst)begin
            tick_cnt<=0;sec<=0;min<=0;hour<=0;day<=1;mon<=1;year<=2026;
        end else if(valid_update)begin
            // Atomic host snapshot and restart of exact subsecond phase.
            tick_cnt<=0;sec<=upd_sec;min<=upd_min;hour<=upd_hour;
            if(upd_date)begin day<=upd_day;mon<=upd_mon;year<=upd_year;end
        end else if(tick_cnt==TICKS_PER_SEC-1)begin
            // Invalid update has no effect; autonomous time still advances.
            tick_cnt<=0;
            if(sec!=59)sec<=sec+1'b1;
            else begin sec<=0;
                if(min!=59)min<=min+1'b1;
                else begin min<=0;
                    if(hour!=23)hour<=hour+1'b1;
                    else begin hour<=0;
                        if(day<days_in_month(mon,year))day<=day+1'b1;
                        else begin day<=1;
                            if(mon!=12)mon<=mon+1'b1;
                            else begin mon<=1;year<=year==9999?16'd1:year+1'b1;end
                        end
                    end
                end
            end
        end else tick_cnt<=tick_cnt+1'b1;
    end
    always_comb case(reg_addr)
        0:reg_rdata={8'b0,sec};1:reg_rdata={8'b0,min};2:reg_rdata={8'b0,hour};
        3:reg_rdata={8'b0,day};4:reg_rdata={8'b0,mon};5:reg_rdata=year;
        default:reg_rdata=0;
    endcase
endmodule
