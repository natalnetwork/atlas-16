`timescale 1ns/1ps
// Actual native blitter -> shared arbiter -> client bridge -> DDR guard/backend.
// Independent synthetic peer, no CPU, physical board, video pixel or bandwidth claim.
// CONTEND=1 is a saturated independent 32-word read master. CONTEND=2
// requests one 32-word read every 117 clocks (slightly above native 854x480x60
// mean source word demand at 45 MHz). CONTEND=3 uses actual native source
// row burst sizes (13*32 + 11 words per row) at a slightly conservative
// 111-clock mean command cadence. Neither is a raster deadline oracle.
module tb_atlas_blitter_ddr_budget #(parameter integer CONTEND=0);
 reg clk=0;always #11.111 clk=~clk;
 reg rst=1,port_rst=1,enable_request=0;
 reg [3:0] ra=0;reg [15:0] wd=0;reg wr=0;wire [15:0] status;
 wire [26:0] blit_addr;wire blit_we,blit_req,blit_ready,blit_ack,blit_err,irq_done,irq_error;
 wire [15:0] blit_wdata,blit_rdata;
 blitter #(.NATIVE_854(1)) blit(.clk(clk),.rst(rst),.reg_addr(ra),.reg_wdata(wd),.reg_write(wr),.reg_rdata(status),
  .sdram_addr(blit_addr),.sdram_we(blit_we),.sdram_wdata(blit_wdata),.sdram_rdata(blit_rdata),
  .sdram_req(blit_req),.sdram_ready(blit_ready),.sdram_ack(blit_ack),.sdram_error(blit_err),.irq_done(irq_done),.irq_error(irq_error));
 localparam [25:0] DEST=26'h080000,FRONT=26'h040000;
 localparam integer WORDS=854*480/2;
 reg running=0,video_pending=0;
 reg [25:0] video_addr=FRONT;
 integer next_video_cycle=0,video_beats=0,video_commands=0,video_index=0,video_expected_words=0,video_col=0,video_pending_len=0,blit_words=0,raw_writes=0,done_count=0,error_count=0,cycles=0;
 wire [4:0] ready,rvalid,rerror,rlast;
 wire [79:0] rdata;
 wire video_req=CONTEND&&running&&!video_pending&&(CONTEND==1||cycles>=next_video_cycle);
 wire [5:0] video_len=CONTEND==3&&video_col==13?6'd11:6'd32;
 assign blit_ready=ready[1];assign blit_ack=rvalid[1];
 assign blit_err=rerror[1];assign blit_rdata=rdata[31:16];
 wire bus_valid,bus_ready,bus_write,bus_rvalid,bus_rready,bus_rerror,bus_rlast,protocol_fault;
 wire [25:0] bus_addr;wire [5:0] bus_len;wire [15:0] bus_wdata,bus_rdata;
 atlas_mem_burst_arbiter #(.MASTERS(5),.MAX_BURST(32)) arb(
   .clk(clk),.rst(rst),.req_valid({2'b00,video_req,blit_req,1'b0}),.req_ready(ready),
   .req_addr({52'b0,video_addr,blit_addr[25:0],26'b0}),.req_write({3'b000,blit_we,1'b0}),
   .req_wdata({48'b0,blit_wdata,16'b0}),.req_len({12'b0,video_len,6'd1,6'd1}),
   .rsp_valid(rvalid),.rsp_ready(5'b00110),.rsp_rdata(rdata),.rsp_error(rerror),.rsp_last(rlast),
   .mem_req_valid(bus_valid),.mem_req_ready(bus_ready),.mem_req_addr(bus_addr),
   .mem_req_write(bus_write),.mem_req_wdata(bus_wdata),.mem_req_len(bus_len),
   .mem_rsp_valid(bus_rvalid),.mem_rsp_ready(bus_rready),.mem_rsp_rdata(bus_rdata),
   .mem_rsp_error(bus_rerror),.mem_rsp_last(bus_rlast),.protocol_fault(protocol_fault));
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
 wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 atlas_ddr_client_bridge bridge(.clk(clk),.port_rst(port_rst),.client_rst(rst),
   .c_req_valid(bus_valid),.c_req_write(bus_write),.c_req_addr(bus_addr),.c_req_wdata(bus_wdata),.c_req_len(bus_len),.c_req_ready(bus_ready),
   .c_rsp_valid(bus_rvalid),.c_rsp_error(bus_rerror),.c_rsp_last(bus_rlast),.c_rsp_data(bus_rdata),.c_rsp_ready(bus_rready),
   .m_req_valid(req_valid),.m_req_write(req_write),.m_req_addr(req_addr),.m_req_wdata(req_wdata),.m_req_len(req_len),.m_req_ready(req_ready),
   .m_rsp_valid(rsp_valid),.m_rsp_error(rsp_error),.m_rsp_last(rsp_last),.m_rsp_data(rsp_data),.m_rsp_ready(rsp_ready),.drained(client_drained));
 wire enabled,quiescent,config_rejected,port_reset_active;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
 wire [255:0] av_writedata,av_readdata;wire [31:0] av_byteenable;
 wire av_waitrequest,av_readdatavalid;
 atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(1'b1),.cfg_verified(1'b1),
   .enable_request(enable_request),.quiesce_request(1'b0),.cfg_base_line(27'h0400000),.*);
 atlas_test_ddr_peer peer(.clk(clk),.rst(port_rst),.*);
 always @(posedge clk)begin
   if(!rst)begin
     cycles<=cycles+1;
     if(irq_done)done_count<=done_count+1;
     if(irq_error)error_count<=error_count+1;
     if(blit_req&&blit_ready)begin
       if(!blit_we||blit_addr!==27'(DEST+blit_words)||blit_wdata!==16'ha5a5)$fatal(1,"logical fill word %0d addr=%h",blit_words,blit_addr);
       blit_words<=blit_words+1;
     end
     if(av_write&&!av_waitrequest)begin
       integer w,lane;reg [255:0] expected;w=DEST+raw_writes;lane=w%16;expected=0;expected[lane*16+:16]=16'ha5a5;
       if(av_address!==27'h0400000+27'(w/16)||av_byteenable!==(32'h3<<(2*lane))||av_writedata!==expected||av_burstcount!=1)
          $fatal(1,"actual DDR write %0d addr=%h mask=%h",raw_writes,av_address,av_byteenable);
       raw_writes<=raw_writes+1;
     end
     if(video_req&&ready[2])begin
       video_pending<=1;video_commands<=video_commands+1;video_index<=0;
       next_video_cycle<=next_video_cycle+(CONTEND==3?111:117);
       video_pending_len<=video_len;video_expected_words<=video_expected_words+video_len;
       video_addr<=video_addr+26'(video_len)==FRONT+26'(WORDS)?FRONT:video_addr+26'(video_len);
       if(CONTEND==3)video_col<=video_col==13?0:video_col+1;
     end
     if(rvalid[2])begin
       if(!video_pending||rerror[2]||rdata[47:32]!==16'd0||rlast[2]!==(video_index==video_pending_len-1))$fatal(1,"contending burst framing/data");
       video_beats<=video_beats+1;
       if(rlast[2])video_pending<=0;
       else video_index<=video_index+1;
     end
     if(protocol_fault||blit_err||irq_error)$fatal(1,"unexpected protocol/blitter fault");
   end
 end
 task tick;@(posedge clk);#1;endtask
 task cfg(input [3:0] a,input [15:0] d);@(negedge clk);ra=a;wd=d;wr=1;tick;@(negedge clk);wr=0;endtask
 integer begin_cycle,elapsed;
 initial begin
   repeat(10)tick;@(negedge clk);port_rst=0;
   repeat(3)tick;@(negedge clk);enable_request=1;tick;@(negedge clk);enable_request=0;repeat(3)tick;
   if(!enabled||config_rejected)$fatal(1,"synthetic qualified guard");
   @(negedge clk);rst=0;repeat(3)tick;
   cfg(2,DEST[15:0]);cfg(3,{6'b0,DEST[25:16]});cfg(4,854);cfg(5,480);cfg(6,16'ha5);cfg(8,1);
   @(negedge clk);running=1;begin_cycle=cycles;next_video_cycle=cycles;cfg(9,1);
   ra=10;#1;
   while(status[0]&&cycles-begin_cycle<20000000)begin
      tick;if((cycles-begin_cycle)%1000000==0)begin $display("BUDGET contend=%0d cycles=%0d writes=%0d video_beats=%0d",CONTEND,cycles-begin_cycle,raw_writes,video_beats);$fflush;end
   end
   elapsed=cycles-begin_cycle;running=0;repeat(100)tick;
   if(status!==0||blit_words!=WORDS||raw_writes!=WORDS||done_count!=1||error_count!=0||video_pending||!client_drained||video_expected_words!=video_beats)
      $fatal(1,"fill terminal status %h words=%0d writes=%0d video=%0d/%0d",status,blit_words,raw_writes,video_beats,video_commands);
   if(CONTEND==2 && (video_commands<elapsed/118-2 || video_commands>elapsed/117+2))$fatal(1,"periodic source-demand scheduler drift");
   if(CONTEND==3 && (video_commands<elapsed/112-2 || video_commands>elapsed/111+2))$fatal(1,"native row-burst scheduler drift");
   if((CONTEND!=0)!=(video_beats>0))$fatal(1,"missing/extraneous contention");
   $display("PASS full 854x480 fill, contend=%0d cycles=%0d writes=%0d independent_video_words=%0d commands=%0d, model only",CONTEND,elapsed,raw_writes,video_beats,video_commands);$finish;
 end
 initial begin #600000000;$fatal(1,"budget watchdog");end
endmodule
