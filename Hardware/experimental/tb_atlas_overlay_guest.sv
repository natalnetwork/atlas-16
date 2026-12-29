`timescale 1ns/1ps
// Exact banked guest, native 720p display and guarded synthetic DDR, read-only host sector task.
module tb_atlas_overlay_guest #(parameter TYPED_LOADER=0,REGISTER_CDC_TEST=0,GUI_AUDIO_TEST=0,SLICES_TEST=0,COMPARE_TEST=0,INPUT_TEST=0,PROMPT_TEST=0,MOD_TEST=0,STRING_INPUT_TEST=0,VAL_TEST=0,STR_TEST=0,CONCAT_TEST=0,CHR_TEST=0,APP_PREVIEW_TEST=0,APP_STRING_TEST=0,APP_SLICE_TEST=0,APP_CONVERT_TEST=0,APP_MATCH_TEST=0,APP_CONCAT_TEST=0,APP_MOD_TEST=0,APP_CASE_TEST=0,APP_RENDER_OK_PC=0,KEY_POLL_PC=751,ROM_WORDS=49152,FONT_FILE="atlas_native12x21.hex",SECTOR_COUNT=112,DIR_SECTORS=3,ARRAY_DIR=1,ARRAY_LBA=8,ARRERR_DIR=1,ARRERR_LBA=9,STRING_DIR=3,STRING_LBA=105,STRERR_DIR=3,STRERR_LBA=104,FONT_DIR=1,FONT_LBA=10,FONT_N=8,SLICE_DIR=1,SLICE_LBA=0,SLERR_DIR=1,SLERR_LBA=0,CMP_DIR=1,CMP_LBA=0,CMPERR_DIR=1,CMPERR_LBA=0,INPUT_DIR=1,INPUT_LBA=0,INERR_DIR=1,INERR_LBA=0,PROMPT_DIR=1,PROMPT_LBA=0,PRMERR_DIR=1,PRMERR_LBA=0,MOD_DIR=1,MOD_LBA=0,MODERR_DIR=1,MODERR_LBA=0,STRIN_DIR=1,STRIN_LBA=0,SIEMPTY_DIR=1,SIEMPTY_LBA=0,VAL_DIR=1,VAL_LBA=0,VALERR_DIR=1,VALERR_LBA=0,STR_DIR=1,STR_LBA=0,STRCAP_DIR=1,STRCAP_LBA=0,CONCAT_DIR=1,CONCAT_LBA=0,CONCAP_DIR=1,CONCAP_LBA=0,CHR_DIR=1,CHR_LBA=0,CHRERR_DIR=1,CHRERR_LBA=0,COUNTER_DIR=1,COUNTER_LBA=0,COUNTER_N=1);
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
 wire hs,vs,de;wire [23:0] rgb;wire[15:0] left,right;
 atlas_hps_ddr_guard guard(.*);
 logic overlay_hold=1;logic [4:0] overlay_cmd=0;
 logic [15:0] overlay_addr=0,overlay_data=0;
 wire overlay_ready,overlay_blocked,overlay_active,verify_pending,loader_fault,selector_fault,irq_fault,trap;
 wire [15:0] written,verified,overlay_readback;wire [2:0] pages;wire [1:0] selected;
 wire store_hold,typed_hold,typed_req_ready,typed_rsp_valid;
 wire [4:0] store_cmd,typed_cmd;
 wire [2:0] store_pages,typed_load_pages;
 wire [15:0] store_addr,store_data,typed_addr,typed_data,typed_rsp_word;
 wire [31:0] typed_capability,typed_epoch,typed_seq,typed_rsp_epoch,typed_rsp_seq;
 wire [3:0] typed_phase,typed_rsp_code;
 wire [255:0] typed_digest;
 logic typed_lease=0,typed_req=0,typed_rsp_ready=0;
 logic [3:0] typed_opcode=0;
 logic [31:0] typed_req_epoch=0,typed_req_seq=0;
 logic [2:0] typed_req_pages=0;
 logic [15:0] typed_req_addr=0,typed_req_word=0;
 logic [255:0] typed_req_digest=0,pinned_digest=0;
 // Optional source-profile composition: relative Avalon master ->
 // exact exported CDC -> ATB1 -> ATO1 -> actual guest ROM/CPU.
 // Host clock and reset are simulated; no physical HPS or MMIO address.
 logic h_clk=0,cdc_reset=1,h_avs_read=0,h_avs_write=0;
 always #7 if(REGISTER_CDC_TEST)h_clk=~h_clk;
 logic [5:0] h_avs_address=0;
 logic [3:0] h_avs_byteenable=15;
 logic [31:0] h_avs_writedata=0;
 wire [31:0] h_avs_readdata;
 wire h_avs_waitrequest,h_protocol_fault,h_armed,h_drained,d_drained,d_session_ready,cdc_lease;
 wire [5:0] d_avs_address;
 wire d_avs_read,d_avs_write,d_avs_waitrequest;
 wire [3:0] d_avs_byteenable;
 wire [31:0] d_avs_writedata,d_avs_readdata;
 wire r_req,r_rsp_ready;
 wire [3:0] r_opcode;
 wire [31:0] r_epoch,r_seq;
 wire [2:0] r_pages;
 wire [15:0] r_addr,r_word;
 wire [255:0] r_digest;
 wire effective_lease=REGISTER_CDC_TEST?cdc_lease:typed_lease;
 integer cdc_host_reads=0,cdc_host_writes=0,cdc_target_reads=0,cdc_target_writes=0,cdc_replies=0;
 generate if(REGISTER_CDC_TEST)begin:register_ingress
   atlas_overlay_register_cdc crossing(.h_clk(h_clk),.d_clk(clk),.reset(cdc_reset),.lease_request(typed_lease),
      .h_avs_address(h_avs_address),.h_avs_read(h_avs_read),.h_avs_write(h_avs_write),.h_avs_byteenable(h_avs_byteenable),.h_avs_writedata(h_avs_writedata),
      .h_avs_readdata(h_avs_readdata),.h_avs_waitrequest(h_avs_waitrequest),.h_protocol_fault(h_protocol_fault),.h_armed(h_armed),.h_drained(h_drained),
      .d_drained(d_drained),.d_session_ready(d_session_ready),.target_lease_valid(cdc_lease),
      .d_avs_address(d_avs_address),.d_avs_read(d_avs_read),.d_avs_write(d_avs_write),.d_avs_byteenable(d_avs_byteenable),
      .d_avs_writedata(d_avs_writedata),.d_avs_readdata(d_avs_readdata),.d_avs_waitrequest(d_avs_waitrequest));
   atlas_overlay_register_bridge bridge(.clk(clk),.rst(dut.rst),.lease_valid(cdc_lease),
      .avs_address(d_avs_address),.avs_read(d_avs_read),.avs_write(d_avs_write),.avs_byteenable(d_avs_byteenable),
      .avs_writedata(d_avs_writedata),.avs_readdata(d_avs_readdata),.avs_waitrequest(d_avs_waitrequest),
      .req_valid(r_req),.req_ready(typed_req_ready),.req_opcode(r_opcode),.req_epoch(r_epoch),.req_sequence(r_seq),
      .req_pages(r_pages),.req_address(r_addr),.req_word(r_word),.req_digest(r_digest),
      .rsp_valid(typed_rsp_valid),.rsp_ready(r_rsp_ready),.rsp_epoch(typed_rsp_epoch),.rsp_sequence(typed_rsp_seq),
      .rsp_code(typed_rsp_code),.rsp_word(typed_rsp_word),.capability(typed_capability),.current_epoch(typed_epoch),.next_sequence(typed_seq),
      .phase(typed_phase),.verified_digest(typed_digest),.host_hold(typed_hold),.image_ready(overlay_ready),.cpu_blocked(overlay_blocked),
      .load_active(overlay_active),.verify_pending(verify_pending),.loader_fault(loader_fault),.written_words(written),.verified_words(verified),.published_pages(pages));
   always @(posedge clk)if((d_avs_read||d_avs_write)&&!d_avs_waitrequest)begin
      ck(!(d_avs_read&&d_avs_write)&&d_avs_byteenable==15,"canonical source-profile target access");
      if(d_avs_read)cdc_target_reads<=cdc_target_reads+1;
      else cdc_target_writes<=cdc_target_writes+1;
   end
 end endgenerate
 assign store_hold=TYPED_LOADER?typed_hold:overlay_hold;
 assign store_cmd=TYPED_LOADER?typed_cmd:overlay_cmd;
 assign store_pages=TYPED_LOADER?typed_load_pages:3'd3;
 assign store_addr=TYPED_LOADER?typed_addr:overlay_addr;
 assign store_data=TYPED_LOADER?typed_data:overlay_data;
 generate if(TYPED_LOADER)begin:typed
   atlas_overlay_transport transport(.clk(clk),.rst(dut.rst),.lease_valid(effective_lease),
    .req_valid(REGISTER_CDC_TEST?r_req:typed_req),.req_ready(typed_req_ready),.req_opcode(REGISTER_CDC_TEST?r_opcode:typed_opcode),.req_epoch(REGISTER_CDC_TEST?r_epoch:typed_req_epoch),.req_sequence(REGISTER_CDC_TEST?r_seq:typed_req_seq),
    .req_pages(REGISTER_CDC_TEST?r_pages:typed_req_pages),.req_address(REGISTER_CDC_TEST?r_addr:typed_req_addr),.req_word(REGISTER_CDC_TEST?r_word:typed_req_word),.req_digest(REGISTER_CDC_TEST?r_digest:typed_req_digest),
    .rsp_valid(typed_rsp_valid),.rsp_ready(REGISTER_CDC_TEST?r_rsp_ready:typed_rsp_ready),.rsp_epoch(typed_rsp_epoch),.rsp_sequence(typed_rsp_seq),
    .rsp_code(typed_rsp_code),.rsp_word(typed_rsp_word),.capability(typed_capability),.current_epoch(typed_epoch),.next_sequence(typed_seq),
    .phase(typed_phase),.verified_digest(typed_digest),.host_hold(typed_hold),.load_cmd(typed_cmd),.load_pages(typed_load_pages),
    .load_addr(typed_addr),.load_data(typed_data),.image_ready(overlay_ready),.cpu_blocked(overlay_blocked),.load_active(overlay_active),
    .verify_pending(verify_pending),.loader_fault(loader_fault),.written_words(written),.verified_words(verified),
    .verified_read_data(overlay_readback),.published_pages(pages));
 end endgenerate
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),.NATIVE_FONT_FILE(FONT_FILE),.INSTRUCTION_OVERLAY(1))
  dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(1'b1),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
    .AUDIO_PCM_LEFT(left),.AUDIO_PCM_RIGHT(right),.HDMI_AUDIO_FAULT_EVENT(1'b0),.GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready),
    .OVERLAY_HOST_HOLD(store_hold),.OVERLAY_LOAD_CMD(store_cmd),.OVERLAY_LOAD_PAGES(store_pages),.OVERLAY_LOAD_ADDR(store_addr),.OVERLAY_LOAD_DATA(store_data),
    .OVERLAY_IMAGE_READY(overlay_ready),.OVERLAY_CPU_BLOCKED(overlay_blocked),.OVERLAY_LOAD_ACTIVE(overlay_active),.OVERLAY_VERIFY_PENDING(verify_pending),.OVERLAY_LOADER_FAULT(loader_fault),
    .OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),.OVERLAY_VERIFIED_DATA(overlay_readback),.OVERLAY_PUBLISHED_PAGES(pages),.OVERLAY_SELECTED_PAGE(selected),.OVERLAY_SELECTOR_FAULT(selector_fault),.OVERLAY_IRQ_FAULT(irq_fault),.OVERLAY_TRAP(trap));


 localparam MODEL_WORDS=917504;
 localparam A_BASE=262144,SPAN=204960,CURSOR_BASE=786432;
 logic [15:0] expected_frame[0:SPAN-1],cursor_expected[0:127];
 logic [15:0] app_text0[0:3603],app_text1[0:3603],app_text2[0:3603],app_gui1[0:SPAN-1],app_gui2[0:SPAN-1];integer app_frames=0;
 integer clear_writes=0,draw_writes=0,cursor_writes=0,desktop_pixels=0,transitions=0,audio_cycles=0,last_transition=0;
 logic [15:0] previous_audio=0; // exclusive synthetic low memory, through font banks
 reg [15:0] rom[0:ROM_WORDS-1],disk[0:SECTOR_COUNT*256-1],model[0:MODEL_WORDS-1];
 reg [15:0] dir_saved[0:2303];integer checks=0,phase=0,frame_count=0,sector_count=0,sector_id=1;
 integer reads=0,writes=0,retired=0,irq_accepts=0,bank_entries=0,font_writes=0,relative,lane;
 integer base_writes,prev,base_pc,base_irq;
 task ck(input logic yes,input string msg);
    if(yes!==1'b1)$fatal(1,"%s phase=%0d PC=%h bank=%d state=%h sector=%d",msg,phase,dut.cpu_pc,selected,dut.ram_inst.ram[155],sector_count);else checks=checks+1;
 endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input [4:0] addr,input [31:0] data);
   begin @(negedge clk);ha=addr;hd=data;hw=1;tick();@(negedge clk);hw=0;end
 endtask
 task loader(input logic[4:0] c,input logic[15:0] a,w);
   begin @(negedge clk);overlay_cmd=c;overlay_addr=a;overlay_data=w;tick();end
 endtask
 task cdc_access(input logic rd,input logic[5:0] address,input logic[31:0] data,output logic[31:0] value);
   integer wait_count;
   begin
     @(negedge h_clk);h_avs_address=address;h_avs_writedata=data;h_avs_read=rd;h_avs_write=!rd;
     wait_count=0;@(posedge h_clk);
     while(h_avs_waitrequest&&wait_count<256)begin @(posedge h_clk);wait_count++;end
     ck(!h_avs_waitrequest&&!h_protocol_fault,"relative host completion");
     value=h_avs_readdata;
     @(negedge h_clk);h_avs_read=0;h_avs_write=0;
     if(rd)cdc_host_reads++;else cdc_host_writes++;
   end
 endtask
 task cdc_wr(input logic[5:0] address,input logic[31:0] data);
   logic[31:0] unused;
   begin cdc_access(0,address,data,unused);end
 endtask
 task cdc_rd(input logic[5:0] address,output logic[31:0] data);
   begin cdc_access(1,address,0,data);end
 endtask
 task cdc_command(input logic[3:0] op,input logic[2:0] n,input logic[15:0] a,w,input logic[255:0] digest);
   logic[31:0] e,s,reply,image_status,x;
   integer polls;
   begin
     cdc_rd(3,e);cdc_rd(4,s);
     cdc_wr(16,{25'b0,n,op});cdc_wr(17,e);cdc_wr(18,s);cdc_wr(19,{w,a});
     for(integer j=0;j<8;j++)cdc_wr(6'(20+j),digest[255-32*j-:32]);
     cdc_rd(14,x);ck(x==32'hfff,"source-profile complete typed staging");
     cdc_wr(28,32'h474f2121);
     cdc_rd(1,image_status);polls=0;
     while(!image_status[2]&&polls<400)begin cdc_rd(1,image_status);polls++;end
     ck(image_status[2]&&image_status[1]&&!image_status[3]&&image_status[0],"source-profile reply visible");
     if(op==6)ck(image_status[4]&&image_status[5]&&overlay_blocked&&typed_hold,"source-profile RUN still held until matching ACK");
     cdc_rd(30,reply);ck(reply==e+(op==1?1:0),"source-profile reply epoch");
     cdc_rd(31,reply);ck(reply==s,"source-profile reply sequence");
     cdc_rd(32,reply);ck(reply=={(op==4?w:16'd0),12'b0,4'd0},"source-profile reply word/status");
     cdc_wr(33,e+(op==1?1:0));cdc_wr(34,s);cdc_wr(35,32'h41434b21);
     cdc_rd(1,x);ck(!x[1]&&!x[2]&&!x[3],"source-profile reply retired once");
     cdc_rd(4,x);ck(x==(op==1?0:s+1),"source-profile next sequence");
     cdc_replies++;
   end
 endtask
 task typed_command(input logic[3:0] op,input logic[2:0] n,input logic[15:0] a,w,input logic[255:0] digest);
   integer wait_count;
   logic[31:0] epoch,seq;
   begin
     if(REGISTER_CDC_TEST)cdc_command(op,n,a,w,digest);else begin
     @(negedge clk);ck(typed_req_ready&&!typed_rsp_valid,"typed transport ready");
     epoch=typed_epoch;seq=typed_seq;typed_opcode=op;typed_req_epoch=epoch;typed_req_seq=seq;
     typed_req_pages=n;typed_req_addr=a;typed_req_word=w;typed_req_digest=digest;typed_req=1;tick();
     @(negedge clk);typed_req=0;wait_count=0;
     while(!typed_rsp_valid&&wait_count<256)begin tick();wait_count++;end
     ck(typed_rsp_valid&&typed_rsp_code==0&&typed_rsp_epoch==epoch+(op==1?1:0)&&typed_rsp_seq==seq&&typed_rsp_word==(op==4?w:0),"typed acknowledgement/readback");
     if(op==6)ck(overlay_blocked&&typed_hold,"RUN acknowledgement is still held");
     @(negedge clk);typed_rsp_ready=1;tick();
     @(negedge clk);typed_rsp_ready=0;
     ck(typed_seq==(op==1?0:seq+1)&&!typed_rsp_valid,"typed acknowledgement consumed");
     end
   end
 endtask
 function automatic [15:0] front_cell(input integer i);
   front_cell=dut.native_display.path.front_bank?dut.native_display.path.text_plane.text1[i]:dut.native_display.path.text_plane.text0[i];
 endfunction
 always @(posedge clk)begin
   cycle<=cycle+1;av_readdatavalid<=0;
   if(port_rst)pending<=0;
   else begin
     if(pending)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
     if((av_read||av_write)&&!av_waitrequest)begin
       ck(guard.pending&&av_burstcount==1&&av_address>=27'h0400000&&av_address<27'h0800000,"guarded synthetic line");
       relative=(av_address-27'h0400000)*16;
       ck(relative>=0&&relative+16<=MODEL_WORDS,"synthetic backing bounds");
       if(av_read)begin
         ck(!pending&&!av_write&&av_byteenable==32'hffffffff,"native read protocol");
         for(integer j=0;j<16;j=j+1)pending_data[j*16+:16]=model[relative+j];
         pending<=1;reads<=reads+1;
       end else begin
         lane=-1;
         for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)begin ck(lane==-1,"one native word");lane=j;end
           else ck(av_byteenable[j*2+:2]==0,"paired word strobe");
         ck(lane>=0,"one write lane");
         if(phase==0)ck(relative+lane<8192,"boot scratch writes only");
         else if(phase==1)begin
           ck((relative+lane)>=213*4096&&(relative+lane)<215*4096,"only font banks assigned in this fixture");
           font_writes<=font_writes+1;
         end else if(GUI_AUDIO_TEST&&phase==3)begin
           if(relative+lane>=CURSOR_BASE&&relative+lane<CURSOR_BASE+128)begin
             ck(relative+lane-CURSOR_BASE==cursor_writes&&av_writedata[lane*16+:16]===cursor_expected[cursor_writes],"exact cursor tile");
             cursor_writes<=cursor_writes+1;
           end else begin
             ck(relative+lane>=A_BASE&&relative+lane<A_BASE+SPAN&&dut.vga_active_base!=A_BASE,"only owned invisible back frame");
             if(clear_writes<SPAN)begin
               ck(relative+lane-A_BASE==clear_writes&&av_writedata[lane*16+:16]===16'h2d2d,"native exact full clear");
               clear_writes<=clear_writes+1;
               if(clear_writes==SPAN-1)begin $display("banked desktop clear completed");$fflush();end
             end else draw_writes<=draw_writes+1;
           end
         end else if(APP_PREVIEW_TEST&&phase==6)begin
           ck((relative+lane>=208*4096&&relative+lane<213*4096)||
              (relative+lane>=CURSOR_BASE&&relative+lane<CURSOR_BASE+128)||
              (relative+lane>=A_BASE&&relative+lane<A_BASE+SPAN&&dut.vga_active_base!=A_BASE)||
              (relative+lane>=2*A_BASE&&relative+lane<2*A_BASE+SPAN&&dut.vga_active_base!=2*A_BASE),
              "APP writes only state/frame/backup/cursor or invisible back framebuffer");
         end else ck(0,"unexpected DDR write outside owned phase");
         model[relative+lane]<=av_writedata[lane*16+:16];writes<=writes+1;
       end
     end
   end
   if(overlay_blocked)ck(!dut.cpu_retire&&!dut.cpu_mem_write,"held CPU");
   if(dut.cpu_retire)begin
     retired<=retired+1;
     if(APP_PREVIEW_TEST&&dut.cpu_pc===15'(APP_RENDER_OK_PC))app_frames<=app_frames+1;
     ck(overlay_ready&&!loader_fault&&!trap&&!selector_fault&&!irq_fault,"valid published overlay");
     ck(dut.cpu_instruction===rom[dut.cpu_pc+(dut.cpu_pc>=24576?8192*selected:0)],"exact linked synchronous fetch");
     if(dut.cpu_mem_write&&dut.cpu_mem_addr==16'h64a0)begin ck(!dut.per_write&&!dut.bank_owned,"selector isolated");bank_entries<=bank_entries+1;end
     if(dut.cpu_irq_accept)begin ck(dut.irq_source==2&&dut.irq_vector<24576,"native common timer IRQ");irq_accepts<=irq_accepts+1;end
     ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected&&!dut.native_display.path.reject,"no protocol/core faults");
     if(dut.per_write&&dut.sel_storage)
       ck(!(dut.cpu_mem_addr==16'h6480&&(dut.cpu_mem_out==1||dut.cpu_mem_out==3))&&dut.cpu_mem_addr!=16'h6485,"read-only sector command");
   end
 end
 always @(negedge clk)if(GUI_AUDIO_TEST&&!dut.rst&&phase==5)begin
   audio_cycles++;
   ck(left===right&&!dut.snd_sdram_req,"centered stereo PSG, no PCM fetch");
   if(dut.snd_inst.regs[0]!=0)begin
     ck(dut.snd_inst.regs[0]==25000&&dut.snd_inst.regs[1]==3,"exact native PSG divider and volume");
     ck(left===16'h0300||left===16'hfd00,"bounded signed native tone");
     if(left!=previous_audio)begin
       if(transitions>=2)ck(audio_cycles-last_transition==25000,"exact 1 kHz oscillator half-period");
       transitions++;last_transition=audio_cycles;
     end
   end else ck(left===0,"silent beyond BEEP");
   previous_audio=left;
 end
 function automatic [23:0] rgb332(input [7:0] c);
   rgb332={{c[7:5],c[7:5],c[7:6]},{c[4:2],c[4:2],c[4:3]},{4{c[1:0]}}};
 endfunction
 task mouse_event(input[9:0] x,input[8:0] y,input[3:0] buttons,input logic connected);
   logic[15:0] m;
   begin
     host_write(14,{8'ha6,connected,buttons,y,x});m=dut.hps_mouse_meta;
     ck(m[15:14]==2'b11,"native mouse sample published");
     wait(dut.ram_inst.ram[14061]===m);wait(dut.cpu_pc===15'(KEY_POLL_PC));#1;
   end
 endtask
 task key_event(input[15:0] code);
   reg[15:0] prev;
   begin
     prev=dut.ram_inst.ram[24];host_write(5,code);
     wait(dut.ram_inst.ram[24]!==prev);
     wait(dut.ram_inst.ram[156]===dut.ram_inst.ram[24]);
     host_write(5,0);wait(dut.ram_inst.ram[23]===0);
   end
 endtask
 task command(input string cmd);
   begin for(integer j=0;j<cmd.len();j=j+1)key_event({8'b0,cmd[j]});key_event(128);end
 endtask
 task feed(input integer lba,input logic corrupt);
   begin
     @(negedge clk);ha=16;#1;wait(hr&1);#1;
     ck((hr&7)==5,"read request");
     @(negedge clk);ha=17;#1;ck(hr==32'h12345678,"sector session");
     @(negedge clk);ha=18;#1;ck(hr==sector_id,"sector request sequence");
     @(negedge clk);ha=19;#1;if(hr!=lba)$display("LBA expected %0d actual %0d",lba,hr);ck(hr==lba,"sector LBA");
     ck(lba>=0&&lba<SECTOR_COUNT,"disk bounds");
     host_write(21,sector_id);host_write(22,1);
     for(integer j=0;j<256;j=j+1)begin host_write(23,j);host_write(24,disk[lba*256+j]^((corrupt&&j==5)?16'd1:16'd0));end
     host_write(22,2);sector_id=sector_id+1;sector_count=sector_count+1;
   end
 endtask
 task published;
   begin
     wait(dut.native_display.path.text_front_valid&&dut.native_display.path.ready&&!dut.native_display.path.pending&&dut.ram_inst.ram[13619]===0&&dut.ram_inst.ram[13609]===0);
     #1;
     ck(!dut.native_display.path.active_mode&&!dut.native_display.path.reject,"native text selected and published");
   end
 endtask
 task shell_done(input integer response,input integer previous);
   begin
     wait(dut.ram_inst.ram[155]===1&&dut.ram_inst.ram[187]!==previous[15:0]);published();
     ck(dut.ram_inst.ram[188]===response[15:0],"shell response");
   end
 endtask

 function automatic logic row_equal(input integer r,input string msg);
    reg [15:0] c;reg ok;
    begin ok=1;
       for(integer i=0;i<msg.len();i=i+1)begin
         c=front_cell(r*106+i);
         if(c[7:0]!==msg[i]||c!==dut.ram_inst.ram[10000+r*106+i])ok=0;
       end
       row_equal=ok;
    end
 endfunction
 task find_text(input string s);
    reg found;
    begin found=0;for(integer r=0;r<34;r=r+1)if(row_equal(r,s))found=1;ck(found,{"native front contains ",s});end
 endtask
 task absent_text(input string s);
    for(integer r=0;r<34;r=r+1)ck(!row_equal(r,s),{"withheld output ",s});
 endtask
 task basic(input string name,input integer dir,input integer lba,input integer status,input integer ret,input integer count,input integer err);
    begin
      prev=dut.ram_inst.ram[187];base_writes=writes;command({"BASIC ",name});
      for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);feed(lba,0);shell_done(status==1?73:74,prev);
      ck(dut.ram_inst.ram[9990]===status[15:0]&&dut.ram_inst.ram[9991]===ret[15:0]&&dut.ram_inst.ram[9992]===count[15:0]&&dut.ram_inst.ram[9993]===err[15:0],"exact native BASIC result");
      ck(writes==base_writes&&dut.ram_inst.ram[189]===1&&dut.ram_inst.ram[3000]===1,"BASIC preserves font/mount and no DDR writes");
      for(integer i=0;i<2304;i=i+1)ck(dut.ram_inst.ram[6912+i]===dir_saved[i],"directory cache preserved");
      $display("native banked BASIC %s result %0d return %0d",name,status,ret);$fflush();
    end
 endtask
 task input_ready(input integer variable,input integer line_no,input string prompt);
   begin
     wait(dut.ram_inst.ram[155]===19&&dut.ram_inst.ram[5866]===6);
     published();
     ck(dut.ram_inst.ram[5847]===1&&dut.ram_inst.ram[5848]===16'(variable)&&dut.ram_inst.ram[4619]===16'(line_no),"native INPUT suspension context");
     ck(dut.ram_inst.ram[9664]===4&&dut.ram_inst.ram[9990]===12&&dut.ram_inst.ram[9991]===0&&dut.ram_inst.ram[9992]===0&&dut.ram_inst.ram[9993]===0,"exclusive file and transactional output");
     find_text(prompt);
   end
 endtask
 task input_start(input string name,input integer lba);
   begin
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command({"BASIC ",name});
     for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(lba,0);input_ready(0,2,"? A: ");
   end
 endtask
 task input_finish(input integer status,input integer ret,input integer count,input integer line_no);
   begin
     shell_done(status==1?73:74,prev);
     ck(dut.ram_inst.ram[9990]===16'(status)&&dut.ram_inst.ram[9991]===16'(ret)&&dut.ram_inst.ram[9992]===16'(count)&&dut.ram_inst.ram[9993]===16'(line_no),"exact INPUT result");
     ck(dut.ram_inst.ram[5847]===0&&dut.ram_inst.ram[9664]===0&&dut.ram_inst.ram[189]===1&&dut.ram_inst.ram[3000]===1&&writes==base_writes,"INPUT drained, mount/font preserved and no DDR writes");
     for(integer i=0;i<2304;i=i+1)ck(dut.ram_inst.ram[6912+i]===dir_saved[i],"directory cache preserved after INPUT");
   end
 endtask
 task input_cases;
   begin
     input_start("INPUT.BAS",INPUT_LBA);absent_text("Before");
     command("32768");input_ready(0,2,"? A: ");
     ck(dut.ram_inst.ram[4250]===0,"invalid decimal no assignment");
     command("1234567");input_ready(0,2,"? A: ");
     ck(dut.ram_inst.ram[4250]===0,"overflow no assignment");
     key_event(16'd50);key_event(16'd49);key_event(16'd129);key_event(16'd48);key_event(128);
     input_ready(1,3,"? B: ");
     ck(dut.ram_inst.ram[4224]===20&&dut.ram_inst.ram[4250]===1,"backspace corrected A");
     command("22");input_finish(1,42,3,0);
     find_text("Before");find_text("20");find_text("22");find_text("BASIC OK 42");
     $display("native INPUT valid with retry and backspace, result42");$fflush();
     input_start("INPUT.BAS",INPUT_LBA);key_event(140);input_finish(11,0,0,2);
     find_text("BASIC ERROR 11 LINE 2");
     input_start("INERR.BAS",INERR_LBA);command("1");input_finish(8,0,0,3);
     find_text("BASIC ERROR 8 LINE 3");absent_text("Withheld");
     $display("native INPUT cancel and error transactional");$fflush();
   end
 endtask
 task prompt_cases;
   begin
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command("BASIC PROMPT.BAS");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(PROMPT_LBA,0);input_ready(0,1,"First value ? A: ");
     command("32768");input_ready(0,1,"First value ? A: ");
     ck(dut.ram_inst.ram[4250]===0,"literal prompt retry no assignment");
     command("20");input_ready(1,2,"He said \"yes\" ? B: ");
     command("22");input_finish(1,42,2,0);
     find_text("20");find_text("22");find_text("BASIC OK 42");
     $display("native literal prompt quote/retry result42");$fflush();
     basic("PRMERR.BAS",PRMERR_DIR,PRMERR_LBA,2,0,0,2);absent_text("Withheld");
     input_start("INPUT.BAS",INPUT_LBA);command("20");input_ready(1,3,"? B: ");
     command("22");input_finish(1,42,3,0);
     find_text("Before");find_text("BASIC OK 42");
     $display("native plain INPUT still works in prompt profile");$fflush();
   end
 endtask
 task mod_cases;
   begin
     basic("MOD.BAS",MOD_DIR,MOD_LBA,1,42,5,0);
     find_text("1");find_text("-1");find_text("4");find_text("6");find_text("BASIC OK 42");
     // Exact staged native return words, including signed remainder and precedence.
     ck(dut.ram_inst.ram[4512]===16'd1&&dut.ram_inst.ram[4513]===16'hffff&&dut.ram_inst.ram[4514]===16'd1&&dut.ram_inst.ram[4515]===16'd4&&dut.ram_inst.ram[4516]===16'd6,"exact native MOD output words");
     basic("MODERR.BAS",MODERR_DIR,MODERR_LBA,8,0,0,2);
     absent_text("Withheld");find_text("BASIC ERROR 8 LINE 2");
     $display("native MOD signed remainder / precedence / zero divisor transactional");$fflush();
   end
 endtask
 task string_input_cases;
   begin
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command("BASIC STRIN.BAS");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(STRIN_LBA,0);input_ready(0,1,"Name ? A$: ");
     ck(dut.ram_inst.ram[5877]===1&&dut.ram_inst.ram[5878]===5932,"native typed string INPUT and clean arena");
     command("Atlas \"16\"");input_ready(0,4,"? A$: ");
     ck(dut.ram_inst.ram[5728]===5932&&dut.ram_inst.ram[5729]===5932&&dut.ram_inst.ram[5754]===13&&dut.ram_inst.ram[5780]===10,"first string and alias immutable");
     command("World");input_finish(1,5,7,0);
     find_text("Atlas \"16\"");find_text("World");find_text("5");find_text("65");find_text("\"16\"");find_text("OK");find_text("BASIC OK 5");
     ck(dut.ram_inst.ram[4512]===5932&&dut.ram_inst.ram[4513]===5932&&dut.ram_inst.ram[4514]===5944&&dut.ram_inst.ram[4515]===5&&dut.ram_inst.ram[4516]===65&&dut.ram_inst.ram[4517]===5938,"exact staged string snapshots and slice");
     ck(dut.ram_inst.ram[5728]===5944&&dut.ram_inst.ram[5729]===5932&&dut.ram_inst.ram[5878]===5949,"immutable arena after streaming");
     $display("native string INPUT quote/alias/slice/compare snapshot result5");$fflush();
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command("BASIC SIEMPTY.BAS");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(SIEMPTY_LBA,0);input_ready(0,1,"? A$: ");
     ck(dut.ram_inst.ram[5878]===5932,"new BASIC resets arena");
     command("");input_finish(1,7,2,0);
     ck(dut.ram_inst.ram[4512]===0&&dut.ram_inst.ram[4801]===1&&dut.ram_inst.ram[5878]===5932,"empty string consumes no raw arena");
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command("BASIC STRIN.BAS");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(STRIN_LBA,0);input_ready(0,1,"Name ? A$: ");
     key_event(140);input_finish(11,0,0,1);
     find_text("BASIC ERROR 11 LINE 1");
     $display("native string INPUT empty and cancellation");$fflush();
     input_start("INPUT.BAS",INPUT_LBA);command("20");input_ready(1,3,"? B: ");
     command("22");input_finish(1,42,3,0);
     find_text("Before");find_text("BASIC OK 42");
     $display("native numeric INPUT still works in string profile");$fflush();
   end
 endtask
 task val_cases;
   begin
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command("BASIC VAL.BAS");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(VAL_LBA,0);input_ready(0,1,"Number ? A$: ");
     command("54");input_finish(1,54,2,0);
     ck(dut.ram_inst.ram[4512]===42&&dut.ram_inst.ram[4513]===16'hfff4&&dut.ram_inst.ram[4800]===0&&dut.ram_inst.ram[4801]===0,"native VAL heap and slice arithmetic");
     find_text("42");find_text("-12");find_text("BASIC OK 54");
     basic("VALERR.BAS",VALERR_DIR,VALERR_LBA,3,0,0,3);
     absent_text("Withheld");find_text("BASIC ERROR 3 LINE 3");
     $display("native VAL heap, slice and overflow");$fflush();
   end
 endtask
 task str_cases;
   begin
     basic("STR.BAS",STR_DIR,STR_LBA,1,42,4,0);
     ck(dut.ram_inst.ram[4512]===5932&&dut.ram_inst.ram[4513]===5934&&dut.ram_inst.ram[4514]===5940&&dut.ram_inst.ram[4515]===6,"native STR numeric formatting snapshots");
     ck(dut.ram_inst.ram[5728]===5934&&dut.ram_inst.ram[5729]===5932&&dut.ram_inst.ram[5878]===5942,"native STR arena immutable aliases");
     find_text("42");find_text("-32768");find_text("49");find_text("6");find_text("BASIC OK 42");
     basic("STRCAP.BAS",STRCAP_DIR,STRCAP_LBA,6,0,0,5);
     absent_text("Withheld");find_text("BASIC ERROR 6 LINE 5");
     ck(dut.ram_inst.ram[5878]===6142&&dut.ram_inst.ram[5728]===6136,"STR capacity no partial allocation");
     $display("native STR signed format, aliases, composition and capacity");$fflush();
   end
 endtask
 task concat_cases;
   begin
     prev=dut.ram_inst.ram[187];base_writes=writes;
     command("BASIC CONCAT.BAS");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     feed(CONCAT_LBA,0);input_ready(0,1,"Name ? A$: ");
     command("Atlas");input_finish(1,12,3,0);
     ck(dut.ram_inst.ram[4512]===5939&&dut.ram_inst.ram[4513]===5951&&dut.ram_inst.ram[4514]===5939&&dut.ram_inst.ram[5878]===5961,"native concat exact immutable staged spans");
     find_text("Hello Atlas!");find_text("Answer: 42");find_text("BASIC OK 12");
     basic("CONCAP.BAS",CONCAP_DIR,CONCAP_LBA,6,0,0,4);
     absent_text("Withheld");find_text("BASIC ERROR 6 LINE 4");
     ck(dut.ram_inst.ram[5878]===5932&&dut.ram_inst.ram[5756]===0,"concat capacity no partial allocation");
     $display("native concat INPUT/STR/alias/atomic capacity");$fflush();
   end
 endtask
 task chr_cases;
   begin
     basic("CHR.BAS",CHR_DIR,CHR_LBA,1,65,3,0);
     ck(dut.ram_inst.ram[4512]===5935&&dut.ram_inst.ram[4513]===3&&dut.ram_inst.ram[4514]===5940&&dut.ram_inst.ram[5878]===5941,"CHR quote and concat exact snapshots");
     find_text("\"A\"");find_text("3");find_text("B");find_text("BASIC OK 65");
     basic("CHRERR.BAS",CHRERR_DIR,CHRERR_LBA,10,0,0,2);
     absent_text("Withheld");find_text("BASIC ERROR 10 LINE 2");
     ck(dut.ram_inst.ram[5878]===5932&&dut.ram_inst.ram[5754]===0,"invalid CHR no partial allocation");
     $display("native CHR printable ASCII, quote and control rejection");$fflush();
   end
 endtask
 task app_ready(input integer prev_frames,input integer mode);
   begin
     wait(app_frames>prev_frames&&dut.ram_inst.ram[155]===14);
     if(mode==1)published();else begin wait(dut.native_display.path.active_mode&&!dut.native_display.path.reject);#1;end
     ck(dut.ram_inst.ram[2805]===16'(mode),"actual APP mode");
   end
 endtask
 task app_text_frame(input integer which);
   begin
     for(integer i=0;i<3604;i=i+1)
       ck(front_cell(i)===(which==0?app_text0[i]:which==1?app_text1[i]:app_text2[i]),"exact actual user APP text cell");
   end
 endtask
 task app_gui_frame(input integer which);
   integer base;
   begin
     base=dut.vga_active_base;
     ck(base==A_BASE||base==2*A_BASE,"actual APP framebuffer base");
     for(integer i=0;i<SPAN;i=i+1)
       ck(model[base+i]===(which==1?app_gui1[i]:app_gui2[i]),"exact actual user APP GUI word");
   end
 endtask
 task user_app_cases;
   integer last_frame,previous;
   begin
     phase=6;last_frame=app_frames;command(APP_CASE_TEST?"RUN CASECHK.ATX":APP_MOD_TEST?"RUN CYCLE.ATX":APP_CONCAT_TEST?"RUN GREET.ATX":APP_MATCH_TEST?"RUN MATCH.ATX":APP_CONVERT_TEST?"RUN NUMFIELD.ATX":APP_SLICE_TEST?"RUN LINEEDIT.ATX":APP_STRING_TEST?"RUN TEXTIN.ATX":"RUN COUNTER.ATX");
     for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);
     for(integer i=0;i<COUNTER_N;i=i+1)feed(COUNTER_LBA+i,0);
     app_ready(last_frame,1);app_text_frame(0);
     if(APP_CASE_TEST)begin
       last_frame=app_frames;key_event(128);app_ready(last_frame,1);app_text_frame(1);
       $display("actual file-backed APP ASCII case conversion matched");$fflush();
       last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
       last_frame=app_frames;key_event(129);app_ready(last_frame,2);
       last_frame=app_frames;key_event(83);app_ready(last_frame,2);
       mouse_event(50,125,0,1);mouse_event(50,125,1,1);last_frame=app_frames;
       mouse_event(50,125,0,1);app_ready(last_frame,2);app_gui_frame(2);
       $display("actual APP native case-insensitive GUI condition matched");$fflush();
     end else if(APP_MOD_TEST)begin
       last_frame=app_frames;key_event(43);app_ready(last_frame,1);app_text_frame(1);
       $display("actual file-backed APP signed remainder matched");$fflush();
       last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
       mouse_event(40,45,0,1);mouse_event(40,45,1,1);last_frame=app_frames;
       mouse_event(40,45,0,1);app_ready(last_frame,2);app_gui_frame(2);
       $display("actual APP native cyclic counter GUI frame matched");$fflush();
     end else if(APP_CONCAT_TEST)begin
       last_frame=app_frames;key_event(88);app_ready(last_frame,1);app_text_frame(1);
       last_frame=app_frames;key_event(129);app_ready(last_frame,1);
       $display("actual file-backed APP text concatenation matched");$fflush();
       last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
       last_frame=app_frames;key_event(33);app_ready(last_frame,2);
       mouse_event(50,125,0,1);mouse_event(50,125,1,1);last_frame=app_frames;
       mouse_event(50,125,0,1);app_ready(last_frame,2);app_gui_frame(2);
       $display("actual APP native concatenation GUI frame matched");$fflush();
     end else if(APP_MATCH_TEST)begin
       last_frame=app_frames;key_event(128);app_ready(last_frame,1);app_text_frame(1);
       $display("actual file-backed APP string condition matched");$fflush();
       last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
       last_frame=app_frames;key_event(129);app_ready(last_frame,2);
       last_frame=app_frames;key_event(115);app_ready(last_frame,2);
       mouse_event(50,125,0,1);mouse_event(50,125,1,1);last_frame=app_frames;
       mouse_event(50,125,0,1);app_ready(last_frame,2);app_gui_frame(2);
       $display("actual APP native case-sensitive GUI condition matched");$fflush();
     end else if(APP_CONVERT_TEST)begin
       last_frame=app_frames;key_event(128);app_ready(last_frame,1);app_text_frame(1);
       $display("actual file-backed APP signed decimal conversion matched");$fflush();
       last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
       last_frame=app_frames;key_event(129);app_ready(last_frame,2);
       last_frame=app_frames;key_event(53);app_ready(last_frame,2);
       mouse_event(50,125,0,1);mouse_event(50,125,1,1);last_frame=app_frames;
       mouse_event(50,125,0,1);app_ready(last_frame,2);app_gui_frame(2);
       $display("actual APP native decimal input and GUI calculation matched");$fflush();
     end else if(APP_SLICE_TEST)begin
       last_frame=app_frames;key_event(130);app_ready(last_frame,1);
       last_frame=app_frames;key_event(130);app_ready(last_frame,1);
       last_frame=app_frames;key_event(88);app_ready(last_frame,1);app_text_frame(1);
       last_frame=app_frames;key_event(129);app_ready(last_frame,1);
       $display("actual file-backed APP caret movement, insertion and Backspace matched");$fflush();
       last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
       last_frame=app_frames;key_event(132);app_ready(last_frame,2);
       last_frame=app_frames;key_event(33);app_ready(last_frame,2);app_gui_frame(2);
       $display("actual APP GUI arrow and insertion frame matched");$fflush();
     end else begin
     last_frame=app_frames;key_event(APP_STRING_TEST?33:43);app_ready(last_frame,1);app_text_frame(1);
     if(APP_STRING_TEST)begin
       last_frame=app_frames;key_event(129);app_ready(last_frame,1);app_text_frame(0);
       last_frame=app_frames;key_event(33);app_ready(last_frame,1);app_text_frame(1);
       $display("actual file-backed mutable APP string and Backspace matched");
     end else $display("actual file-backed APP TEXT frames and plus key");$fflush();
     last_frame=app_frames;key_event(141);app_ready(last_frame,2);app_gui_frame(1);
     $display("actual dual-mode APP first GUI frame matched");$fflush();
     mouse_event(40,APP_STRING_TEST?155:45,0,1);mouse_event(40,APP_STRING_TEST?155:45,1,1);last_frame=app_frames;
     mouse_event(40,APP_STRING_TEST?155:45,0,1);app_ready(last_frame,2);app_gui_frame(2);
     $display("actual APP native mouse/button and second GUI frame matched");$fflush();
     end
     last_frame=app_frames;key_event(141);app_ready(last_frame,1);app_text_frame(2);
     previous=dut.ram_inst.ram[187];key_event(140);shell_done(69,previous);
     ck(!dut.native_display.path.active_mode&&dut.ram_inst.ram[2805]===0&&dut.ram_inst.ram[2785]===0,"native APP closes to TEXT and clears app lifecycle state");
     for(integer i=0;i<2304;i=i+1)ck(dut.ram_inst.ram[6912+i]===dir_saved[i],"directory unchanged after user APP");
     phase=2;
   end
 endtask
 task desktop_and_audio;
   integer sx,sy,index,prev_response,original_draws;
   logic[15:0] word_value;
   logic[7:0] colour;
   begin
     phase=3;prev_response=dut.ram_inst.ram[187];command("DESKTOP");
     wait(dut.ram_inst.ram[187]!==prev_response&&dut.ram_inst.ram[155]===1);#1;
     ck(dut.ram_inst.ram[188]===47&&dut.ram_inst.ram[14051]===1&&dut.ram_inst.ram[14050]===0,"native banked DESKTOP entry");
     ck(clear_writes==SPAN&&draw_writes>0&&dut.native_display.path.active_mode&&dut.vga_active_base===A_BASE,"native launcher frame published");
     ck(cursor_writes==128&&dut.ram_inst.ram[14088]===1&&dut.spr_inst.flags[3:0]===0,"cursor initialized and hidden");
     for(integer i=0;i<SPAN;i++)begin
       if(model[A_BASE+i]!==expected_frame[i])$display("frame word %0d logical y=%0d x=%0d actual=%h expected=%h",i,i/427,(i%427)*2,model[A_BASE+i],expected_frame[i]);
       ck(model[A_BASE+i]===expected_frame[i],"all launcher framebuffer words");
     end
     $display("banked desktop all %0d words matched, %0d draw writes",SPAN,draw_writes);$fflush();
     phase=4;
     wait(dut.vga_frame_start);wait(dut.native_display.path.hcount==3&&dut.native_display.path.vcount==0);
     for(integer y=0;y<720;y++)begin
       for(integer x=0;x<1280;x++)begin
         wait(dut.native_display.path.hcount==x+3&&dut.native_display.path.vcount==y);#0.001;
         sx=x*427/640;sy=y*2/3;index=sy*427+sx/2;
         word_value=expected_frame[index];colour=sx%2?word_value[7:0]:word_value[15:8];
         ck(de&&rgb===rgb332(colour)&&!dut.vga_scanout_underflow,"exact full native 720p launcher pixel");desktop_pixels++;
       end
     end
     ck(desktop_pixels==921600,"complete active launcher image");
     original_draws=draw_writes;
     mouse_event(600,95,0,1);
     wait(dut.spr_inst.cache_present[0]&&dut.spr_inst.cache_x[9:0]==600&&dut.spr_inst.cache_y[8:0]==95);
     wait(dut.native_display.path.hcount==(600*640+426)/427+3&&dut.native_display.path.vcount==(95*3+1)/2);#0.001;
     ck(de&&rgb===24'h000000&&!dut.vga_scanout_underflow,"native pointer black outline");
     mouse_event(600,95,1,1);mouse_event(600,95,0,1);
     wait(dut.ram_inst.ram[187]!==prev_response+1&&dut.ram_inst.ram[155]===1);
     published();
     ck(dut.ram_inst.ram[188]===40&&dut.ram_inst.ram[14051]===0&&dut.spr_inst.flags[3:0]===0&&draw_writes==original_draws,"mouse close returns native TEXT");
     $display("banked desktop actual %0d HDMI pixels, pointer close PASS",desktop_pixels);$fflush();
     phase=5;prev_response=dut.ram_inst.ram[187];command("BEEP");shell_done(49,prev_response);
     ck(transitions>=390&&transitions<=410&&dut.snd_inst.regs[0]==0&&dut.snd_inst.regs[1]==0&&left==0&&right==0,"200 ms real native PSG stops silent");
     $display("PASS exact SDK0.13 GUI/audio: %0d framebuffer words, %0d HDMI pixels, %0d cursor writes, %0d 1 kHz transitions, %0d audio clocks",SPAN,desktop_pixels,cursor_writes,transitions,audio_cycles);$fflush();
   end
 endtask
 reg[1023:0] romfile,diskfile,framefile,cursorfile,appfile; logic[31:0] cdc_status_test;
 initial begin
    if(!$value$plusargs("ROM=%s",romfile)||!$value$plusargs("DISK=%s",diskfile))$fatal;
    $readmemh(romfile,rom);$readmemh(diskfile,disk);
    if(GUI_AUDIO_TEST)begin if(!$value$plusargs("FRAME=%s",framefile)||!$value$plusargs("CURSOR=%s",cursorfile))$fatal;
      $readmemh(framefile,expected_frame);$readmemh(cursorfile,cursor_expected);end
    if(APP_PREVIEW_TEST)begin
      if(!$value$plusargs("APP_TEXT0=%s",appfile))$fatal;$readmemh(appfile,app_text0);
      if(!$value$plusargs("APP_TEXT1=%s",appfile))$fatal;$readmemh(appfile,app_text1);
      if(!$value$plusargs("APP_TEXT2=%s",appfile))$fatal;$readmemh(appfile,app_text2);
      if(!$value$plusargs("APP_GUI1=%s",appfile))$fatal;$readmemh(appfile,app_gui1);
      if(!$value$plusargs("APP_GUI2=%s",appfile))$fatal;$readmemh(appfile,app_gui2);
    end
    for(integer i=0;i<MODEL_WORDS;i=i+1)model[i]=16'hf00d;
    for(integer i=0;i<16384;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
    repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
    wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();ck(dut.hack_plus&&dut.hps_cpu_halt&&overlay_blocked,"loader halt");
    if(TYPED_LOADER)begin
      if(!$value$plusargs("PIN=%h",pinned_digest))$fatal(1,"external exact image pin required");
      if(REGISTER_CDC_TEST)begin
        @(negedge clk);cdc_reset=0;repeat(20)tick();ck(d_session_ready&&!cdc_lease,"source-profile fresh idle/no lease");
        cdc_rd(0,cdc_status_test);ck(cdc_status_test==32'h41544231,"relative ATB1 identity");
        cdc_rd(2,cdc_status_test);ck(cdc_status_test==32'h41544f31,"relative ATO1 capability");
        cdc_rd(1,cdc_status_test);ck(!cdc_status_test[0]&&cdc_status_test[4]&&cdc_status_test[5],"source-profile held before grant");
        @(negedge clk);typed_lease=1;repeat(20)tick();ck(cdc_lease,"fresh independent simulated supervisor grant");
      end else begin @(negedge clk);typed_lease=1;repeat(2)tick();end
      ck(typed_capability==32'h41544f31&&typed_phase==0&&typed_hold,"typed boot capability");
      typed_command(1,0,0,0,0);typed_command(2,3,0,0,pinned_digest);
      for(integer i=0;i<ROM_WORDS;i=i+1)begin typed_command(3,0,i,rom[i],0);ck(written==i+1&&!overlay_ready,"typed stage exact SDK");end
      if(REGISTER_CDC_TEST)begin $display("Source-profile exact staged %0d words",ROM_WORDS);$fflush();end
      for(integer i=0;i<ROM_WORDS;i=i+1)begin typed_command(4,0,i,rom[i],0);ck(verified==i+1&&!overlay_ready,"typed actual exact SDK readback");end
      ck(typed_phase==3&&typed_digest==pinned_digest,"device verified independently pinned SHA");
      if(REGISTER_CDC_TEST)begin $display("Source-profile exact readback and native SHA");$fflush();end
      typed_command(5,0,0,0,0);ck(overlay_ready&&overlay_blocked&&typed_phase==4&&pages==3,"typed publish exact SDK while held");
      host_write(0,6);ck(overlay_blocked&&typed_hold&&!dut.hps_cpu_halt,"legacy host release cannot bypass typed hold");
      typed_command(6,0,0,0,0);ck(!overlay_blocked&&!typed_hold&&typed_phase==5,"typed run releases actual guest");
    end else begin
      loader(1,0,0);
      for(integer i=0;i<ROM_WORDS;i=i+1)begin loader(2,i,rom[i]);ck(written==i+1&&!overlay_ready,"stage exact SDK");end
      for(integer i=0;i<ROM_WORDS;i=i+1)begin loader(4,i,rom[i]);ck(verify_pending&&!overlay_ready,"verify issue");loader(0,0,0);ck(verified==i+1&&!overlay_ready,"verify exact SDK");end
      loader(8,0,0);ck(overlay_ready&&overlay_blocked&&pages==3,"publish exact SDK while held");
      loader(0,0,0);@(negedge clk);overlay_hold=0;host_write(0,6);
    end
    wait(dut.ram_inst.ram[155]===1);published();ck(dut.ram_inst.ram[16]===16'h1601&&dut.ram_inst.ram[189]===0,"actual SDK boot, no unsolicited automount");
    find_text("ATLAS16");$display("banked SDK guest ready");$fflush();
    if(GUI_AUDIO_TEST)desktop_and_audio();else begin
    phase=1;host_write(20,32'h12345678);host_write(22,0);
    prev=dut.ram_inst.ram[187];command("MOUNT");feed(0,0);for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);shell_done(6,prev);
    ck(dut.ram_inst.ram[189]===1,"native mounted full SDK image");
    for(integer i=0;i<2304;i=i+1)dir_saved[i]=dut.ram_inst.ram[6912+i];
    prev=dut.ram_inst.ram[187];command("FONT ATLAS.FNT");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);for(integer i=0;i<FONT_N;i=i+1)feed(FONT_LBA+i,0);shell_done(70,prev);
    ck(dut.ram_inst.ram[3000]===1&&font_writes==2003,"font validated");
    for(integer i=0;i<2003;i=i+1)ck(model[(213+dut.ram_inst.ram[3001])*4096+i]===disk[FONT_LBA*256+i],"exact independent font bytes");
    phase=2;
    if(APP_PREVIEW_TEST)user_app_cases();else if(CHR_TEST)begin chr_cases();concat_cases();end else if(CONCAT_TEST)concat_cases();else if(STR_TEST)str_cases();else if(VAL_TEST)val_cases();else if(STRING_INPUT_TEST)string_input_cases();else if(MOD_TEST)begin mod_cases();prompt_cases();end else if(PROMPT_TEST)prompt_cases();else begin
    basic("ARRAY.BAS",ARRAY_DIR,ARRAY_LBA,1,55,9,0);
    find_text("Squares:");find_text("25");find_text("Sum:");find_text("BASIC OK 55");
    basic("STRINGS.BAS",STRING_DIR,STRING_LBA,1,7,4,0);
    find_text("Hello World");find_text("Atlas16");find_text("11");find_text("BASIC OK 7");
    basic("ARRERR.BAS",ARRERR_DIR,ARRERR_LBA,10,0,0,3);find_text("BASIC ERROR 10 LINE 3");
    basic("STRERR.BAS",STRERR_DIR,STRERR_LBA,4,0,0,3);find_text("BASIC ERROR 4 LINE 3");absent_text("First");
    if(SLICES_TEST)begin
      basic("SLICE.BAS",SLICE_DIR,SLICE_LBA,1,65,6,0);
      find_text("Atlas");find_text("16");find_text("tla");find_text("65");find_text("5");find_text("\"b\"");find_text("BASIC OK 65");
      basic("SLERR.BAS",SLERR_DIR,SLERR_LBA,10,0,0,3);find_text("BASIC ERROR 10 LINE 3");absent_text("Withheld");
    end
    if(COMPARE_TEST)begin
      basic("CMP.BAS",CMP_DIR,CMP_LBA,1,15,5,0);
      find_text("Same");find_text("Case");find_text("Quote");find_text("Order");find_text("Loop");find_text("BASIC OK 15");
      basic("CMPERR.BAS",CMPERR_DIR,CMPERR_LBA,2,0,0,3);find_text("BASIC ERROR 2 LINE 3");absent_text("Withheld");
    end
    if(INPUT_TEST)input_cases();
    end
    prev=dut.ram_inst.ram[187];command("PUT @EXIT");shell_done(62,prev);
    prev=dut.ram_inst.ram[187];command("PUT 0;JMP");shell_done(56,prev);
    prev=dut.ram_inst.ram[187];command("LABEL EXIT");shell_done(63,prev);
    ck(dut.ram_inst.ram[14200]===2&&dut.ram_inst.ram[14201]===16'hea87,"native third page monitor fixup");
    ck(bank_entries>10&&irq_accepts>0,"bank and IRQ exercised");end
    if(GUI_AUDIO_TEST)ck(irq_accepts>0,"actual timer IRQs during graphics and sound");
    if(REGISTER_CDC_TEST)begin
      @(negedge clk);typed_lease=0;repeat(8)tick();cdc_rd(1,cdc_status_test);
      ck(!cdc_status_test[0]&&cdc_status_test[4]&&cdc_status_test[5]&&!cdc_status_test[6]&&typed_digest==0,"source-profile independent revoke holds and clears verified image");
      @(negedge clk);typed_lease=1;repeat(12)tick();cdc_rd(1,cdc_status_test);
      ck(!cdc_status_test[0]&&!cdc_lease&&overlay_blocked,"source-profile spent lease cannot rearm");
      @(negedge clk);typed_lease=0;repeat(8)tick();
      ck(h_drained&&d_drained&&!h_protocol_fault&&cdc_host_reads==cdc_target_reads&&cdc_host_writes==cdc_target_writes,"source-profile exact drained transfer counts");
      ck(cdc_replies==2*ROM_WORDS+4,"source-profile exact typed command count");
      $display("PASS source-profile async ATB1 ingress %0d typed replies, %0d host/target reads, %0d host/target writes",cdc_replies,cdc_host_reads,cdc_host_writes);$fflush();
    end
    @(negedge clk);overlay_hold=1;typed_lease=0;quiesce_request=1;wait(quiescent);#1;ck(!enabled&&overlay_blocked,"drained protected synthetic DDR");
    if(TYPED_LOADER)begin ck(!overlay_ready&&typed_phase==6&&typed_digest==0,"typed lease revoked after guest, no publication");$display("Typed exact guest SHA %h",pinned_digest);end
    $display("PASS exact SDK%s on actual logical native top %0d checks, %0d retires, %0d bank switches, %0d IRQs, %0d sectors, %0d DDR reads/%0d writes",APP_CASE_TEST?"0.32-app-case":APP_MOD_TEST?"0.31-app-mod":APP_CONCAT_TEST?"0.30-app-concat":APP_MATCH_TEST?"0.29-app-compare":APP_CONVERT_TEST?"0.28-app-conversion":APP_SLICE_TEST?"0.27-app-slices":APP_STRING_TEST?"0.25-app-strings":APP_PREVIEW_TEST?"0.24-app":CHR_TEST?"0.23-focused":CONCAT_TEST?"0.22-focused":STR_TEST?"0.21-focused":VAL_TEST?"0.20-focused":STRING_INPUT_TEST?"0.19-focused":MOD_TEST?"0.18-focused":PROMPT_TEST?"0.17-focused":INPUT_TEST?"0.16":COMPARE_TEST?"0.15":SLICES_TEST?"0.14":"0.13",checks,retired,bank_entries,irq_accepts,sector_count,reads,writes);$finish;
 end
 initial begin #(GUI_AUDIO_TEST||INPUT_TEST||APP_PREVIEW_TEST?64'd6000000000:64'd1800000000);$fatal(1,"banked guest timeout PC=%h state=%d sector=%d phase=%d",dut.cpu_pc,dut.ram_inst.ram[155],sector_count,phase);end
endmodule
