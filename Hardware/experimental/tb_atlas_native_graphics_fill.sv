`timescale 1ns/1ps
// Real Atlas native core + guarded DDR backend, with a case-based
// independent native-word memory oracle. The HPS loader loads the real
// trusted guest driver once. Fixture writes only arguments while HALTed.
module tb_atlas_native_graphics_fill #(parameter ROM_WORDS=773,CASES=10,FONT_FILE="atlas_native12x21.hex");
 reg clk=0,pix=0;always #10 clk=~clk;always #6.7340067 pix=~pix;
 reg [1:0] key=2'b10;reg [3:0] sw=1;
 reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;wire [31:0] hr;
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
 wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 reg port_rst=1,hps_ready=1,cfg_verified=1,enable_request=0,quiesce_request=0;
 reg [26:0] cfg_base_line=27'h0400000;wire enabled,quiescent,config_rejected,port_reset_active;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
 wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg [255:0] av_readdata=0,pending_data;
 reg av_readdatavalid=0,pending=0;integer delay_count=0,cycle=0;
 wire av_waitrequest=cycle%5==1;
 atlas_hps_ddr_guard guard(.*);
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_FONT_FILE(FONT_FILE))
  dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(1'b1),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_HS(),.HDMI_TX_VS(),.HDMI_TX_DE(),.HDMI_TX_D(),
    .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),
    .HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));
 localparam SPAN=204960;
 reg [15:0] rom[0:ROM_WORDS-1];
 reg [31:0] cases[0:CASES*13-1];
 reg [15:0] model[0:SPAN-1];
 integer tag[0:SPAN-1];
 integer case_tag=0,x0,y0,x1,y1,color,target,expected_status,expected_words,case_writes=0;
 integer checks=0,native_reads=0,total_writes=0,video_beats=0,bank_reads=0,dma_reads=0;
 integer surface=0,word_index,relative,row,pair,lane,enabled_count,wa;
 reg case_running=0;
 reg [15:0] expected,previous;
 function automatic [15:0] original(input integer address);
   original={8'(address*37+17),8'(address*61+93)};
 endfunction
 function automatic [15:0] lookup(input integer address);
   integer off;
   begin off=address-surface;
    if(case_running&&off>=0&&off<SPAN&&tag[off]===case_tag)lookup=model[off];
    else lookup=original(address);
   end
 endfunction
 task ck(input logic yes,input string msg);
   if(yes!==1'b1)$fatal(1,"%s case=%0d PC=%h time=%t",msg,case_tag,dut.cpu_pc,$time);else checks=checks+1;
 endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input[4:0] addr,input[31:0] data);
   begin @(negedge clk);ha=addr;hd=data;hw=1;tick();@(negedge clk);hw=0;end
 endtask
 task load_word(input[14:0] addr,input[15:0] data);
   begin host_write(2,addr);host_write(3,data);host_write(0,2);repeat(2)tick();end
 endtask
 always @(posedge clk)begin
   cycle<=cycle+1;av_readdatavalid<=0;
   if(port_rst)pending<=0;
   else begin
     if(pending)begin
       if(delay_count==0)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
       else delay_count<=delay_count-1;
     end
     if((av_read||av_write)&&!av_waitrequest)begin
       ck(guard.pending&&av_burstcount==1&&av_address>=27'h0400000&&av_address<27'h0800000,"guard-owned native line");
       relative=(av_address-27'h0400000)*16;
       if(av_read)begin
         ck(!pending&&!av_write&&av_byteenable==32'hffffffff,"full native read");
         ck(relative<SPAN||(case_running&&relative>=surface&&relative<surface+SPAN),"read stays in reset scanout or owned candidate");
         for(integer j=0;j<16;j=j+1)pending_data[j*16+:16]=lookup(relative+j);
         pending<=1;delay_count<=cycle%5;native_reads<=native_reads+1;
       end else begin
         ck(case_running&&expected_status==0&&expected_words>0&&target<2,"native write only during valid back drawing");
         enabled_count=0;lane=-1;
         for(integer j=0;j<16;j=j+1)begin
           if(av_byteenable[j*2+:2]==3)begin enabled_count=enabled_count+1;lane=j;end
           else ck(av_byteenable[j*2+:2]==0,"no partial native byte lane");
         end
         ck(enabled_count==1,"exact one 16-bit native word strobe");
         wa=relative+lane;word_index=wa-surface;
         ck(word_index>=0&&word_index<SPAN,"inside selected back surface");
         row=word_index/427;pair=(word_index%427)*2;
         ck(row>=y0&&row<y1&&pair<x1&&pair+1>=x0,"inside clipped rectangle word");
         ck(tag[word_index]!==case_tag,"one write per expected word");
         previous=original(wa);
         expected={ (pair>=x0&&pair<x1)?8'(color):previous[15:8],
                    (pair+1>=x0&&pair+1<x1)?8'(color):previous[7:0]};
         ck(av_writedata[lane*16+:16]===expected,"packed RGB332/adjacent byte preservation");
         tag[word_index]<=case_tag;model[word_index]<=av_writedata[lane*16+:16];
         case_writes<=case_writes+1;total_writes<=total_writes+1;
       end
     end
   end
   if(!dut.rst)begin
     ck(!dut.memory_protocol_fault&&!config_rejected&&!dut.bank_fault,"no protocol/CPU fault");
     if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin ck(!dut.video_mem_rsp_error,"actual video reply");video_beats<=video_beats+1;end
     if(dut.bank_mem_req_valid&&dut.bank_mem_req_ready&&!dut.bank_mem_req_write)bank_reads<=bank_reads+1;
     if(dut.blit_mem_req_valid&&dut.blit_mem_req_ready&&!dut.blit_mem_req_write)dma_reads<=dma_reads+1;
   end
 end
 integer before_writes,before_bank,before_dma,before_video;
 initial begin
   $readmemh("fill.hex",rom);$readmemh("cases.hex",cases);
   repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
   wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();
   ck(dut.hack_plus&&dut.hps_cpu_halt,"protected native boot halt");
   for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
   for(integer c=0;c<CASES;c=c+1)begin
     host_write(0,4);repeat(4)tick();ck(dut.hps_cpu_halt,"test input only while halted");
     @(negedge clk);case_tag=c+1;case_writes=0;
     target=cases[c*13+5];surface=target==1?32'h80000:32'h40000;
     expected_status=cases[c*13+7];x0=cases[c*13+8];y0=cases[c*13+9];x1=cases[c*13+10];y1=cases[c*13+11];expected_words=cases[c*13+12];
     color=cases[c*13+4];
     for(integer j=0;j<5;j=j+1)dut.ram_inst.ram[13700+j]=cases[c*13+j][15:0];
     dut.ram_inst.ram[13721]=16'(target);dut.ram_inst.ram[13722]=cases[c*13+6][15:0];dut.ram_inst.ram[13743]=0;
     case_running=1;before_bank=bank_reads;before_dma=dma_reads;before_video=video_beats;before_writes=total_writes;
     host_write(0,6);wait(dut.ram_inst.ram[13743]===16'h1);#1;
     ck(dut.ram_inst.ram[13723]===16'(expected_status),"actual driver result");
     ck(case_writes==expected_words&&total_writes-before_writes==expected_words,"exact native changed-word count");
     ck({1'b0,dut.bank_window.write_protect,dut.bank_window.bank_index}===16'h400b,"full bank selector restored incl WP");
     ck(!dut.blit_inst.busy,"blitter completed");
     if(expected_words>0&&x0%2)ck(bank_reads-before_bank==y1-y0,"exact CPU odd-edge read count");
     else ck(bank_reads==before_bank,"no unnecessary CPU edge reads");
     if(expected_words>0&&x1%2&&x1>x0+x0%2)ck(dma_reads-before_dma==y1-y0,"exact blitter odd-right read count");
     // All successfully written memory words were checked at actual
     // native acceptance; unique count proves no missed/duplicate word.
     for(integer j=0;j<5;j=j+1)ck(dut.ram_inst.ram[13700+j]===cases[c*13+j][15:0],"caller args preserved");
     case_running=0;
     $display("native fill case %0d status=%0d writes=%0d video_beats=%0d",c,expected_status,expected_words,video_beats-before_video);
   end
   // Classic isolation with same compiled routine. It may read the
   // capability but no bank/blitter request can reach the guard.
   @(negedge clk);quiesce_request=1;wait(quiescent);
   @(negedge clk);key[0]=0;sw[0]=0;repeat(6)tick();@(negedge clk);key[0]=1;repeat(10)tick();
   ck(!dut.hack_plus&&dut.hps_cpu_halt,"Classic boot halt");
   @(negedge clk);dut.ram_inst.ram[13700]=0;dut.ram_inst.ram[13701]=0;dut.ram_inst.ram[13702]=1;dut.ram_inst.ram[13703]=1;dut.ram_inst.ram[13704]=255;
   dut.ram_inst.ram[13721]=0;dut.ram_inst.ram[13722]=2;dut.ram_inst.ram[13743]=0;
   before_writes=total_writes;before_bank=bank_reads;before_video=video_beats;
   host_write(0,6);wait(dut.ram_inst.ram[13743]===16'h1);#1;
   ck(dut.ram_inst.ram[13723]===16'd2&&total_writes==before_writes&&bank_reads==before_bank&&video_beats==before_video&&!req_valid,"Classic capability isolation");
   ck(client_drained,"CPU bridge drained");
   $display("PASS real native guest FILL %0d cases + Classic, %0d checks, %0d writes, %0d native reads, %0d video beats, %0d bank reads, %0d DMA reads",CASES,checks,total_writes,native_reads,video_beats,bank_reads,dma_reads);$finish;
 end
 initial begin #250000000;$fatal(1,"native fill timeout case %0d",case_tag);end
endmodule
