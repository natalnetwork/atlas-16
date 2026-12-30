// Research-only integer datapath, not in production map or top.
// Same signed int16 wrap and truncate-toward-zero semantics as native
// BASIC, including -32768/-1 wrap and remainder sign of dividend.
module atlas_integer_math_experiment(
 input wire clk,rst,start,input wire [15:0] op,a,b,
 output wire busy,output reg error,output reg [15:0] result);
 reg [4:0] remaining;
 reg [15:0] dividend,divisor,remainder,quotient;
 reg neg_quot,neg_rem,select_rem;
 wire [16:0] shifted={remainder,dividend[15]};
 wire take=shifted>={1'b0,divisor};
 wire [16:0] rem_next=take?(shifted-{1'b0,divisor}):shifted;
 wire [15:0] q_next={quotient[14:0],take};
 assign busy=remaining!=0;
 always @(posedge clk)begin
    if(rst)begin
       remaining<=0;error<=0;result<=0;dividend<=0;divisor<=0;
       remainder<=0;quotient<=0;neg_quot<=0;neg_rem<=0;select_rem<=0;
    end else if(busy)begin
       remainder<=rem_next[15:0];dividend<={dividend[14:0],1'b0};
       quotient<=q_next;remaining<=remaining-1'b1;
       if(remaining==1)begin
          if(select_rem)result<=neg_rem?-rem_next[15:0]:rem_next[15:0];
          else result<=neg_quot?-q_next:q_next;
       end
    end else if(start)begin
       error<=0;
       if(op==42)result<=a*b;
       else if((op!=47&&op!=37)||b==0)begin error<=1;result<=0;end
       else begin
          dividend<=a[15]?-a:a;divisor<=b[15]?-b:b;
          remainder<=0;quotient<=0;neg_quot<=a[15]^b[15];neg_rem<=a[15];
          select_rem<=op==37;remaining<=5'd16;
       end
    end
 end
endmodule
