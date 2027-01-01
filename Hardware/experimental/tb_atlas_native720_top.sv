`timescale 1ns/1ps
// Actual native 720p core and guarded DDR memory model, no physical HPS.
// Use real HPS ROM loader, Classic screen and guest text/mode MMIO.
module tb_atlas_native720_top #(parameter ROM_WORDS=41,parameter FONT_FILE="atlas_native12x21.hex",parameter integer SYS_HZ=50_000_000);
 reg clk=0,pix=0,pix_run=1;always #(500000000.0/SYS_HZ) clk=~clk;always #6.734 if(pix_run) pix=~pix;
 reg [1:0] key=2'b10;reg [3:0] sw=0;reg locked=1;
 reg [4:0] ha=0;reg [31:0] hd=0;reg hw=0;wire [31:0] hr;
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
 wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 reg port_rst=1,hps_ready=1,cfg_verified=1,enable_request=0,quiesce_request=0;
 reg [26:0] cfg_base_line=27'h0400000;wire enabled,quiescent,config_rejected,port_reset_active;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
 wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg [255:0] av_readdata=0,pending_data;
 reg av_readdatavalid=0,pending=0,accepted_in_window=0;integer delay_count=0,cycle=0;
 wire av_waitrequest=cycle%7==1;
 wire hdmi_clk,hs,vs,de;wire [23:0] rgb;
 atlas_hps_ddr_guard guard(.*);
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_FONT_FILE(FONT_FILE),.SYSTEM_CLOCK_HZ(SYS_HZ))
   dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(locked),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(hdmi_clk),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
    .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),
    .SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),
    .HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));
 integer checks=0,reads=0,sprite_reads=0,video_beats=0;
 function automatic [15:0] pattern(input [25:0] addr);
   pattern={addr[7:0]^8'had,addr[15:8]^8'h56};
 endfunction
 function automatic [23:0] rgb332(input [7:0] c);
   rgb332={c[7:5],c[7:5],c[7:6],c[4:2],c[4:2],c[4:3],{4{c[1:0]}}};
 endfunction
 task ck(input logic yes,input string msg);
   if(yes!==1'b1)$fatal(1,"%s PC=%h",msg,dut.cpu_pc);else checks=checks+1;
 endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input [4:0] a,input [31:0] d);
   begin @(negedge clk);ha=a;hd=d;hw=1;tick();@(negedge clk);hw=0;end
 endtask
 task load_word(input [14:0] addr,input [15:0] word);
   begin host_write(2,addr);host_write(3,word);host_write(0,2);repeat(2)tick();end
 endtask
 task board_reset(input bit plus);
   begin @(negedge clk);key[0]=0;sw[0]=plus;repeat(6)tick();
      @(negedge clk);key[0]=1;repeat(10)tick();
      ck(dut.hack_plus==plus&&!dut.rst&&dut.hps_cpu_halt,"DIP/reset and boot halt");end
 endtask
 always @(posedge clk)begin
   cycle<=cycle+1;av_readdatavalid<=0;
   if(port_rst)begin pending<=0;accepted_in_window<=0;end else begin
     // Accepted before revoke: the entire logical request owns its window until terminal response.
     if(req_valid&&req_ready)begin
       ck(enabled&&!quiesce_request&&!accepted_in_window,"new logical request only in active window");
       accepted_in_window<=1;
     end
     if(rsp_valid&&rsp_ready&&rsp_last)begin
       ck(accepted_in_window,"terminal response belongs to accepted request");accepted_in_window<=0;
     end
     if(quiesce_request)ck(!(req_valid&&req_ready),"no new request during quiesce");
     if(pending)begin if(delay_count==0)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
        else delay_count<=delay_count-1;end
     if((av_read||av_write)&&!av_waitrequest)begin
       ck(accepted_in_window&&av_read&&!av_write&&!pending&&av_burstcount==1&&av_byteenable==32'hffffffff,"guarded native read");
       ck((av_address>=27'h0400000&&av_address<27'h0400000+27'd12810)||
          (av_address>=27'h0410000&&av_address<27'h0410008),"native video or sprite region only");
       if(av_address>=27'h0410000&&av_address<27'h0410008)sprite_reads<=sprite_reads+1;
       for(integer k=0;k<16;k=k+1)pending_data[k*16+:16]=pattern(26'((av_address-27'h0400000)*16+k));
       pending<=1;delay_count<=cycle%7;reads<=reads+1;
     end
   end
   if(!dut.rst)begin
     ck(!dut.memory_protocol_fault&&!config_rejected,"no host protocol faults");
     if(!dut.hack_plus)ck(!req_valid&&!dut.video_mem_req_valid&&!dut.DISPLAY720_MMIO_SELECT&&!dut.TEXT854_MMIO_SELECT,"Classic isolation");
     if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin ck(!dut.video_mem_rsp_error,"actual video read response");video_beats<=video_beats+1;end
   end
 end
 reg [15:0] program_words[0:ROM_WORDS-1];reg [11:0] font[0:8191];
 integer x,y,sx,sy;reg [15:0] w;
 initial begin
   ck(dut.uart_inst.CLK_HZ==SYS_HZ&&dut.rtc_inst.TICKS_PER_SEC==SYS_HZ&&dut.snd_inst.midi.CLOCKS_PER_BIT==SYS_HZ/31250,"clock-dependent consumer parameters");
   $readmemh("probe.hex",program_words);$readmemh(FONT_FILE,font);
   repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
   wait(enabled);board_reset(0);
   load_word(0,16'h4000);load_word(1,16'hefc8);load_word(2,16'h0002);load_word(3,16'hea87);
   host_write(0,6);
   wait(dut.ram_inst.framebuffer[0]===16'h1);
   wait(dut.native_display.classic_h==131&&dut.native_display.classic_v==104);#0.001;ck(de&&rgb==24'hffffff,"actual Classic first doubled pixel");
   wait(dut.native_display.classic_h==132&&dut.native_display.classic_v==104);#0.001;ck(de&&rgb==24'hffffff,"second doubled pixel");
   wait(dut.native_display.classic_h==133&&dut.native_display.classic_v==104);#0.001;ck(de&&rgb==0,"next original bit is black");
   ck(reads==0,"Classic never fetches DDR");
   board_reset(1);
   for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),program_words[i]);
   host_write(0,6);
   wait(dut.ram_inst.ram[23]===16'h1);
   ck(dut.ram_inst.ram[20]===16'h8000&&dut.ram_inst.ram[21]===16'd854&&dut.ram_inst.ram[22]===16'd480,"guest mode capability and real 854 blitter geometry");
   wait(dut.native_display.path.text_h==0&&dut.native_display.path.text_v==0);
   for(y=0;y<21;y=y+1)begin
     for(x=0;x<12;x=x+1)begin
       wait(dut.native_display.path.text_h==x+7&&dut.native_display.path.text_v==y+3);#0.001;
       ck(de&&rgb===(font[65*32+y][11-x]?24'hffff00:24'h0000aa),"actual guest text glyph");
     end
   end
   host_write(5,65);wait(dut.ram_inst.ram[24]===16'h1);
   wait(dut.native_display.path.hcount==103&&dut.native_display.path.vcount==100);#0.001;
   sx=100*427/640;sy=100*2/3;w=pattern(26'(sy*427+sx/2));
   ck(de&&rgb===rgb332(sx%2?w[7:0]:w[15:8]),"actual selected DDR graphics pixel");
   ck(reads>0&&video_beats>0&&!dut.vga_scanout_underflow,"real video master and no frame underflow");
   wait(dut.native_display.path.hcount==128&&dut.native_display.path.vcount==125);#0.001;
   sx=125*427/640;sy=125*2/3;w=pattern(26'h100000+26'((sy-80)*8+(sx-80)/2));
   ck(de&&rgb===rgb332((sx-80)%2?w[7:0]:w[15:8]),"actual sprite tile overlays selected DDR graphics");
   ck(sprite_reads>0&&!dut.sprite_deadline_miss&&!dut.sprite_sys_fault,"real sprite master and cache deadline");
   // Request quiesce before any shared board reset/release.
   @(negedge clk);quiesce_request=1;wait(quiescent);#1;ck(!accepted_in_window&&!pending&&!av_read&&!av_write,"drain completed with no outstanding request");
   @(negedge clk);key[0]=0;repeat(8)tick();ck(!req_valid&&!de,"drained reset");
   // Exact core reset conditioner: assert with stopped receiving clock,
   // release system reset while stopped, and require two pixel edges
   // plus the existing additional video reset stage.
   @(negedge pix);pix_run=0;#1;key[0]=1;repeat(10)tick();
   ck(!dut.rst&&dut.external_720p.reset_pipe==2'b11&&dut.video_rst,"core reset release waits for pixel clock");
   key[0]=0;#0.001;ck(dut.external_720p.reset_pipe==2'b11&&dut.video_rst,"core async assertion held");
   key[0]=1;repeat(10)tick();ck(!dut.rst&&dut.external_720p.reset_pipe==2'b11,"second stopped pixel reset");
   pix_run=1;@(posedge pix);#0.001;ck(dut.external_720p.reset_pipe==2'b10&&dut.video_rst,"core first pixel edge holds");
   @(posedge pix);#0.001;ck(dut.external_720p.reset_pipe==2'b00&&dut.video_rst,"core second pixel edge releases conditioner only");
   @(posedge pix);#0.001;ck(!dut.video_rst,"core third pixel edge releases video");
   $display("PASS native 720p actual Atlas top %0d checks, %0d native reads, %0d sprite native reads, %0d video beats",checks,reads,sprite_reads,video_beats);$finish;
 end
 initial begin #80000000;$fatal(1,"native top timeout");end
endmodule
