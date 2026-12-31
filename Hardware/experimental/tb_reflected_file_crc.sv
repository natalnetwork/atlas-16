`timescale 1ns/1ps
module tb_reflected_file_crc #(parameter integer PARALLEL=0);
 logic clk=0,rst=1,trusted_live=0,service=0,irq=0,select=0,retire=0,ri=0,wi=0;
 logic[2:0]off=0;logic[15:0]wdata=0;wire[15:0]rdata;
 atlas_reflected_file_crc #(.PARALLEL(PARALLEL)) dut(.clk(clk),.rst(rst),.trusted_live(trusted_live),.service_active(service),.irq_context(irq),.select(select),.retire(retire),.read_intent(ri),.write_intent(wi),.offset(off),.wdata(wdata),.rdata(rdata));
 integer checks=0,cycles=0,processing=0,n,rows,f,i,j,k,before_cycles;
 reg[31:0]want;reg[15:0]words[0:279],rd;
 reg[1023:0]path;
 task ck(input logic ok,input string what);checks++;if(ok!==1'b1)$fatal(1,"%s row=%0d word=%0d",what,i,j);endtask
 task tick;begin #1;clk=1;#1;clk=0;#1;cycles++;end endtask
 task read(input[2:0]o,output[15:0]v);begin off=o;select=1;ri=1;wi=0;retire=1;#1;v=rdata;tick;select=0;ri=0;retire=0;end endtask
 task write(input[2:0]o,input[15:0]v,input logic complete=1);begin off=o;wdata=v;select=1;wi=1;ri=0;retire=complete;tick;select=0;wi=0;retire=0;end endtask
 task status(output[15:0]v);read(2,v);endtask
 task idle;begin status(rd);ck(rd==0,"idle");read(4,rd);ck(rd==0,"no stale low");read(5,rd);ck(rd==0,"no stale high");end endtask
 task start(input[15:0]m);begin write(1,m);status(rd);ck(rd==((m<<4)|1),"selected mode ready");end endtask
 task push(input[15:0]w,input integer expected_count);integer waits;begin
    before_cycles=cycles;write(3,w);status(rd);waits=0;
    while(rd[1]&&waits<20)begin status(rd);waits++;end
    processing+=cycles-before_cycles;ck(!rd[1]&&!rd[3]&&rd[15:7]==expected_count,"bounded accepted count");
 end endtask
 initial begin
  if(!$value$plusargs("vectors=%s",path))$fatal(1,"vectors");
  f=$fopen(path,"r");if(!f||$fscanf(f,"%d",rows)!=1)$fatal(1,"rows");
  tick;rst=0;trusted_live=1;service=1;idle;read(0,rd);ck(rd==16'hc3f2,"distinct capability");
  // Non-retired write, IRQ and service denial cannot start a session.
  write(1,1,0);idle;irq=1;write(1,1);read(0,rd);ck(rd==0,"IRQ no capability");irq=0;idle;service=0;write(1,1);service=1;idle;
  // Illegal start and retired RMW set sticky failure; abort clears.
  write(1,3);status(rd);ck(rd==8,"invalid mode");write(1,1);status(rd);ck(rd==8,"sticky");write(1,0);idle;
  start(1);off=3;wdata=1;select=1;ri=1;wi=1;retire=1;tick;select=0;ri=0;wi=0;retire=0;status(rd);ck(rd==8,"RMW fails");write(1,0);idle;
  // Trusted loss scrubs a partially-completed calculation.
  start(2);write(3,16'h1234);trusted_live=0;tick;trusted_live=1;idle;
  start(1);write(3,16'hffff);rst=1;tick;rst=0;idle;
  start(1);write(1,2);status(rd);ck(rd==8,"second start faults");write(1,0);idle;
  start(2);write(7,1);status(rd);ck(rd==8,"reserved write faults");write(1,0);idle;
  start(1);write(3,16'hfe01);write(1,0);idle;
  if(PARALLEL==0)begin
    start(1);write(3,16'hfe01);write(3,16'h0000);status(rd);ck(rd==8,"early retired push faults");write(1,0);idle;
  end
  for(i=0;i<rows;i++)begin
    if($fscanf(f,"%d %h",n,want)!=2)$fatal(1,"row");
    for(j=0;j<n;j++)if($fscanf(f,"%h",words[j])!=1)$fatal(1,"word");
    start(n==280?1:2);
    for(j=0;j<n;j++)begin
      push(words[j],j+1);
      if(j==0)begin read(4,rd);ck(rd==0,"no partial result");read(5,rd);ck(rd==0,"no partial result");end
      // Timer interrupt suppresses read/write but not protected work.
      if(j==1)begin irq=1;write(3,16'hffff);read(2,rd);ck(rd==0,"IRQ access suppressed");irq=0;status(rd);ck(rd[15:7]==j+1,"IRQ count unchanged");end
      if(j==2)begin write(3,16'hffff,0);status(rd);ck(rd[15:7]==j+1&&!rd[3],"unretired PUT no effect");end
      if(j==3)begin service=0;write(3,16'hffff);read(2,rd);ck(rd==0,"other phase no access");service=1;status(rd);ck(rd[15:7]==j+1,"other phase count preserved");end
    end
    status(rd);ck(rd==((n<<7)|((n==280?1:2)<<4)|4),"exact done");
    read(4,rd);ck(rd==want[15:0],"independent CRC low");read(5,rd);ck(rd==want[31:16],"independent CRC high");
    read(4,rd);ck(rd==want[15:0],"repeat pure result read");
    // Further push must revoke completed result, not silently overflow.
    write(3,0);status(rd);ck(rd==8,"overrun fault");read(4,rd);ck(rd==0,"overrun scrubs");write(1,0);idle;
  end
  $display("PASS %0d cases %0d parallel %0d checks %0d processing_clocks",rows,PARALLEL,checks,processing);$finish;
 end
endmodule
