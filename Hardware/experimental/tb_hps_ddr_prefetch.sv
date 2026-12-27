`timescale 1ns/1ps
module tb_hps_ddr_prefetch;
  reg clk=0; always #10 clk=~clk;
  reg rst=1,window_enable=0;
  reg [26:0] window_base_line=27'h0400000;
  reg req_valid=0,req_write=0,rsp_ready=0;
  reg [25:0] req_addr=0;reg [15:0] req_wdata=0;reg [5:0] req_len=0;
  wire req_ready,rsp_valid,rsp_error,rsp_last;
  wire [15:0] rsp_data;
  wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
  wire [255:0] av_writedata;wire [31:0] av_byteenable;
  reg [255:0] delayed_data=0,instant_data;reg delayed_valid=0,fast_mode=0;
  wire immediate=fast_mode&&av_read&&!av_waitrequest;
  wire [255:0] av_readdata=immediate?instant_data:delayed_data;
  wire av_readdatavalid=immediate||delayed_valid;
  integer cycle=0, checks=0, commands=0, reads=0, writes=0, index, n, k, previous_reads;
  reg [26:0] expect_native_next=0,expect_native_last=0;
  reg [15:0] memory[0:255];
  reg [15:0] highmem[0:47];
  reg [255:0] pending_data;integer delay_count=0;reg pending=0;
  wire av_waitrequest=(cycle%5==1 || cycle%5==2);
  atlas_hps_ddr_backend_prefetch dut(.*);
  task check(input logic condition,input string msg);
    begin checks=checks+1;if(condition!==1'b1)$fatal(1,"%s at cycle %0d",msg,cycle);end
  endtask
  function automatic integer decode(input [26:0] line,input integer lane);
    integer offset;
    begin offset=(line-27'h0400000)*16+lane;decode=(offset>=67108816)?256+offset-67108816:offset;end
  endfunction
  function automatic [15:0] get_word(input integer loc);
    if(loc<256)get_word=memory[loc];else get_word=highmem[loc-256];
  endfunction
  always_comb begin
    instant_data=0;
    if(immediate)for(integer l=0;l<16;l=l+1)instant_data[l*16+:16]=get_word(decode(av_address,l));
  end
  reg prior_stall=0;reg [26:0] prev_addr;reg prev_read,prev_write;reg [31:0] prev_mask;reg [255:0] prev_data;
  always @(posedge clk)begin
    cycle<=cycle+1;delayed_valid<=0;
    if(rst)begin pending<=0;prior_stall<=0;end
    else begin
      if(prior_stall)begin check(av_read==prev_read&&av_write==prev_write&&av_address==prev_addr&&av_byteenable==prev_mask&&av_writedata==prev_data,"Avalon command changed during waitrequest");end
      prior_stall<=(av_read||av_write)&&av_waitrequest;prev_addr<=av_address;prev_read<=av_read;prev_write<=av_write;prev_mask<=av_byteenable;prev_data<=av_writedata;
      if(pending)begin
        if(delay_count==0)begin delayed_data<=pending_data;delayed_valid<=1;pending<=0;end else delay_count<=delay_count-1;
      end
      if((av_read||av_write)&&!av_waitrequest)begin
        commands<=commands+1;check(av_read!=av_write,"only one command");check(av_burstcount==1,"one 256-bit line per native command");
        check(av_address==expect_native_next&&av_address<=expect_native_last,"exact native command address/order");expect_native_next<=expect_native_next+1;
        check(av_address>=27'h0400000&&av_address<27'h0800000,"no address escapes reserved 128 MiB");
        check(!pending,"one outstanding read");
        if(av_read)begin
          reads<=reads+1;check(av_byteenable==32'hffffffff,"line reads use all lanes");
          for(integer b=0;b<16;b=b+1)begin index=decode(av_address,b);check(index>=0&&index<304,"test model range");pending_data[b*16+:16]=get_word(index);end
          if(!fast_mode)begin pending<=1;delay_count<=cycle%7;end
        end else begin
          writes<=writes+1;check($countones(av_byteenable)==2,"16-bit write mask");
          for(integer b=0;b<16;b=b+1)begin
            check(av_byteenable[2*b+:2]==0||av_byteenable[2*b+:2]==3,"paired byte lanes");
            if(av_byteenable[2*b+:2]==3)begin
              index=decode(av_address,b);
              if(index<256)memory[index]<=av_writedata[b*16+:16];else highmem[index-256]<=av_writedata[b*16+:16];
            end
          end
        end
      end
    end
    if(cycle>250000)$fatal(1,"test timeout");
  end
  task submit(input [25:0] address,input bit write_op,input [15:0] value,input [5:0] len);
    begin @(negedge clk);req_addr=address;req_write=write_op;req_wdata=value;req_len=len;expect_native_next=window_base_line+(address>>4);expect_native_last=window_base_line+((27'(address)+len-1)>>4);req_valid=1; do @(posedge clk); while(!req_ready); @(negedge clk);req_valid=0;end
  endtask
  task reply(input [15:0] expected,input bit err,input bit last);
    begin
      while(!rsp_valid)@(negedge clk);
      repeat((cycle%5))begin check(rsp_valid&&rsp_data===expected&&rsp_error==err&&rsp_last==last,"response or held response wrong");@(negedge clk);end
      check(rsp_valid&&rsp_data===expected&&rsp_error==err&&rsp_last==last,"response before consume");rsp_ready=1;@(posedge clk);@(negedge clk);rsp_ready=0;
    end
  endtask
  task bad(input [25:0] a,input bit w,input [5:0] len);
    integer old;
    begin old=commands;submit(a,w,16'hffff,len);reply(0,1,1);check(commands==old,"invalid/disabled request reached DDR3");end
  endtask
  integer overlap=0,full=0,simultaneous=0;
  always @(posedge clk) if (!rst) begin
    check(dut.count<=2,"two-line occupancy bounded");
    check(dut.count+(dut.pending?1:0)<=2,"pending reserves FIFO slot");
    if(av_read&&rsp_valid)overlap<=overlap+1;
    if(dut.count==2)full<=full+1;
    if(dut.push&&dut.pop)simultaneous<=simultaneous+1;
  end
  initial begin
    for(integer i=0;i<256;i=i+1)memory[i]=16'hf000^i;for(integer i=0;i<48;i=i+1)highmem[i]=16'h8000^i;
    repeat(4)@(negedge clk);rst=0;
    bad(0,0,1);window_enable=1;window_base_line=27'h1ffffff;bad(0,0,1);window_base_line=27'h0400000;
    bad(0,0,0);bad(0,0,33);bad(0,1,2);bad(26'h3ffffff,0,2);
    for(n=0;n<16;n=n+1)begin
      submit(n,1,16'ha500+n,1);reply(0,0,1);
      for(integer j=0;j<16;j=j+1)check(memory[j]==(j<=n?(16'ha500+j):(16'hf000^j)),"independent masked write value and neighbor preservation");
    end
    for(n=0;n<16;n=n+1)for(k=1;k<=32;k=k+1)begin
      previous_reads=reads;submit(n,0,0,k);
      for(integer j=0;j<k;j=j+1)reply(get_word(n+j),0,j==k-1);
      check(reads-previous_reads==((n+k-1)/16-n/16+1),"exact aligned line reads, no overfetch");
    end
    submit(26'h3ffffff,1,16'hbeef,1);reply(0,0,1);check(highmem[47]==16'hbeef,"last address write");for(integer j=0;j<47;j=j+1)check(highmem[j]==(16'h8000^j),"last line neighbor preservation");
    submit(26'h3fffff0,0,0,16);for(integer j=0;j<16;j=j+1)reply(highmem[32+j],0,j==15);
    // 32 legal aperture-ending bursts, all residues, exact data/line count.
    for(k=1;k<=32;k=k+1)begin
      previous_reads=reads;submit(26'(67108864-k),0,0,k);
      for(integer j=0;j<k;j=j+1)reply(highmem[48-k+j],0,j==k-1);
      check(reads-previous_reads==((k+15)/16),"no top aperture wrap/overread");
    end
    fast_mode=1;
    for(n=0;n<16;n=n+1)begin
      previous_reads=reads;submit(n,0,0,32);
      for(integer j=0;j<32;j=j+1)reply(get_word(n+j),0,j==31);
      check(reads-previous_reads==((n+31)/16+1),"same-edge native response");
    end
    fast_mode=0;
    check(overlap>0&&full>0&&simultaneous>0,"prefetch must actually overlap, fill and concurrently pop/push");

    check(writes==17,"all writes accepted once");check(reads>64,"reads span lines");
    window_enable=0;bad(0,0,1);
    $display("PASS HPS DDR prefetch %0d checks, %0d reads, %0d writes, overlap=%0d full=%0d simultaneous=%0d",checks,reads,writes,overlap,full,simultaneous);$finish;
  end
endmodule
