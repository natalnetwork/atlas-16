`timescale 1ns/1ps
// Full linked ROM, real HPS mailbox sector service, native banked TEXT apps.
module tb_atlas_native_text_app_shell #(parameter ROM_WORDS=28000,FONT_FILE="atlas_native12x21.hex",POINTER_MODE=1,CURSOR_MODE=1,SECTOR_COUNT=17,FRAME_COUNT=8,EDIT_LBA=11,EDIT_N=5,BASIC_LBA=7,BASIC_N=4,BAD_LBA=2,BAD_N=5,LEGACY_LBA=16,GUI_TEST=0,FONT_LBA=2,FONT_N=8,KEY_POLL_PC=0,NATIVE_BASIC_TEST=0,SOURCE_LBA=2,SOURCE_N=1,FAIL_LBA=3,FAIL_N=1);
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

 localparam APP_BASE=32'hd0000,APP_SIZE=(GUI_TEST?7:5)*4096,BACKUP_BASE=32'hd4000,SPAN=204960,A_BASE=32'h40000,B_BASE=32'h80000,CURSOR_BASE=32'hc0000;
 reg [15:0] rom[0:ROM_WORDS-1],reset_words[0:8191],app_words[0:APP_SIZE-1];
 reg [15:0] disk[0:SECTOR_COUNT*256-1],expected[0:FRAME_COUNT*3604-1],saved[0:3603];
 integer checks=0,reads=0,boot_writes=0,app_reads=0,app_writes=0,backup_writes=0,backup_reads=0,irq_accepts=0,retired=0;
 integer relative,wa,lane,enabled_count,phase=0,sector_id=1,sector_count=0,frame_count=0;
 integer saved_backups=0,restore_checks=0,app_cells=0,text_commits=0;
 reg [15:0] gfx_a[0:(GUI_TEST?SPAN:1)-1],gfx_b[0:(GUI_TEST?SPAN:1)-1],cursor_tile[0:127];
 reg [15:0] gfx_expected[0:(GUI_TEST?FRAME_COUNT*SPAN:1)-1];
 integer gui_writes=0,gui_reads=0,cursor_writes=0;
 function automatic logic in_gui(input integer address);
   in_gui=GUI_TEST&&((address>=A_BASE&&address<A_BASE+SPAN)||(address>=B_BASE&&address<B_BASE+SPAN));
 endfunction
 task ck(input logic yes,input string message);
   if(yes!==1'b1)$fatal(1,"%s phase=%0d PC=%h state=%h frame=%d sector=%d t=%t",message,phase,dut.cpu_pc,dut.ram_inst.ram[155],frame_count,sector_count,$time);
   else checks=checks+1;
 endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input[4:0] addr,input[31:0] data);
   begin @(negedge clk);ha=addr;hd=data;hw=1;tick();@(negedge clk);hw=0;end
 endtask
 task load_word(input[14:0] addr,input[15:0] data);
   begin host_write(2,addr);host_write(3,data);host_write(0,2);repeat(2)tick();end
 endtask
 function automatic [15:0] lookup(input integer address);
   if(address<8192)lookup=reset_words[address];
   else if(address>=APP_BASE&&address<APP_BASE+APP_SIZE)lookup=app_words[address-APP_BASE];
   else if(GUI_TEST&&address>=A_BASE&&address<A_BASE+SPAN)lookup=gfx_a[address-A_BASE];
   else if(GUI_TEST&&address>=B_BASE&&address<B_BASE+SPAN)lookup=gfx_b[address-B_BASE];
   else if(GUI_TEST&&address>=CURSOR_BASE&&address<CURSOR_BASE+128)lookup=cursor_tile[address-CURSOR_BASE];
   else lookup=16'hffff;
 endfunction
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
       if(av_read)begin
         ck(!pending&&!av_write&&av_byteenable==32'hffffffff,"native read protocol");
         ck(relative<SPAN||(relative>=APP_BASE&&relative<APP_BASE+APP_SIZE)||in_gui(relative)||(GUI_TEST&&relative>=CURSOR_BASE&&relative<CURSOR_BASE+128),"only reset/video or reserved app reads");
         if(in_gui(relative))gui_reads<=gui_reads+1;
         if(relative>=APP_BASE)app_reads<=app_reads+1;
         for(integer j=0;j<16;j=j+1)pending_data[j*16+:16]=lookup(relative+j);
         pending<=1;reads<=reads+1;
       end else begin
         enabled_count=0;lane=-1;
         for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)begin enabled_count=enabled_count+1;lane=j;end
           else ck(av_byteenable[j*2+:2]==0,"paired word strobe");
         ck(enabled_count==1,"one native word");
         wa=relative+lane;
         if(phase==0)begin ck(wa<8192,"boot scratch writes only");reset_words[wa]<=av_writedata[lane*16+:16];boot_writes<=boot_writes+1;end
         else if(in_gui(wa))begin
           ck(dut.vga_active_base!=(wa>=B_BASE?B_BASE:A_BASE),"only draw to inactive GUI surface");
           if(wa>=B_BASE)gfx_b[wa-B_BASE]<=av_writedata[lane*16+:16];else gfx_a[wa-A_BASE]<=av_writedata[lane*16+:16];
           gui_writes<=gui_writes+1;
         end else if(GUI_TEST&&wa>=CURSOR_BASE&&wa<CURSOR_BASE+128)begin
           ck(dut.spr_inst.flags[3:0]==0,"cursor shape writes hidden");
           cursor_tile[wa-CURSOR_BASE]<=av_writedata[lane*16+:16];cursor_writes<=cursor_writes+1;
         end else begin
           ck(wa>=APP_BASE&&wa<APP_BASE+APP_SIZE,"bounded app write");
           app_words[wa-APP_BASE]<=av_writedata[lane*16+:16];app_writes<=app_writes+1;
           if(wa>=BACKUP_BASE&&wa<BACKUP_BASE+4096)begin
             ck(wa-BACKUP_BASE<3604,"backup body bounds");
             ck(av_writedata[lane*16+:16]===dut.ram_inst.ram[10000+wa-BACKUP_BASE],"backup exact source");
             backup_writes<=backup_writes+1;
           end
         end
       end
     end
   end
   if(!dut.rst&&!dut.hps_cpu_halt)begin
     ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected,"no protocol/core faults");
     if(dut.cpu_retire)retired<=retired+1;
     if(dut.cpu_irq_accept)begin ck(dut.irq_source==2,"timer IRQ only");irq_accepts<=irq_accepts+1;end
     if(dut.per_write&&dut.sel_storage)begin
       ck(!(dut.cpu_mem_addr==16'h6480&&(dut.cpu_mem_out==1||dut.cpu_mem_out==3))&&dut.cpu_mem_addr!=16'h6485,"read-only sector HAL");
     end
     // Check ownership at CPU bank request boundary, not inferred from
     // delayed backing-line response. No hidden suppressed active writes.
     if(dut.bank_req_valid&&dut.bank_req_ready&&dut.bank_req_addr[15:12]==7&&dut.bank_window.bank_index>=208)begin
       ck(phase!=0&&dut.bank_window.bank_index<=(GUI_TEST?214:212),"app window bank range");
       if(dut.bank_req_write)begin
         ck(!dut.bank_window.write_protect,"app write not suppressed");
         ck(dut.bank_window.bank_index==209-dut.ram_inst.ram[2806]||
            dut.bank_window.bank_index==211-dut.ram_inst.ram[2806]||
            dut.bank_window.bank_index==212||(GUI_TEST&&dut.bank_window.bank_index>=213&&(dut.ram_inst.ram[3000]!=1||dut.bank_window.bank_index!=213+dut.ram_inst.ram[3001])),"inactive state/frame, font or backup write");
       end else begin
         if(dut.bank_window.bank_index==208+dut.ram_inst.ram[2806]||
            dut.bank_window.bank_index==210+dut.ram_inst.ram[2806]||(GUI_TEST&&dut.ram_inst.ram[3000]==1&&dut.bank_window.bank_index==213+dut.ram_inst.ram[3001]))
           ck(dut.bank_window.write_protect,"active read only");
         if(dut.bank_window.bank_index==212)begin
           ck(dut.bank_req_addr[11:0]<3604,"backup aperture bounds");
           if(dut.bank_window.write_protect)backup_reads<=backup_reads+1;
         end
       end
     end
     if(dut.native_display.path.commit)text_commits<=text_commits+1;
     ck(!dut.native_display.path.reject,"text staging not rejected");
   end
 end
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
     @(negedge clk);ha=19;#1;ck(hr==lba,"sector LBA");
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
 task app_frame;
   begin
     wait(dut.ram_inst.ram[155]===14);published();
     ck(dut.ram_inst.ram[2804]===1&&dut.ram_inst.ram[2805]===1,"real guest event committed");
     ck(dut.bank_window.bank_index==0&&!dut.bank_window.write_protect,"restored boot bank selector");
     for(integer i=0;i<3604;i=i+1)begin
       ck(dut.ram_inst.ram[10000+i]===expected[3604*frame_count+i],"app shadow matches independent cells");
       ck(front_cell(i)===expected[3604*frame_count+i],"actual acknowledged front matches independent cells");
       app_cells=app_cells+2;
     end
     frame_count=frame_count+1;
     $display("native app frame %0d complete, %0d checks",frame_count,checks);$fflush();
   end
 endtask
 task gui_frame;
   begin
     wait(dut.ram_inst.ram[155]===14&&dut.native_display.path.active_mode&&!dut.native_display.path.mode_busy);#1;
     ck(dut.ram_inst.ram[2804]===1&&dut.ram_inst.ram[2805]===2&&dut.ram_inst.ram[13744]===0,"native GUI event presented");
     ck(dut.vga_active_base==A_BASE||dut.vga_active_base==B_BASE,"known native GUI front");
     for(integer i=0;i<SPAN;i=i+1)begin
       ck((dut.vga_active_base==A_BASE?gfx_a[i]:gfx_b[i])===gfx_expected[frame_count*SPAN+i],"actual complete GUI framebuffer");
       app_cells=app_cells+1;
     end
     frame_count=frame_count+1;
     $display("native GUI frame %0d complete, %0d checks",frame_count,checks);$fflush();
   end
 endtask
 task pointer_event(input[9:0] x,input[8:0] y,input[3:0] buttons);
   reg[15:0] seq;
   begin
     host_write(14,{8'ha6,1'b1,buttons,y,x});seq=dut.hps_mouse_meta;
     wait(dut.ram_inst.ram[14061]===seq);#1;
     // Wait for input state machine to complete, or for an accepted
     // click to dispatch the next native event.
     wait(dut.cpu_pc===15'(KEY_POLL_PC));#1;
   end
 endtask
 task backup_snapshot;
   begin
     ck(backup_writes==(saved_backups+1)*3604,"exactly one full backup per successful launch");
     for(integer i=0;i<3604;i=i+1)saved[i]=app_words[BACKUP_BASE-APP_BASE+i];
     saved_backups=saved_backups+1;
   end
 endtask
 task app_exit(input integer previous);
   integer row,col;
   string close_text,prompt_text;
   reg [15:0] c;
   begin
     close_text="APP CLOSED";prompt_text="ATLAS> ";
     row=dut.ram_inst.ram[13605];col=dut.ram_inst.ram[13604];
     key_event(140);shell_done(69,previous);
     ck(dut.ram_inst.ram[2785]===0&&dut.ram_inst.ram[2805]===0,"app closed and invalidated");
     // For this short transcript no scroll; prior rows and the original
     // command row are not changed by the appended response.
     ck(row<31&&col<106,"bounded original console cursor");
     for(integer i=0;i<(row+1)*106;i=i+1)begin ck(front_cell(i)===saved[i],"restored shell transcript");restore_checks=restore_checks+1;end
     for(integer i=0;i<10;i=i+1)begin c=front_cell((row+1)*106+i);ck(c[7:0]===close_text[i],"APP CLOSED text");end
     for(integer i=0;i<7;i=i+1)begin c=front_cell((row+2)*106+i);ck(c[7:0]===prompt_text[i],"restored prompt");end
     ck(backup_reads==saved_backups*3604,"exact read-only restore");
     $display("native shell restored after app %0d",saved_backups);$fflush();
   end
 endtask
 task transcript_line(input integer row,input string message);
   reg [15:0] c;
   begin
     ck(row>=0&&row<34,"native BASIC transcript row");
     for(integer i=0;i<message.len();i=i+1)begin
       c=front_cell(row*106+i);
       ck(c[7:0]===message[i]&&c===dut.ram_inst.ram[10000+row*106+i],"native BASIC exact published glyph");
     end
   end
 endtask
 integer prev,writes_before,basic_row;
 reg [15:0] dir_before[0:2303];
 initial begin
   $readmemh("app-rom.hex",rom);$readmemh("app-disk.hex",disk);if(GUI_TEST)$readmemh("app-gui.hex",gfx_expected);else $readmemh("app-cells.hex",expected);
   if(GUI_TEST)for(integer i=0;i<SPAN;i=i+1)begin gfx_a[i]=16'hdead;gfx_b[i]=16'hdead;end
   for(integer i=0;i<128;i=i+1)cursor_tile[i]=16'hdead;
   for(integer i=0;i<8192;i=i+1)reset_words[i]=16'hf00d;
   for(integer i=0;i<APP_SIZE;i=i+1)app_words[i]=16'hdead;
   for(integer i=0;i<16384;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
   repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
   wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();ck(dut.hack_plus&&dut.hps_cpu_halt,"loader halt");
   for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
   host_write(0,6);wait(dut.ram_inst.ram[155]===1);published();
   ck(dut.ram_inst.ram[16]===16'h1601,"actual guest boot");
   phase=1;host_write(20,32'h12345678);host_write(22,0);
   prev=dut.ram_inst.ram[187];command("MOUNT");feed(0,0);feed(1,0);shell_done(6,prev);
   ck(dut.ram_inst.ram[189]===1,"mounted");
   $display("native app shell mounted");$fflush();
   if(NATIVE_BASIC_TEST)begin
     for(integer i=0;i<2304;i=i+1)dir_before[i]=dut.ram_inst.ram[6912+i];
     prev=dut.ram_inst.ram[187];basic_row=dut.ram_inst.ram[13605];writes_before=app_writes;
     command("BASIC COUNT.BAS");feed(1,0);
     for(integer i=0;i<SOURCE_N;i=i+1)feed(SOURCE_LBA+i,0);
     shell_done(73,prev);
     ck(dut.ram_inst.ram[9990]===1&&dut.ram_inst.ram[9991]===42&&dut.ram_inst.ram[9992]===4&&dut.ram_inst.ram[9993]===0,"native BASIC result publication");
     transcript_line(basic_row+1,"0");transcript_line(basic_row+2,"1");transcript_line(basic_row+3,"2");
     transcript_line(basic_row+4,"-32768");transcript_line(basic_row+5,"BASIC OK 42");transcript_line(basic_row+6,"ATLAS> ");
     ck(app_writes==writes_before&&dut.ram_inst.ram[189]===1,"BASIC source no app bank or mount mutation");
     for(integer i=0;i<2304;i=i+1)ck(dut.ram_inst.ram[6912+i]===dir_before[i],"BASIC directory cache preserved");
     $display("native BASIC structured source and exact text passed, %0d checks",checks);$fflush();
     prev=dut.ram_inst.ram[187];basic_row=dut.ram_inst.ram[13605];command("BASIC BAD.BAS");feed(1,0);
     for(integer i=0;i<FAIL_N;i=i+1)feed(FAIL_LBA+i,0);
     shell_done(74,prev);
     ck(dut.ram_inst.ram[9990]===4&&dut.ram_inst.ram[9991]===0&&dut.ram_inst.ram[9992]===0&&dut.ram_inst.ram[9993]===2,"failed source output withheld");
     transcript_line(basic_row+1,"BASIC ERROR 4 LINE 2");transcript_line(basic_row+2,"ATLAS> ");
     ck(app_writes==writes_before,"failed source cannot touch app bank");
     for(integer i=0;i<2304;i=i+1)ck(dut.ram_inst.ram[6912+i]===dir_before[i],"failed BASIC directory cache preserved");
     prev=dut.ram_inst.ram[187];command("RUN LEGACY.ATX");feed(1,0);feed(LEGACY_LBA,0);
     shell_done(19,prev);ck(dut.ram_inst.ram[9218]===42&&app_writes==writes_before,"legacy result after BASIC");
   end
   if(GUI_TEST)begin
     prev=dut.ram_inst.ram[187];command("FONT ATLAS.FNT");feed(1,0);
     for(integer i=0;i<FONT_N;i=i+1)feed(FONT_LBA+i,0);
     shell_done(70,prev);
     ck(dut.ram_inst.ram[3000]===1&&dut.ram_inst.ram[3001]===0,"native AFN1 published");
     $display("native font resource loaded");$fflush();
     prev=dut.ram_inst.ram[187];command("RUNGUI COUNTER.ATX");feed(1,0);
     for(integer i=0;i<BASIC_N;i=i+1)feed(BASIC_LBA+i,0);
     gui_frame();backup_snapshot();
     pointer_event(40,45,0);pointer_event(40,45,1);pointer_event(40,45,0);
     gui_frame();ck(dut.ram_inst.ram[2803]===1,"real button action");
     app_exit(prev);
     ck(frame_count==FRAME_COUNT&&gui_writes>=2*SPAN&&gui_reads>0&&cursor_writes==128&&irq_accepts>0,"GUI scanout/cursor/IRQ exercised");
   end else if(NATIVE_BASIC_TEST)begin
     prev=dut.ram_inst.ram[187];command("RUN COUNTER.ATX");feed(1,0);
     for(integer i=0;i<BASIC_N;i=i+1)feed(BASIC_LBA+i,0);
     app_frame();backup_snapshot();app_exit(prev);
   end else begin
   prev=dut.ram_inst.ram[187];command("RUN EDIT.ATX");feed(1,0);
   for(integer i=0;i<EDIT_N;i=i+1)feed(EDIT_LBA+i,0);
   app_frame();backup_snapshot();
   key_event(65);app_frame();key_event(128);app_frame();key_event(66);app_frame();key_event(130);app_frame();
   app_exit(prev);
   prev=dut.ram_inst.ram[187];command("RUN COUNTER.ATX");feed(1,0);
   for(integer i=0;i<BASIC_N;i=i+1)feed(BASIC_LBA+i,0);
   app_frame();backup_snapshot();
   key_event(43);app_frame();key_event(45);app_frame();app_exit(prev);
   prev=dut.ram_inst.ram[187];writes_before=app_writes;command("RUN BAD.ATX");feed(1,0);
   for(integer i=0;i<BAD_N;i=i+1)feed(BAD_LBA+i,0);
   shell_done(68,prev);ck(app_writes==writes_before,"malformed app cannot modify banks");
   prev=dut.ram_inst.ram[187];command("RUN LEGACY.ATX");feed(1,0);feed(LEGACY_LBA,0);
   shell_done(19,prev);ck(dut.ram_inst.ram[9218]===42&&app_writes==writes_before,"legacy result and app banks unchanged");
   // Corrupt a real file sector, do not stage an executable.
   prev=dut.ram_inst.ram[187];command("RUN COUNTER.ATX");feed(1,0);
   for(integer i=0;i<BASIC_N;i=i+1)feed(BASIC_LBA+i,i==0);
   shell_done(13,prev);ck(dut.ram_inst.ram[189]===0&&app_writes==writes_before,"bad checksum rejected before launch");
   end
   if(NATIVE_BASIC_TEST)begin
     prev=dut.ram_inst.ram[187];writes_before=app_writes;command("BASIC COUNT.BAS");feed(1,0);
     for(integer i=0;i<SOURCE_N;i=i+1)feed(SOURCE_LBA+i,i==0);
     shell_done(13,prev);ck(dut.ram_inst.ram[189]===0&&app_writes==writes_before&&dut.ram_inst.ram[9990]===0&&dut.ram_inst.ram[9992]===0,"bad checksum rejected before BASIC");
   end
   ck(frame_count==FRAME_COUNT&&irq_accepts>0&&app_reads>0&&app_writes>0,"full app fixture covered");
   @(negedge clk);quiesce_request=1;wait(quiescent);#1;ck(!enabled,"protected revoke");
   $display("PASS actual AtlasOS native app shell profile GUI=%d %0d checks, %0d frames %0d cell checks, %0d restore checks, %0d sectors, %0d app reads %0d app writes, %0d timer IRQs %0d retire, %0d commits",GUI_TEST,checks,frame_count,app_cells,restore_checks,sector_count,app_reads,app_writes,irq_accepts,retired,text_commits);
   $finish;
 end
 initial begin #1200000000;$fatal(1,"native app shell timeout phase=%d frame=%d sector=%d",phase,frame_count,sector_count);end
endmodule
