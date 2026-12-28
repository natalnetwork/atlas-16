`timescale 1ns/1ps
// Native atomic pointer vs unmodified legacy mailbox, same raw writes.
module tb_hps_mouse_snapshot;
 reg clk=0,rst=1,wr=0;always #10 clk=~clk;
 reg [4:0] addr=0;reg [31:0] wd=0;
 wire [31:0] rn,rl;wire [15:0] nx,ny,nb,nmeta,lx,ly,lb,lmeta;wire nh,lh;
 integer checks=0;reg [13:0] seq;
 hps_mailbox #(.NATIVE_MOUSE(1)) native_mb(.clk(clk),.rst(rst),.hps_addr(addr),.hps_wdata(wd),.hps_write(wr),.hps_read(1'b1),.hps_rdata(rn),
   .cpu_halt(nh),.mouse_x(nx),.mouse_y(ny),.mouse_btn(nb),.mouse_meta(nmeta),.cmd_done(1'b1));
 hps_mailbox #(.NATIVE_MOUSE(0)) old_mb(.clk(clk),.rst(rst),.hps_addr(addr),.hps_wdata(wd),.hps_write(wr),.hps_read(1'b1),.hps_rdata(rl),
   .cpu_halt(lh),.mouse_x(lx),.mouse_y(ly),.mouse_btn(lb),.mouse_meta(lmeta),.cmd_done(1'b1));
 task ck(input logic yes,input string msg);begin checks=checks+1;if(yes!==1'b1)$fatal(1,"%s meta=%h x=%d y=%d b=%h",msg,nmeta,nx,ny,nb);end endtask
 task tick;@(posedge clk);#1;endtask
 task w(input[4:0] a,input[31:0] v);begin @(negedge clk);addr=a;wd=v;wr=1;tick();@(negedge clk);wr=0;end endtask
 function automatic [31:0] packet(input[9:0] x,input[8:0] y,input c,input[3:0] b);
  packet={8'ha6,c,b,y,x};
 endfunction
 task meta(input bit valid);begin #1;ck(nmeta=={1'b1,valid,seq}&&lmeta==0,"metadata and legacy isolation");end endtask
 initial begin
  repeat(3)tick();@(negedge clk);rst=0;tick();seq=0;meta(0);
  @(negedge clk);addr=14;#1;ck(rn==32'ha6000000&&rl==0,"capability and old read zero");
  ck(nx==256&&ny==128&&nb==0&&lx==256&&ly==128&&lb==0,"reset legacy input unchanged");
  w(14,packet(853,479,1,4'b1011));seq=seq+1;meta(1);
  ck(nx==853&&ny==479&&nb==16'h800b&&rn==packet(853,479,1,4'b1011)&&lx==256&&ly==128&&lb==0,"one atomic edge sets three fields");
  w(14,packet(854,479,1,1));seq=seq+1;meta(0);
  ck(nx==853&&ny==479&&nb==16'h800b&&rn==packet(853,479,1,4'b1011),"bad x cannot change data");
  w(14,packet(1,480,1,1));seq=seq+1;meta(0);
  w(14,packet(1,2,0,1));seq=seq+1;meta(0);
  w(14,32'h12345678);seq=seq+1;meta(0);
  ck(nx==853&&ny==479&&nb==16'h800b,"all malformed packets preserve old fields");
  w(14,packet(1,2,0,0));seq=seq+1;meta(1);ck(nx==1&&ny==2&&nb==0,"valid disconnect");
  w(6,16'h0020);seq=seq+1;meta(0);ck(nx==32&&lx==32&&ny==2&&ly==128,"legacy x still works, but invalidated");
  w(7,16'h0030);seq=seq+1;meta(0);ck(ny==48&&ly==48,"legacy y still works");
  w(8,16'h8001);seq=seq+1;meta(0);ck(nb==16'h8001&&lb==16'h8001,"legacy buttons still work");
  w(14,packet(400,200,1,1));seq=seq+1;meta(1);
  w(0,4);seq=seq+1;meta(0);ck(nh&&lh,"halt invalidates");
  w(14,packet(33,44,1,1));seq=seq+1;meta(0);ck(nx==400&&ny==200,"held guest cannot publish pointer");
  w(0,6);seq=seq+1;meta(0);ck(!nh&&!lh,"RUN requires fresh publication");
  w(14,packet(33,44,1,1));seq=seq+1;meta(1);ck(nx==33&&ny==44&&nb==16'h8001,"fresh running sample");
  w(0,1);seq=seq+1;meta(0);w(14,packet(22,23,1,0));seq=seq+1;meta(1);
  // Enough back-to-back writes to exercise wrap independent of software.
  for(integer i=0;i<16384;i=i+1)begin
   w(14,packet(10'(i%854),9'(i%480),1,4'(i%16)));seq=seq+1;meta(1);
   ck(nx==i%854&&ny==i%480&&nb==(16'h8000|(i%16)),"all fields atomic across wrap");
  end
  @(negedge clk);rst=1;tick();seq=0;meta(0);ck(nx==256&&ny==128&&nb==0,"board reset clears native state");
  $display("PASS atomic native mouse %0d checks, sequence wrap and legacy isolation",checks);$finish;
 end
 initial begin #2000000;$fatal(1,"mouse snapshot timeout");end
endmodule
