`timescale 1ns/1ps
// Exact banked guest, native 720p display and guarded synthetic DDR, read-only host sector task.
module tb_atlas_overlay_guest #(parameter ROM_WORDS=49152,FONT_FILE="atlas_native12x21.hex",SECTOR_COUNT=112,DIR_SECTORS=3,ARRAY_DIR=1,ARRAY_LBA=8,ARRERR_DIR=1,ARRERR_LBA=9,STRING_DIR=3,STRING_LBA=105,STRERR_DIR=3,STRERR_LBA=104,FONT_DIR=1,FONT_LBA=10,FONT_N=8);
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
 logic overlay_hold=1;logic [4:0] overlay_cmd=0;
 logic [15:0] overlay_addr=0,overlay_data=0;
 wire overlay_ready,overlay_blocked,overlay_active,verify_pending,loader_fault,selector_fault,irq_fault,trap;
 wire [15:0] written,verified;wire [2:0] pages;wire [1:0] selected;
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),.NATIVE_FONT_FILE(FONT_FILE),.INSTRUCTION_OVERLAY(1))
  dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(1'b1),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
    .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready),
    .OVERLAY_HOST_HOLD(overlay_hold),.OVERLAY_LOAD_CMD(overlay_cmd),.OVERLAY_LOAD_PAGES(3'd3),.OVERLAY_LOAD_ADDR(overlay_addr),.OVERLAY_LOAD_DATA(overlay_data),
    .OVERLAY_IMAGE_READY(overlay_ready),.OVERLAY_CPU_BLOCKED(overlay_blocked),.OVERLAY_LOAD_ACTIVE(overlay_active),.OVERLAY_VERIFY_PENDING(verify_pending),.OVERLAY_LOADER_FAULT(loader_fault),
    .OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),.OVERLAY_PUBLISHED_PAGES(pages),.OVERLAY_SELECTED_PAGE(selected),.OVERLAY_SELECTOR_FAULT(selector_fault),.OVERLAY_IRQ_FAULT(irq_fault),.OVERLAY_TRAP(trap));


 localparam MODEL_WORDS=917504; // exclusive synthetic low memory, through font banks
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
         else begin
           ck(phase==1&&(relative+lane)>=213*4096&&(relative+lane)<215*4096,"only font banks assigned in this fixture");
           font_writes<=font_writes+1;
         end
         model[relative+lane]<=av_writedata[lane*16+:16];writes<=writes+1;
       end
     end
   end
   if(overlay_blocked)ck(!dut.cpu_retire&&!dut.cpu_mem_write,"held CPU");
   if(dut.cpu_retire)begin
     retired<=retired+1;
     ck(overlay_ready&&!loader_fault&&!trap&&!selector_fault&&!irq_fault,"valid published overlay");
     ck(dut.cpu_instruction===rom[dut.cpu_pc+(dut.cpu_pc>=24576?8192*selected:0)],"exact linked synchronous fetch");
     if(dut.cpu_mem_write&&dut.cpu_mem_addr==16'h64a0)begin ck(!dut.per_write&&!dut.bank_owned,"selector isolated");bank_entries<=bank_entries+1;end
     if(dut.cpu_irq_accept)begin ck(dut.irq_source==2&&dut.irq_vector<24576,"native common timer IRQ");irq_accepts<=irq_accepts+1;end
     ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected&&!dut.native_display.path.reject,"no protocol/core faults");
     if(dut.per_write&&dut.sel_storage)
       ck(!(dut.cpu_mem_addr==16'h6480&&(dut.cpu_mem_out==1||dut.cpu_mem_out==3))&&dut.cpu_mem_addr!=16'h6485,"read-only sector command");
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
 reg[1023:0] romfile,diskfile;
 initial begin
    if(!$value$plusargs("ROM=%s",romfile)||!$value$plusargs("DISK=%s",diskfile))$fatal;
    $readmemh(romfile,rom);$readmemh(diskfile,disk);
    for(integer i=0;i<MODEL_WORDS;i=i+1)model[i]=16'hf00d;
    for(integer i=0;i<16384;i=i+1)dut.ram_inst.ram[i]=16'hf00d;
    repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
    wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();ck(dut.hack_plus&&dut.hps_cpu_halt&&overlay_blocked,"loader halt");
    loader(1,0,0);
    for(integer i=0;i<ROM_WORDS;i=i+1)begin loader(2,i,rom[i]);ck(written==i+1&&!overlay_ready,"stage exact SDK");end
    for(integer i=0;i<ROM_WORDS;i=i+1)begin loader(4,i,rom[i]);ck(verify_pending&&!overlay_ready,"verify issue");loader(0,0,0);ck(verified==i+1&&!overlay_ready,"verify exact SDK");end
    loader(8,0,0);ck(overlay_ready&&overlay_blocked&&pages==3,"publish exact SDK while held");
    loader(0,0,0);@(negedge clk);overlay_hold=0;host_write(0,6);
    wait(dut.ram_inst.ram[155]===1);published();ck(dut.ram_inst.ram[16]===16'h1601&&dut.ram_inst.ram[189]===0,"actual SDK boot, no unsolicited automount");
    find_text("ATLAS16");$display("banked SDK guest ready");$fflush();
    phase=1;host_write(20,32'h12345678);host_write(22,0);
    prev=dut.ram_inst.ram[187];command("MOUNT");feed(0,0);for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);shell_done(6,prev);
    ck(dut.ram_inst.ram[189]===1,"native mounted full SDK image");
    for(integer i=0;i<2304;i=i+1)dir_saved[i]=dut.ram_inst.ram[6912+i];
    prev=dut.ram_inst.ram[187];command("FONT ATLAS.FNT");for(integer i=1;i<=DIR_SECTORS;i=i+1)feed(i,0);for(integer i=0;i<FONT_N;i=i+1)feed(FONT_LBA+i,0);shell_done(70,prev);
    ck(dut.ram_inst.ram[3000]===1&&font_writes==2003,"font validated");
    for(integer i=0;i<2003;i=i+1)ck(model[(213+dut.ram_inst.ram[3001])*4096+i]===disk[FONT_LBA*256+i],"exact independent font bytes");
    phase=2;
    basic("ARRAY.BAS",ARRAY_DIR,ARRAY_LBA,1,55,9,0);
    find_text("Squares:");find_text("25");find_text("Sum:");find_text("BASIC OK 55");
    basic("STRINGS.BAS",STRING_DIR,STRING_LBA,1,7,4,0);
    find_text("Hello World");find_text("Atlas16");find_text("11");find_text("BASIC OK 7");
    basic("ARRERR.BAS",ARRERR_DIR,ARRERR_LBA,10,0,0,3);find_text("BASIC ERROR 10 LINE 3");
    basic("STRERR.BAS",STRERR_DIR,STRERR_LBA,4,0,0,3);find_text("BASIC ERROR 4 LINE 3");absent_text("First");
    prev=dut.ram_inst.ram[187];command("PUT @EXIT");shell_done(62,prev);
    prev=dut.ram_inst.ram[187];command("PUT 0;JMP");shell_done(56,prev);
    prev=dut.ram_inst.ram[187];command("LABEL EXIT");shell_done(63,prev);
    ck(dut.ram_inst.ram[14200]===2&&dut.ram_inst.ram[14201]===16'hea87,"native third page monitor fixup");
    ck(bank_entries>10&&irq_accepts>0,"bank and IRQ exercised");
    @(negedge clk);overlay_hold=1;quiesce_request=1;wait(quiescent);#1;ck(!enabled&&overlay_blocked,"drained protected synthetic DDR");
    $display("PASS exact SDK0.13 on actual logical native top %0d checks, %0d retires, %0d bank switches, %0d IRQs, %0d sectors, %0d DDR reads/%0d writes",checks,retired,bank_entries,irq_accepts,sector_count,reads,writes);$finish;
 end
 initial begin #1800000000;$fatal(1,"banked guest timeout PC=%h state=%d sector=%d phase=%d",dut.cpu_pc,dut.ram_inst.ram[155],sector_count,phase);end
endmodule
