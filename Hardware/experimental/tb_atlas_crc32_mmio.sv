`timescale 1ns/1ps
// Isolated candidate: 19-word CRC command/session protocol, no CPU map binding.
module tb_atlas_crc32_mmio;
 reg clk=0,rst=1,enable=0,sel=0,we=0;
 reg [2:0] off=0;
 reg [15:0] wd=0;
 wire [15:0] rd;
 atlas_crc32_mmio dut(.clk(clk),.rst(rst),.enable(enable),.select(sel),.write(we),.offset(off),.wdata(wd),.rdata(rd));
 integer checks=0,i,j,k,seed=161216;
 reg [31:0] expected;
 reg [15:0] words[0:18];
 task pulse;begin #1;clk=1;#1;clk=0;#1;end endtask
 task put(input [2:0] a,input [15:0] b);begin sel=1;we=1;off=a;wd=b;pulse;we=0;#1;end endtask
 task eq(input [2:0] a,input [15:0] b);begin sel=1;we=0;off=a;#1;if(rd!==b)$fatal(1,"check %0d addr %d got %h want %h",checks,a,rd,b);checks=checks+1;end endtask
 task zero_result;begin eq(4,0);eq(5,0);end endtask
 function automatic [31:0] calc(input [31:0] old,input [15:0] x);
  reg [31:0] s;integer n;
  begin s=old;for(n=15;n>=0;n=n-1)begin
   if(s[31]^x[n])s=(s<<1)^32'h04c11db7;else s=s<<1;
  end calc=s;end
 endfunction
 task clear;begin put(1,0);eq(2,0);zero_result;end endtask
 task begin_session;begin put(1,1);eq(2,1);zero_result;end endtask
 task send_word(input [15:0] x,input integer n);
  integer t;reg [15:0] st;
  begin
   put(3,x);st=(n<<8)|2;eq(2,st);zero_result;
   for(t=0;t<15;t=t+1)begin pulse;eq(2,st);end
   pulse;
   eq(2,(n<<8)|(n==19?4:1));
  end
 endtask
 initial begin
  pulse;rst=0;eq(0,0);eq(2,0);put(1,1);put(3,16'hffff);eq(2,0);zero_result;
  enable=1;pulse;eq(0,16'hc319);eq(2,0);
  // No data before start, fault invalidates result and is sticky.
  put(3,1);eq(2,8);zero_result;put(1,1);eq(2,8);clear;
  // A full session: each word receives exactly 16 processing edges.
  for(i=0;i<36;i=i+1)begin
   begin_session;expected=32'hffffffff;
   for(j=0;j<19;j=j+1)begin
    case(i)
     0:words[j]=0;1:words[j]=65535;2:words[j]=16'haaaa;3:words[j]=16'h5555;
     default:words[j]=$random(seed);
    endcase
    expected=calc(expected,words[j]);send_word(words[j],j+1);
   end
   eq(4,expected[31:16]);eq(5,expected[15:0]);eq(5,expected[15:0]);eq(2,16'h1304);
   if(i==0)begin put(3,1);eq(2,8);zero_result;end
   clear;
  end
  // Write during busy, repeated start, invalid command and read-only writes.
  begin_session;put(3,5);put(3,6);eq(2,8);zero_result;clear;
  begin_session;put(1,1);eq(2,8);zero_result;clear;
  begin_session;put(1,2);eq(2,8);clear;
  begin_session;put(4,16'hffff);eq(2,8);zero_result;clear;
  begin_session;put(7,1);eq(2,8);clear;
  // Abort during busy and restart with a clean CRC; no stale result.
  begin_session;put(3,16'hffff);clear;begin_session;send_word(0,1);clear;
  begin_session;put(3,1);rst=1;pulse;rst=0;eq(2,0);zero_result;begin_session;
  put(3,2);enable=0;#1;eq(0,0);eq(2,0);zero_result;pulse;
  enable=1;pulse;eq(0,16'hc319);eq(2,0);zero_result;
  // Unselected writes must never alter session, read zero if unselected.
  begin_session;sel=0;we=1;off=3;wd=5;pulse;we=0;#1;if(rd!==0)$fatal(1,"inactive read");checks=checks+1;
  eq(2,1);clear;
  $display("PASS isolated CRC MMIO %0d checks, 36 complete transactions",checks);$finish;
 end
endmodule
