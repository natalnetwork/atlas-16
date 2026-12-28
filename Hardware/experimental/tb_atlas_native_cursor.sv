`timescale 1ns/1ps
// Actual opt-in AtlasOS desktop command, keyboard guard and Escape-to-text.
module tb_atlas_native_cursor #(parameter ROM_WORDS=1700,FONT_FILE="atlas_native12x21.hex");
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
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),.NATIVE_FONT_FILE(FONT_FILE))
  dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(1'b1),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
    .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));


 localparam CURSOR_BASE=32'hc0000;
 reg [15:0] rom[0:ROM_WORDS-1],tile[0:127],expect_tile[0:127];
 integer checks=0,reads=0,writes=0,tile_reads=0,sprite_beats=0,relative,lane;
 task ck(input logic yes,input string msg);
  if(yes!==1'b1)$fatal(1,"%s PC=%h time=%t",msg,dut.cpu_pc,$time);else checks=checks+1;
 endtask
 task tick;@(posedge clk);#1;endtask
 task host_write(input[4:0] addr,input[31:0] data);begin @(negedge clk);ha=addr;hd=data;hw=1;tick();@(negedge clk);hw=0;end endtask
 task load_word(input[14:0] addr,input[15:0] data);begin host_write(2,addr);host_write(3,data);host_write(0,2);repeat(2)tick();end endtask
 always @(posedge clk)begin
  cycle<=cycle+1;av_readdatavalid<=0;
  if(port_rst)pending<=0;
  else begin
   if(pending)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
   if((av_read||av_write)&&!av_waitrequest)begin
    ck(guard.pending&&av_burstcount==1&&av_address>=27'h0400000&&av_address<27'h0800000,"guarded line");
    relative=(av_address-27'h0400000)*16;
    if(av_read)begin
      ck(!pending&&!av_write&&av_byteenable==32'hffffffff,"aligned read");
      if(relative>=CURSOR_BASE&&relative<CURSOR_BASE+128)tile_reads<=tile_reads+1;
      else ck(relative<204960,"only background or cursor tile read");
      for(integer j=0;j<16;j=j+1)
        pending_data[j*16+:16]=(relative>=CURSOR_BASE&&relative<CURSOR_BASE+128)?tile[relative-CURSOR_BASE+j]:16'h1c1c;
      pending<=1;reads<=reads+1;
    end else begin
      ck(relative>=CURSOR_BASE&&relative<CURSOR_BASE+128&&$countones(av_byteenable)==2,"cursor writes no framebuffer");
      lane=-1;for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)lane=j;
      ck(lane>=0&&relative-CURSOR_BASE+lane==writes&&av_writedata[lane*16+:16]===expect_tile[writes],"exact tile word");
      tile[relative-CURSOR_BASE+lane]<=av_writedata[lane*16+:16];writes<=writes+1;
    end
   end
  end
  if(!dut.rst)begin
   ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected,"no memory protocol fault");
   if(dut.sprite_mem_rsp_valid&&dut.sprite_mem_rsp_ready)begin ck(!dut.sprite_mem_rsp_error,"sprite reply");sprite_beats<=sprite_beats+1;end
  end
 end
 function automatic [23:0] rgb332(input [7:0] c);
   rgb332={{c[7:5],c[7:5],c[7:6]},{c[4:2],c[4:2],c[4:3]},{4{c[1:0]}}};
 endfunction
 // Actual physical raster coordinates where logical (x,y) occurs.
 task pixel_check(input integer sx,sy,input[7:0] colour);
  integer px,py;
  begin
    px=(sx*640+426)/427;py=(sy*3+1)/2;
    // Scanout plus shared selector has three registered pixel stages.
    wait(dut.native_display.path.hcount==px+3&&dut.native_display.path.vcount==py);
    #0.001; if(!(de&&rgb===rgb332(colour)&&!dut.vga_scanout_underflow))
      $display("cursor pixel logical=%0d,%0d h=%0d v=%0d got=%h expected=%h de=%b underflow=%b",sx,sy,px+3,py,rgb,rgb332(colour),de,dut.vga_scanout_underflow);
    ck(de&&rgb===rgb332(colour)&&!dut.vga_scanout_underflow,"actual cursor/scaler pixel");
  end
 endtask
 initial begin
  $readmemh("cursor.hex",rom);$readmemh("cursor-tile.hex",expect_tile);
  for(integer i=0;i<128;i=i+1)tile[i]=16'hdead;
  repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
  wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();
  for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
  host_write(0,6);wait(dut.ram_inst.ram[14088]===1&&dut.ram_inst.ram[14091]===1);
  ck(writes==128&&dut.spr_inst.xs[9:0]==60&&dut.spr_inst.ys[8:0]==40,"actual guest cursor prepared");
  wait(dut.native_display.path.active_mode&&dut.spr_inst.cache_present[0]&&dut.spr_inst.cache_x[9:0]==60&&dut.spr_inst.cache_y[8:0]==40);
  pixel_check(60,40,8'h00);pixel_check(61,40,8'h1c);pixel_check(61,42,8'hff);
  host_write(5,65);
  wait(dut.spr_inst.cache_present[0]&&dut.spr_inst.cache_x[9:0]==80&&dut.spr_inst.cache_y[8:0]==55);
  pixel_check(60,40,8'h1c);pixel_check(80,55,8'h00);pixel_check(81,55,8'h1c);
  host_write(5,66);
  wait(!dut.spr_inst.cache_present[0]&&dut.ram_inst.ram[14091]===0);
  pixel_check(80,55,8'h1c);
  ck(writes==128&&tile_reads>=16&&sprite_beats>=256&&!dut.sprite_sys_fault&&!dut.sprite_deadline_miss,"two fetched positions, hidden; tile unchanged");
  @(negedge clk);quiesce_request=1;wait(quiescent);#1;ck(!enabled,"guard revoke");
  $display("PASS actual native cursor %0d checks, %0d tile writes, %0d reads, %0d tile line reads, %0d sprite beats",checks,writes,reads,tile_reads,sprite_beats);$finish;
 end
 initial begin #80000000;$fatal(1,"cursor timeout writes=%0d sprite=%0d",writes,sprite_beats);end
endmodule
