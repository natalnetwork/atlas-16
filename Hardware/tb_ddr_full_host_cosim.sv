`timescale 1ns/1ps
// Real Atlas top + full profile + capability controller + guarded
// synthetic native DDR model. No physical HPS memory.
module tb_ddr_full_host_cosim #(parameter TEXT_PROFILE=0, MODE_PROFILE=0, INTEGRATED_NATIVE=0, GFX_PROFILE=0, NATIVE_POINTER=0, FONT_FILE="atlas_text8x14.hex");
 reg clk=0;always #10 clk=~clk;
 reg integrated_pix=0;always #6.7340067 integrated_pix=~integrated_pix;
 reg port_rst=1;wire [4:0] host_addr;wire [31:0] host_wdata,host_rdata;wire host_write,host_read;
 reg [4:0] avs_addr=0;reg [31:0] avs_wdata=0;reg avs_read=0,avs_write=0;
 wire waitrequest,rv,wv,agent_fault;wire [31:0] avs_rdata;wire [1:0] avs_response;
 atlas_hps_avalon_agent #(.NATIVE_POINTER(NATIVE_POINTER)) agent(.clk(clk),.rst(port_rst),.avs_address(avs_addr),.avs_writedata(avs_wdata),.avs_byteenable(4'hf),.avs_read(avs_read),.avs_write(avs_write),.avs_waitrequest(waitrequest),.avs_readdata(avs_rdata),.avs_readdatavalid(rv),.avs_writeresponsevalid(wv),.avs_response(avs_response),.mailbox_addr(host_addr),.mailbox_wdata(host_wdata),.mailbox_read(host_read),.mailbox_write(host_write),.mailbox_rdata(host_rdata),.protocol_fault(agent_fault));
 wire hps_ready,cfg_verified,enable_request,quiesce_request,client_hold,client_drained;
 wire [26:0] cfg_base_line;wire guard_enabled,guard_quiescent,guard_config_rejected,port_reset_active;
 wire [31:0] core_rdata,host_core_rdata;wire core_write,core_read;
 atlas_ddr_full_profile profile(.*);
 atlas_ddr_host_control ctl(.clk(clk),.port_rst(port_reset_active),.clock_ready(1'b1),.host_addr(host_addr),.host_wdata(host_wdata),.host_write(host_write),.host_read(host_read),.core_rdata(host_core_rdata),.host_rdata(host_rdata),.core_write(core_write),.core_read(core_read),.guard_enabled(guard_enabled),.guard_quiescent(guard_quiescent),.guard_config_rejected(guard_config_rejected),.client_drained(client_drained),.hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.client_hold(client_hold),.cfg_base_line(cfg_base_line));
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready;wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 wire text_sel,text_write,text_rst;wire [1:0] text_offset;
 wire [15:0] text_wdata,text_rdata,observed_cell;
 reg [31:0] op,index,data,result;
 wire [3:0] text_status;
 wire text_pixel_clk,native_de,native_hs,native_vs;
 wire [10:0] native_h;
 wire [9:0] native_v;
 wire [23:0] native_rgb;
 wire mode_sel,mode_write,mode_rst,mode_offset;
 wire [15:0] mode_wdata,mode_rdata;
 wire mode_busy,mode_reject,mode_active,display_de,display_hs,display_vs;
 wire [23:0] display_rgb,core_rgb;
 wire core_de,core_hs,core_vs;
 reg [11:0] native_font[0:8191];
 generate if(TEXT_PROFILE==2)begin:native_reference
  initial $readmemh(FONT_FILE,native_font);
 end endgenerate
 atlas16_top #(.USE_HPS_DDR(1),.PIXEL_PHASE_SHIFT(1),.HPS_BOOT_HALT(1),.TEXT854_MMIO(TEXT_PROFILE!=0),.DISPLAY720_MMIO(MODE_PROFILE),.NATIVE_720P(INTEGRATED_NATIVE),.NATIVE_POINTER_MMIO(NATIVE_POINTER),.NATIVE_FONT_FILE(FONT_FILE)) dut(
  .DISPLAY720_MMIO_SELECT(mode_sel),.DISPLAY720_MMIO_WRITE(mode_write),.DISPLAY720_MMIO_RST(mode_rst),.DISPLAY720_MMIO_OFFSET(mode_offset),.DISPLAY720_MMIO_WDATA(mode_wdata),.DISPLAY720_MMIO_RDATA(mode_rdata),
  .TEXT854_MMIO_SELECT(text_sel),.TEXT854_MMIO_WRITE(text_write),.TEXT854_MMIO_OFFSET(text_offset),
  .TEXT854_MMIO_WDATA(text_wdata),.TEXT854_MMIO_RST(text_rst),.TEXT854_MMIO_RDATA(text_rdata),.CLOCK_50(clk),.KEY({1'b1,!client_hold}),.SW(4'b1),
  .CLOCK_720P(integrated_pix),.CLOCK_720P_LOCKED(1'b1),.HDMI_TX_CLK(),.HDMI_TX_DE(core_de),.HDMI_TX_HS(core_hs),.HDMI_TX_VS(core_vs),.HDMI_TX_D(core_rgb),.GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
  .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
  .HPS_LW_ADDR(host_addr),.HPS_LW_WDATA(host_wdata),.HPS_LW_WRITE(core_write),.HPS_LW_READ(core_read),.HPS_LW_RDATA(core_rdata),
  .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),.HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
  .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),.HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));
 // Real separate renderer, only in the opt-in profile. The production
 // top's old HDMI signal remains unchanged; no board PLL is assumed.
 generate if(INTEGRATED_NATIVE)begin:real_native
   // The actual production renderer is inside atlas16_top. These
   // signals are only read-only observations, not a second renderer.
   assign text_pixel_clk=integrated_pix;
   assign text_rdata=16'hffff;assign mode_rdata=16'hffff;
   assign observed_cell=dut.native_display.path.text_front_valid&&index<3604?
       (dut.native_display.path.front_bank?dut.native_display.path.text_plane.text1[index]:dut.native_display.path.text_plane.text0[index]):16'hffff;
   assign text_status={dut.native_display.path.text_front_valid,dut.native_display.path.reject,
       dut.native_display.path.pending,dut.native_display.path.ready};
   assign {native_h,native_v}={dut.native_display.path.text_h,dut.native_display.path.text_v};
   assign {native_de,native_hs,native_vs,native_rgb}={core_de,core_hs,core_vs,core_rgb};
   assign {mode_busy,mode_reject,mode_active}={dut.native_display.path.mode_busy,dut.native_display.path.mode_reject,dut.native_display.path.active_mode};
   assign {display_de,display_hs,display_vs,display_rgb}={core_de,core_hs,core_vs,core_rgb};
 end else if(TEXT_PROFILE)begin:text_plane
  reg pixel_clk=0;always #6.7340067 pixel_clk=~pixel_clk;
  reg [1:0] pixel_reset=2'b11;
  always @(posedge pixel_clk or posedge text_rst)
    if(text_rst)pixel_reset<=2'b11;else pixel_reset<={pixel_reset[0],1'b0};
  wire start,put,commit,abort,ready,put_ready,pending,reject,front_valid,front_bank;
  wire [15:0] stage_data;wire [11:0] count;
  atlas_854_text_mmio mmio(.clk(clk),.rst(text_rst),.cpu_select(text_sel),.cpu_write(text_write),
    .cpu_addr(text_offset),.cpu_wdata(text_wdata),.cpu_rdata(text_rdata),
    .stage_start(start),.stage_put(put),.stage_commit(commit),.stage_abort(abort),.stage_data(stage_data),
    .stage_ready(ready),.put_ready(put_ready),.pending(pending),.reject(reject),.stage_count(count));
  assign text_pixel_clk=pixel_clk;
  if(TEXT_PROFILE==2)begin:native
   atlas_720_text_mode #(.FONT_FILE(FONT_FILE)) plane(.sys_clk(clk),.sys_rst(text_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_reset[1]),
    .stage_start(start),.stage_put(put),.stage_commit(commit),.stage_abort(abort),.stage_data(stage_data),
    .stage_ready(ready),.put_ready(put_ready),.pending(pending),.reject(reject),.stage_count(count),
    .front_valid(front_valid),.front_bank(front_bank),.hcount(native_h),.vcount(native_v),
    .hs(native_hs),.vs(native_vs),.de(native_de),.r(native_rgb[23:16]),.g(native_rgb[15:8]),.b(native_rgb[7:0]));
   assign observed_cell=front_valid && index<3604?(front_bank?plane.text1[index]:plane.text0[index]):16'hffff;
  end else begin:scaled
  atlas_854_text_mode #(.FONT_FILE(FONT_FILE)) plane(.sys_clk(clk),.sys_rst(text_rst),.pixel_clk(pixel_clk),.pixel_rst(pixel_reset[1]),
    .stage_start(start),.stage_put(put),.stage_commit(commit),.stage_abort(abort),.stage_data(stage_data),
    .stage_ready(ready),.put_ready(put_ready),.pending(pending),.reject(reject),.stage_count(count),
    .front_valid(front_valid),.front_bank(front_bank),.hcount(),.vcount(),.source_x(),.source_y(),
    .hs(),.vs(),.de(),.r(),.g(),.b());
  assign observed_cell=front_valid && index<3604?(front_bank?plane.text1[index]:plane.text0[index]):16'hffff;
  assign {native_h,native_v,native_de,native_hs,native_vs,native_rgb}=0;
  end
  assign text_status={front_valid,reject,pending,ready};
 end else begin:no_text_plane
  assign text_rdata=16'hffff;assign observed_cell=16'hffff;assign text_status=0;
  assign {text_pixel_clk,native_h,native_v,native_de,native_hs,native_vs,native_rgb}=0;
 end endgenerate
 generate if(MODE_PROFILE&&!INTEGRATED_NATIVE)begin:mode_plane
   wire req;wire [15:0] mode_value;
   wire [10:0] gx;wire [9:0] gy;
   wire [25:0] word_addr;wire [15:0] frame_id;
   wire [23:0] graphics_rgb;
   // Actual 854 scanout, recognizable constant synthetic framebuffer.
   // This is NOT a second physical or HPS-DDR graphics master.
   atlas_854_scanout graphics(.pixel_clk(text_pixel_clk),.pixel_rst(text_plane.pixel_reset[1]),.fb_base(27'd0),
     .hcount(gx),.vcount(gy),.frame_start(),.frame_id(frame_id),.active_base(),.config_error(),.source_x(),.source_y(),
     .source_floor(),.source_row_base(),.source_release(),.word_needed(),.word_addr(word_addr),.look_needed(),.look_addr(),
     .look_y(),.look_index(),.look_frame(),.word_valid(1'b1),.word_tag(word_addr),.word_frame(frame_id),.word_data(16'h1c1c),
     .sprite_valid(1'b0),.sprite_frame(16'd0),.sprite_x(10'd0),.sprite_y(9'd0),.sprite_pixel(8'd0),
     .hsync(),.vsync(),.de(),.r(graphics_rgb[23:16]),.g(graphics_rgb[15:8]),.b(graphics_rgb[7:0]),
     .underflow(),.pixel_miss(),.background_opaque());
   always @(posedge text_pixel_clk)if(!text_plane.pixel_reset[1])begin
     if(gx!==native_h||gy!==native_v)$fatal(1,"common raster alignment");
   end
   atlas_720_display_mmio mmio(.rst(mode_rst),.cpu_select(mode_sel),.cpu_write(mode_write),.cpu_offset(mode_offset),
     .cpu_wdata(mode_wdata),.cpu_rdata(mode_rdata),.request(req),.requested_mode(mode_value),
     .busy(mode_busy),.reject(mode_reject),.active_mode(mode_active));
   atlas_720_display_select selector(.sys_clk(clk),.sys_rst(mode_rst),.pixel_clk(text_pixel_clk),.pixel_rst(text_plane.pixel_reset[1]),
     .request(req),.requested_mode(mode_value),.frame_start(native_h==0&&native_v==720),
     .text_hs(native_hs),.text_vs(native_vs),.text_de(native_de),.text_rgb(native_rgb),.graphics_rgb(graphics_rgb),
     .busy(mode_busy),.reject(mode_reject),.active_mode(mode_active),.hs(display_hs),.vs(display_vs),.de(display_de),.rgb(display_rgb));
 end else if(!INTEGRATED_NATIVE)begin:no_mode
   assign mode_rdata=0;assign {mode_busy,mode_reject,mode_active}=0;
   assign {display_hs,display_vs,display_de,display_rgb}={native_hs,native_vs,native_de,native_rgb};
 end endgenerate
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;wire [255:0] av_writedata;wire [31:0] av_byteenable;
 reg [255:0] av_readdata=0,delayed=0;reg av_readdatavalid=0,pending=0;integer cycles=0,native_writes=0,native_reads=0,checks=0,retired=0,real_video_beats=0,green_lines=0;
 wire av_waitrequest=(cycles%5==1);reg [15:0] words[0:8191];
 localparam GFX_A_LINE=27'h0404000,GFX_SPAN=204960;
 reg [15:0] gfx_words[0:(GFX_PROFILE?GFX_SPAN:1)-1];
 reg gfx_patch_seen[0:(GFX_PROFILE?GFX_SPAN:1)-1];
 integer gfx_clear=0,gfx_patch=0,gfx_timer_irqs=0,gfx_index,gfx_row,gfx_pair,gfx_lane;
 reg [15:0] gfx_expected;
 atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(hps_ready),.cfg_verified(cfg_verified),.enable_request(enable_request),.quiesce_request(quiesce_request),.cfg_base_line(cfg_base_line),.enabled(guard_enabled),.quiescent(guard_quiescent),.config_rejected(guard_config_rejected),.port_reset_active(port_reset_active),.req_valid(req_valid),.req_write(req_write),.req_ready(req_ready),.req_addr(req_addr),.req_wdata(req_wdata),.req_len(req_len),.rsp_ready(rsp_ready),.rsp_valid(rsp_valid),.rsp_error(rsp_error),.rsp_last(rsp_last),.rsp_data(rsp_data),.av_address(av_address),.av_burstcount(av_burstcount),.av_read(av_read),.av_write(av_write),.av_writedata(av_writedata),.av_byteenable(av_byteenable),.av_waitrequest(av_waitrequest),.av_readdatavalid(av_readdatavalid),.av_readdata(av_readdata));
 task ck(input logic condition,input string msg);begin checks=checks+1;if(condition!==1'b1)$fatal(1,"%s time %t",msg,$time);end endtask
 task tick;begin @(posedge clk);#1;end endtask
 task transaction(input bit write_op,input [4:0] addr,input [31:0] data,output reg [31:0] result);
  begin while(waitrequest)@(negedge clk);avs_addr=addr;avs_wdata=data;avs_read=!write_op;avs_write=write_op;tick();
  @(negedge clk);avs_read=0;avs_write=0;wait(rv||wv);#1;ck(avs_response==0&&rv!=write_op&&wv==write_op&&!agent_fault,"actual Avalon response");result=avs_rdata;tick();end
 endtask
 always @(posedge clk)begin
  cycles<=cycles+1;av_readdatavalid<=0;if(dut.cpu_retire)retired<=retired+1;
  if(GFX_PROFILE&&gfx_clear>0&&!client_hold&&!dut.hps_cpu_halt)begin
    ck(dut.irq_ctrl.enable&&dut.irq_ctrl.mask==8'h04,"native graphics keeps trusted timer IRQ enabled");
    if(dut.cpu_irq_accept)begin ck(dut.irq_source==2,"only native timer IRQ accepted");gfx_timer_irqs<=gfx_timer_irqs+1;end
  end
  if(INTEGRATED_NATIVE&&dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin
    if(!client_hold)ck(!dut.video_mem_rsp_error,"actual native video response without error");
    real_video_beats<=real_video_beats+1;
  end
  if(port_rst)pending<=0;
  else begin
   if(pending)begin av_readdata<=delayed;av_readdatavalid<=1;pending<=0;end
   if((av_read||av_write)&&!av_waitrequest)begin
    ck(av_address>=27'h0400000&&av_address<27'h0800000,"full profile within configured synthetic window");
    ck(av_burstcount==1,"native line");
    if(av_read)begin
      native_reads<=native_reads+1;
      if(INTEGRATED_NATIVE&&av_address>=27'h0400200&&av_address<27'h0400000+27'd12810)green_lines<=green_lines+1;
      for(integer j=0;j<16;j=j+1)begin
        if(GFX_PROFILE&&av_address>=GFX_A_LINE&&av_address<GFX_A_LINE+27'd12810)
          delayed[j*16+:16]=gfx_words[(av_address-GFX_A_LINE)*16+j];
        else delayed[j*16+:16]=(av_address<27'h0400200) ? words[(av_address-27'h0400000)*16+j] : (INTEGRATED_NATIVE?16'h1c1c:16'b0);
      end
      pending<=1;
    end
    else begin
      native_writes<=native_writes+1;
      ck($countones(av_byteenable)==2,"one native word write");
      if(GFX_PROFILE&&av_address>=GFX_A_LINE&&av_address<GFX_A_LINE+27'd12810)begin
        ck(dut.vga_active_base!=26'h40000,"drawing only non-front A");
        gfx_lane=-1;
        for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)gfx_lane=j;
        ck(gfx_lane>=0,"paired native word strobe");
        gfx_index=(av_address-GFX_A_LINE)*16+gfx_lane;
        if(gfx_clear<GFX_SPAN)begin
          ck(gfx_index==gfx_clear,"full graphics clear in exact order");
          gfx_expected=16'h0303;gfx_clear<=gfx_clear+1;
        end else begin
          gfx_row=gfx_index/427;gfx_pair=(gfx_index%427)*2;
          ck(gfx_row>=100&&gfx_row<104&&gfx_pair<108&&gfx_pair+1>=101&&!gfx_patch_seen[gfx_index],"unique native rectangle word");
          gfx_expected={(gfx_pair>=101&&gfx_pair<108)?8'he0:8'h03,(gfx_pair+1>=101&&gfx_pair+1<108)?8'he0:8'h03};
          gfx_patch_seen[gfx_index]<=1;gfx_patch<=gfx_patch+1;
        end
        ck(av_writedata[gfx_lane*16+:16]===gfx_expected,"independent RGB332 word oracle");
        gfx_words[gfx_index]<=av_writedata[gfx_lane*16+:16];
      end else begin
        ck(av_address<27'h0400200,"only bounded reset framebuffer write");
        for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)words[(av_address-27'h0400000)*16+j]<=av_writedata[j*16+:16];
      end
    end
   end
  end
 end
 // Read-only pixel observation of the published first DIR glyph H.
 // Compare actual RGB from the independent native renderer to the source
 // font and absolute 720p cell geometry, not to the renderer's internals.
 task native_dir_glyph(output reg [31:0] count);
  integer x,y,lit,dark;
  reg [11:0] glyph;
  reg [23:0] expected;
  begin
   count=0;lit=0;dark=0;
   wait(native_h==0&&native_v==0);
   for(y=0;y<21;y=y+1)begin
    // Output is delayed two pixel edges relative to input raster.
    wait(native_v==y+3&&native_h==4);
    glyph=native_font[72*32+y];
    for(x=0;x<12;x=x+1)begin
     wait(native_v==y+3&&native_h==x+7);
     #0.001;
     expected=glyph[11-x]?24'hffff00:24'h0000aa;
     ck(display_de&&!display_hs&&!display_vs&&display_rgb===expected,"native 720p guest glyph pixel");
     if(glyph[11-x])lit=lit+1;else dark=dark+1;
     count=count+1;
    end
   end
   ck(lit>0&&dark>0&&count==252,"actual native font foreground/background");
  end
 endtask
 integer rc;
 initial begin
  for(integer j=0;j<8192;j=j+1)words[j]=16'hf00d;
  if(GFX_PROFILE)for(integer j=0;j<GFX_SPAN;j=j+1)begin gfx_words[j]=16'hdead;gfx_patch_seen[j]=0;end
  for(integer j=0;j<16384;j=j+1)dut.ram_inst.ram[j]=16'hf00d;
  repeat(4)tick();@(negedge clk);port_rst=0;repeat(8)tick();
  rc=$fscanf(32'h80000000,"%h %h %h",op,index,data);
  while(rc==3)begin
    @(negedge clk);result=0;
    case(op)
      0:transaction(0,index[4:0],data,result);
      1:transaction(1,index[4:0],data,result);
      2:begin repeat(1000)tick();case(index)
        0:result=native_writes;1:result=native_reads;2:result={31'b0,guard_enabled};
        3:result=retired;4:result={16'b0,dut.ram_inst.ram[123]};5:result={16'b0,words[0]};6:result={31'b0,dut.hps_cpu_halt};7:result={16'b0,dut.ram_inst.ram[124]};8:result={16'b0,dut.ram_inst.ram[125]};
        default:$fatal(1,"observation");endcase end
      // Test-only observations of native architectural state; never
      // exposed by physical host code, and never write guest memory.
      3:begin ck(index<16384,"RAM observation bounds");result={16'b0,dut.ram_inst.ram[index]};end
      4:begin ck(index<8192,"framebuffer observation bounds");result={16'b0,words[index]};end
      5:begin ck(data<=100000,"bounded tick");repeat(data)tick();end
      6:begin ck(TEXT_PROFILE!=0&&index<3604,"text cell observation bounds");result={16'b0,observed_cell};end
      7:begin ck(TEXT_PROFILE!=0,"text status observation profile");result={28'b0,text_status};end
      8:begin ck(TEXT_PROFILE==2&&text_status==9,"native glyph published");native_dir_glyph(result);end
      9:begin
        ck(MODE_PROFILE!=0&&!mode_busy&&!mode_reject&&mode_active==index[0],"actual mode acknowledged");
        if(index==1)begin
          wait(native_h==100&&native_v==100);#0.001;
          if(GFX_PROFILE)begin
            ck(display_de&&!display_hs&&!display_vs&&display_rgb===24'h0000ff&&dut.vga_active_base===26'h40000,"actual compiled blue framebuffer pixel");
            wait(native_h==158&&native_v==151);#0.001;
            ck(display_de&&!display_hs&&!display_vs&&display_rgb===24'hff0000&&!dut.vga_scanout_underflow,"actual compiled red rectangle pixel");
          end else ck(display_de&&!display_hs&&!display_vs&&display_rgb===24'h00ff00,"actual selected 854 graphics pixel");
        end
        if(INTEGRATED_NATIVE&&index==1)ck(real_video_beats>0&&green_lines>0&&!dut.vga_scanout_underflow,
          "actual guarded native video and no underflow");
        result={16'd0,1'b1,12'b0,mode_active,mode_reject,mode_busy};
      end
      10:begin ck(INTEGRATED_NATIVE!=0,"real renderer observation only");case(index)
          0:result=real_video_beats;1:result=green_lines;
          2:begin repeat(10)tick();result=32'(client_hold&&guard_quiescent&&client_drained&&!guard_enabled);end
          default:$fatal(1,"native observation");
      endcase end
      11:begin ck(GFX_PROFILE&&INTEGRATED_NATIVE,"graphics oracle observation");
        case(index)
          0:result=gfx_clear;1:result=gfx_patch;2:result=gfx_timer_irqs;
          default:$fatal(1,"graphics observation");
        endcase end
      default:$fatal(1,"invalid operation");
    endcase
    $display("R %08h",result);$fflush();rc=$fscanf(32'h80000000,"%h %h %h",op,index,data);
  end
  $finish;
 end
 initial begin #(INTEGRATED_NATIVE?1200000000:400000000);$fatal(1,"full DDR cosim timeout");end
endmodule
