`timescale 1ns/1ps
// Actual opt-in AtlasOS desktop command, keyboard guard and Escape-to-text.
module tb_atlas_native_desktop_shell #(parameter ROM_WORDS=28000,FONT_FILE="atlas_native12x21.hex",POINTER_MODE=0,CURSOR_MODE=0,KEY_POLL_PC=0,COMBINED_MODE=0);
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
 reg av_readdatavalid=0,pending=0;integer cycle=0;
 wire av_waitrequest=cycle%7==1;
 wire hs,vs,de;wire [23:0] rgb;
 atlas_hps_ddr_guard guard(.*);
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(POINTER_MODE),.NATIVE_CURSOR_MMIO(CURSOR_MODE),.NATIVE_FONT_FILE(FONT_FILE))
  dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(1'b1),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
    .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));

 localparam SPAN=204960,A_BASE=32'h40000,CURSOR_BASE=32'hc0000;
 reg [15:0] rom[0:ROM_WORDS-1],model[0:SPAN-1],expected[0:SPAN-1],reset_words[0:8191];
 reg[15:0] cursor_tile[0:127],cursor_expected[0:127];
 integer cursor_writes=0,cursor_reads=0,cursor_beats=0;
 integer checks=0,reads=0,clear_writes=0,draw_writes=0,video_beats=0,vblanks=0,phase=0,read_a=0,read_reset=0,irq_accepts=0,reset_writes=0;
 integer relative,word_index,wa,lane,enabled_count;
 task ck(input logic yes,input string msg);
  if(yes!==1'b1)begin
    if(POINTER_MODE)$display("pointer meta=%h sample=%h status=%h event=%h connected=%h down=%h armed=%h pressed=%h x=%h y=%h hit=%h last=%h count=%h active=%h",
      dut.hps_mouse_meta,dut.ram_inst.ram[14061],dut.ram_inst.ram[14057],dut.ram_inst.ram[14071],dut.ram_inst.ram[14072],dut.ram_inst.ram[14073],dut.ram_inst.ram[14074],dut.ram_inst.ram[14075],dut.ram_inst.ram[14076],dut.ram_inst.ram[14077],dut.ram_inst.ram[14079],dut.ram_inst.ram[14082],dut.ram_inst.ram[14083],dut.ram_inst.ram[14084]);
    $fatal(1,"%s phase=%0d PC=%h time=%t",msg,phase,dut.cpu_pc,$time);
  end else checks=checks+1;
 endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input[4:0] addr,input[31:0] data);begin @(negedge clk);ha=addr;hd=data;hw=1;tick();@(negedge clk);hw=0;end endtask
 task load_word(input[14:0] addr,input[15:0] data);begin host_write(2,addr);host_write(3,data);host_write(0,2);repeat(2)tick();end endtask
 function automatic [15:0] lookup(input integer address);
   if(address>=A_BASE&&address<A_BASE+SPAN)lookup=model[address-A_BASE];
   else if(CURSOR_MODE&&address>=CURSOR_BASE&&address<CURSOR_BASE+128)lookup=cursor_tile[address-CURSOR_BASE];
   else if(address<8192)lookup=reset_words[address];else lookup=16'hffff;
 endfunction
 always @(posedge clk)begin
  cycle<=cycle+1;av_readdatavalid<=0;
  if(port_rst)pending<=0;
  else begin
   if(pending)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
   if((av_read||av_write)&&!av_waitrequest)begin
    ck(guard.pending&&av_burstcount==1&&av_address>=27'h0400000&&av_address<27'h0800000,"guarded native line");
    relative=(av_address-27'h0400000)*16;
    if(av_read)begin
      ck(!pending&&!av_write&&av_byteenable==32'hffffffff,"native read");
      if(relative<SPAN)begin read_reset<=read_reset+1;ck(phase<=1,"reset reader retired");end
      else if(relative>=A_BASE&&relative<A_BASE+SPAN)begin read_a<=read_a+1;ck(phase>=1,"candidate only while drawing/presenting");end
      else if(CURSOR_MODE&&relative>=CURSOR_BASE&&relative<CURSOR_BASE+128)cursor_reads<=cursor_reads+1;
      else $fatal(1,"unexpected read %h",relative);
      for(integer j=0;j<16;j=j+1)pending_data[j*16+:16]=lookup(relative+j);
      pending<=1;reads<=reads+1;
    end else begin
      ck((phase==0&&relative<8192)||(phase==1&&relative>=A_BASE&&relative<A_BASE+SPAN&&dut.vga_active_base!=A_BASE)||(CURSOR_MODE&&phase==1&&relative>=CURSOR_BASE&&relative<CURSOR_BASE+128),"boot scratch, owned invisible A, or dedicated cursor tile");
      enabled_count=0;lane=-1;
      for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)begin enabled_count=enabled_count+1;lane=j;end
       else ck(av_byteenable[j*2+:2]==0,"paired word strobe");
      ck(enabled_count==1,"one 16-bit native word");
      wa=relative+lane;word_index=wa-A_BASE;
      if(CURSOR_MODE&&wa>=CURSOR_BASE&&wa<CURSOR_BASE+128)begin
        ck(wa-CURSOR_BASE==cursor_writes&&av_writedata[lane*16+:16]===cursor_expected[cursor_writes],"exact bounded cursor tile word");
        cursor_tile[wa-CURSOR_BASE]<=av_writedata[lane*16+:16];cursor_writes<=cursor_writes+1;
      end else if(phase==0)begin
        ck(wa>=0&&wa<8192,"bounded bootstrap scratch");reset_words[wa]<=av_writedata[lane*16+:16];reset_writes<=reset_writes+1;
      end else begin
      ck(word_index>=0&&word_index<SPAN,"bounded back surface");
      if(clear_writes<SPAN)begin
        ck(word_index==clear_writes&&av_writedata[lane*16+:16]===16'h2d2d,"exact full screen clear");
        clear_writes<=clear_writes+1;
        if(clear_writes==SPAN-1)begin $display("native desktop full background clear complete");$fflush();end
      end else draw_writes<=draw_writes+1;
      model[word_index]<=av_writedata[lane*16+:16];end
    end
   end
  end
  if(!dut.rst)begin
   ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected,"no protocol/core fault");
   if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin ck(!dut.video_mem_rsp_error,"native video reply");video_beats<=video_beats+1;end
   if(dut.vblank_irq)vblanks<=vblanks+1;
   if(CURSOR_MODE&&dut.sprite_mem_rsp_valid&&dut.sprite_mem_rsp_ready)begin ck(!dut.sprite_mem_rsp_error,"cursor tile reply");cursor_beats<=cursor_beats+1;end
   if(phase==1&&clear_writes>0)begin
     ck(dut.irq_ctrl.enable&&dut.irq_ctrl.mask==8'h04,"desktop retains trusted timer IRQ");
     if(dut.cpu_irq_accept)begin ck(dut.irq_source==2,"timer IRQ only");irq_accepts<=irq_accepts+1;end
   end
  end
 end
 function automatic [23:0] rgb332(input [7:0] c);
   rgb332={{c[7:5],c[7:5],c[7:6]},{c[4:2],c[4:2],c[4:3]},{4{c[1:0]}}};
 endfunction

 task key_event(input[15:0] code);
   reg [15:0] previous;
   begin
    previous=dut.ram_inst.ram[24];host_write(5,code);
    wait(dut.ram_inst.ram[24]!=previous);
    wait(dut.ram_inst.ram[156]===dut.ram_inst.ram[24]);
    host_write(5,0);
    wait(dut.ram_inst.ram[23]===0);
   end
 endtask
 task shell_command(input string command,input [15:0] result);
   reg [15:0] previous;
   begin
    previous=dut.ram_inst.ram[187];
    for(integer j=0;j<command.len();j=j+1)key_event({8'b0,command[j]});
    key_event(128);
    wait(dut.ram_inst.ram[187]!==previous&&dut.ram_inst.ram[155]===1);#1;published();
    ck(dut.ram_inst.ram[188]===result&&!dut.native_display.path.active_mode,"combined actual shell command result");
   end
 endtask
 task mouse_event(input[9:0] x,input[8:0] y,input[3:0] buttons,input logic connected);
  reg[15:0] published;
  begin
    host_write(14,{8'ha6,connected,buttons,y,x});published=dut.hps_mouse_meta;
    ck(published[15:14]==2'b11,"native host published sample");
    // The cooperative shell can be busy publishing a text frame. Wait
    // for the actual new sequence and the real post-pointer poll return,
    // not an arbitrary cycle delay that may replace an unread sample.
    wait(dut.ram_inst.ram[14061]===published);
    wait(dut.cpu_pc===15'(KEY_POLL_PC));#1;
    $display("pointer consumed seq=%h x=%0d y=%0d buttons=%h event=%0d count=%0d",published,x,y,buttons,dut.ram_inst.ram[14082],dut.ram_inst.ram[14083]);$fflush();
  end
 endtask
 task published;
  begin
    wait(dut.native_display.path.text_front_valid&&dut.ram_inst.ram[13619]===0&&dut.ram_inst.ram[13609]===0);
  end
 endtask
 integer writes_before,sx,sy,index;
 reg [15:0] word_value;reg [7:0] colour;reg [23:0] want;
 initial begin
  $readmemh("desktop.hex",rom);$readmemh("expected.hex",expected);
  if(CURSOR_MODE)$readmemh("cursor-tile.hex",cursor_expected);
  for(integer i=0;i<128;i=i+1)cursor_tile[i]=16'hdead;
  for(integer i=0;i<SPAN;i=i+1)model[i]=16'hdead;
  for(integer i=0;i<8192;i=i+1)reset_words[i]=16'hf00d;
  for(integer i=0;i<16384;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
  repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
  wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();ck(dut.hack_plus&&dut.hps_cpu_halt,"loader halt");
  for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
  host_write(0,6);wait(dut.ram_inst.ram[155]===1);#1;published();
  ck(dut.ram_inst.ram[13722]===2&&dut.ram_inst.ram[13747]===0&&dut.ram_inst.ram[14051]===0&&dut.ram_inst.ram[16]===16'h1601,"actual OS ready and guard inactive");
  $display("desktop shell ready");$fflush();
  phase=1;
  key_event("D");key_event("E");key_event("S");key_event("K");key_event("T");key_event("O");key_event("P");
  key_event(128);wait(dut.ram_inst.ram[187]===1&&dut.ram_inst.ram[155]===1);#1;
  ck(dut.ram_inst.ram[188]===47&&dut.ram_inst.ram[14051]===1&&dut.ram_inst.ram[14050]===0,"actual GUI entry and keyboard guard");
  ck(dut.ram_inst.ram[13722]===0&&dut.ram_inst.ram[13747]===0&&dut.ram_inst.ram[13744]===0,"known displayed A");
  ck(clear_writes==SPAN&&draw_writes>0&&dut.native_display.path.active_mode&&dut.vga_active_base===A_BASE,"actual desktop scene presented");
  for(integer i=0;i<SPAN;i=i+1)ck(model[i]===expected[i],"exact full desktop shell framebuffer");
  ck(irq_accepts>0,"timer IRQ accepted during native desktop foreground");
  if(CURSOR_MODE)ck(cursor_writes==128&&dut.ram_inst.ram[14088]===1&&dut.spr_inst.flags[3:0]===0,"cursor initialized and hidden");
  $display("native DESKTOP entry PASS, %0d timer IRQs, %0d draw words",irq_accepts,draw_writes);$fflush();
  phase=2;
  // One actual composited pixel; standalone desktop test checks all pixels.
  wait(dut.native_display.path.hcount==100&&dut.native_display.path.vcount==100);#0.001;
  sx=97*427/640;sy=100*2/3;index=sy*427+sx/2;word_value=expected[index];colour=sx%2?word_value[7:0]:word_value[15:8];want=rgb332(colour);
  ck(de&&rgb===want&&!dut.vga_scanout_underflow,"actual desktop shell pixel");
  writes_before=draw_writes;key_event("X");
  ck(dut.ram_inst.ram[157]===0&&dut.ram_inst.ram[14051]===1&&dut.native_display.path.active_mode&&draw_writes==writes_before,"ordinary key cannot reach hidden CLI");
  if(POINTER_MODE)begin
    ck(dut.ram_inst.ram[14084]===1&&dut.ram_inst.ram[14083]===0&&dut.ram_inst.ram[14078]===0,"pointer init after present");
    mouse_event(600,95,1,1);mouse_event(600,95,0,1);
    ck(dut.ram_inst.ram[14083]===0&&dut.ram_inst.ram[14078]===1,"held reconnect does not click");
    if(CURSOR_MODE)begin
       wait(dut.spr_inst.cache_present[0]&&dut.spr_inst.cache_x[9:0]==600&&dut.spr_inst.cache_y[8:0]==95);
       wait(dut.native_display.path.hcount==(600*640+426)/427+3&&dut.native_display.path.vcount==(95*3+1)/2);
       #0.001;ck(de&&rgb===24'h000000&&!dut.vga_scanout_underflow,"actual pointer black outline");
       wait(dut.native_display.path.hcount==(601*640+426)/427+3&&dut.native_display.path.vcount==(95*3+1)/2);
       #0.001;word_value=expected[95*427+601/2];ck(de&&rgb===rgb332(word_value[7:0]),"actual pointer transparent underlying pixel");
    end
    mouse_event(60,100,1,1);mouse_event(60,100,0,1);
    ck(dut.ram_inst.ram[14082]===8&&dut.ram_inst.ram[14083]===1&&dut.native_display.path.active_mode,"disk semantic event only");
    mouse_event(600,95,1,1);mouse_event(60,100,1,1);mouse_event(600,95,0,1);
    ck(dut.ram_inst.ram[14083]===1&&dut.native_display.path.active_mode,"drag cancels");
    mouse_event(600,95,1,1);mouse_event(600,95,0,0);mouse_event(600,95,0,1);
    ck(dut.ram_inst.ram[14083]===1,"disconnect cancels");
    mouse_event(600,95,1,1);mouse_event(600,95,0,1);
    ck(dut.ram_inst.ram[14082]===1&&dut.ram_inst.ram[14083]===2,"close semantic event");
  end else key_event(140);
  wait(dut.ram_inst.ram[187]===2&&dut.ram_inst.ram[155]===1);#1;published();
  ck(dut.ram_inst.ram[188]===40&&dut.ram_inst.ram[14051]===0&&!dut.native_display.path.active_mode&&draw_writes==writes_before,"Escape confirmed TEXT and releases keyboard guard");
  if(POINTER_MODE)ck(dut.ram_inst.ram[14084]===0&&dut.ram_inst.ram[14078]===0,"acknowledged text disconnects pointer");
  if(CURSOR_MODE)ck(dut.spr_inst.flags[3:0]===0&&cursor_writes==128&&cursor_reads>0&&cursor_beats>=128&&!dut.sprite_sys_fault&&!dut.sprite_deadline_miss,"cursor hidden after confirmed TEXT, no repeated tile writes");
  if(COMBINED_MODE)begin
     ck(ROM_WORDS<32768&&dut.ram_inst.ram[14140]===0,"combined ROM and empty monitor stage");
     shell_command("PUTHEX 002A",56);
     ck(dut.ram_inst.ram[14140]===1&&dut.ram_inst.ram[14200]===42&&dut.ram_inst.ram[14624]===0,"actual stored canonical word after desktop");
     shell_command("LIST 0",57);
     ck(dut.ram_inst.ram[14140]===1&&dut.ram_inst.ram[14200]===42,"LIST leaves word intact");
     shell_command("PUTHEX 8000",54);
     ck(dut.ram_inst.ram[14140]===1&&dut.ram_inst.ram[14200]===42,"invalid canonical word rejected after desktop");
     $display("combined ROM monitor ingress/LIST/rejection PASS");$fflush();
  end
  @(negedge clk);quiesce_request=1;wait(quiescent);#1;ck(!enabled,"protected revoke");
  $display("PASS actual native desktop shell %0d checks, %0d boot writes, %0d clear writes, %0d draw writes, %0d DDR reads, %0d video words, %0d timer IRQs, %0d cursor writes, %0d cursor beats",checks,reset_writes,clear_writes,draw_writes,reads,video_beats,irq_accepts,cursor_writes,cursor_beats);$finish;
 end
 initial begin #600000000;$fatal(1,"desktop timeout phase=%0d clear=%0d draw=%0d",phase,clear_writes,draw_writes);end
endmodule
