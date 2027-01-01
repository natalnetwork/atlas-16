`timescale 1ns/1ps
// Compare simulation-only peer metadata optimization against exact prior model.
module tb_ddr_peer_sparse_differential;
 reg clk=0;always #5 clk=~clk;reg rst=1;
 reg [26:0] av_address=0;reg [7:0] av_burstcount=1;reg av_read=0,av_write=0;
 reg [255:0] av_writedata=0;reg [31:0] av_byteenable=0;
 wire av_waitrequest,av_readdatavalid;wire [255:0] av_readdata;
 wire ref_wait,ref_valid;wire [255:0] ref_data;
 atlas_test_ddr_peer dut(.*);
 atlas_test_ddr_peer_reference orig(.clk(clk),.rst(rst),.av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),.av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(ref_wait),.av_readdatavalid(ref_valid),.av_readdata(ref_data));
 integer checks=0,commands=0,readbacks=0,epochs=0;
 reg [31:0] lfsr=32'hc917a4eb;
 task tick;@(posedge clk);#1;
   if({av_waitrequest,av_readdatavalid,av_readdata}!=={ref_wait,ref_valid,ref_data}||
      dut.reads!==orig.reads||dut.writes!==orig.writes||dut.allocated!==orig.allocated)
     $fatal(1,"differential at command %0d reset=%b abs=%h",commands,rst,av_address);
   checks++;
 endtask
 task reset_epoch(input integer n);
   @(negedge clk);rst=1;av_read=0;av_write=0;repeat(n)tick;
   @(negedge clk);rst=0;epochs++;
 endtask
 task access(input bit write,input [26:0] addr,input integer lane,input [15:0] data);
   @(negedge clk);av_address=addr;av_write=write;av_read=!write;
   av_byteenable=write?(32'h3<<(2*lane)):32'hffffffff;
   av_writedata=0;av_writedata[lane*16+:16]=data;
   @(posedge clk);while(av_waitrequest)@(posedge clk);
   #1;@(negedge clk);av_write=0;av_read=0;
   if(!write)begin
      while(!av_readdatavalid)tick;
      if(ref_valid!==1||av_readdata!==ref_data)$fatal(1,"readback differs");
      readbacks++;
   end else tick;
   commands++;
 endtask
 always @(negedge clk) if(!rst)begin
   if({av_waitrequest,av_readdatavalid,av_readdata}!=={ref_wait,ref_valid,ref_data})$fatal(1,"cycle timing differs");
 end
 initial begin
   reset_epoch(4);
   for(integer e=0;e<20;e++)begin
     // Deliberate collisions: offsets 1 and 2^18; randomized small regions
     // and full offset domains, repeated readback before/after reset.
     access(1,27'h0400001,0,16'h1234);access(1,27'h0440000,15,16'hbeef);
     access(0,27'h0400001,0,0);access(0,27'h0440000,0,0);
     for(integer i=0;i<200;i++)begin
       reg [26:0] addr;integer lane;
       lfsr={lfsr[30:0],lfsr[31]^lfsr[21]^lfsr[1]^lfsr[0]};
       lane=int'(lfsr[7:4]);
       addr=27'h0400000+(i%3==0?27'(lfsr[21:0]):27'(lfsr[7:0]));
       access(1,addr,lane,lfsr[31:16]);access(0,addr,0,0);
     end
     // Interrupt an accepted pending read with reset, before it can reply.
     @(negedge clk);av_address=27'h0400001;av_byteenable='1;av_read=1;
     @(posedge clk);while(av_waitrequest)@(posedge clk);#1;
     reset_epoch(1+(e%4));access(0,27'h0400001,0,0);access(0,27'h0440000,0,0);
   end
   $display("PASS identical prior sparse model commands=%0d readbacks=%0d epochs=%0d sampled_checks=%0d",commands,readbacks,epochs,checks);$finish;
 end
 initial begin #20000000;$fatal(1,"differential timeout");end
endmodule
