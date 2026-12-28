`timescale 1ns/1ps
// Actual native guest FILL + PRESENT, guarded native DDR fixture.
// Preinitialised A and B surfaces are distinct colors; the guest edits
// B while A is displayed, then commits through the actual frame mailbox
// and native VBlank controller. No physical memory or display claim.
module tb_atlas_native_graphics_present #(parameter ROM_WORDS=1000,FONT_FILE="atlas_native12x21.hex");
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
 wire hs,vs,de;wire [23:0] rgb;
 atlas_hps_ddr_guard guard(.*);
 atlas16_top #(.USE_HPS_DDR(1),.HPS_BOOT_HALT(1),.NATIVE_720P(1),.NATIVE_FONT_FILE(FONT_FILE))
  dut(.CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pix),.CLOCK_720P_LOCKED(1'b1),
    .KEY(key),.SW(sw),.HDMI_TX_CLK(),.HDMI_TX_HS(hs),.HDMI_TX_VS(vs),.HDMI_TX_DE(de),.HDMI_TX_D(rgb),
    .GPIO_0_AUDIO(),.GPIO_1_UART_TX(),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
    .SDRAM_A(),.SDRAM_DQ(),.SDRAM_BA(),.SDRAM_CAS_N(),.SDRAM_RAS_N(),.SDRAM_WE_N(),.SDRAM_CS_N(),.SDRAM_CKE(),.SDRAM_CLK(),.SDRAM_DQM(),
    .HPS_LW_ADDR(ha),.HPS_LW_WDATA(hd),.HPS_LW_WRITE(hw),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(hr),
    .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),
    .HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),
    .HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),
    .HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready));
 localparam SPAN=204960,A_BASE=32'h40000,B_BASE=32'h80000;
 reg [15:0] rom[0:ROM_WORDS-1],bmodel[0:SPAN-1];
 reg changed[0:SPAN-1];
 integer checks=0,reads=0,writes=0,video_beats=0,vblanks=0,phase=0,read_a=0,read_b=0,read_reset=0;
 integer relative,word_index,wa,lane,enabled_count,row,pair;
 reg [15:0] expected;
 function automatic [15:0] lookup(input integer address);
   integer off;
   begin
    if(address>=A_BASE&&address<A_BASE+SPAN)lookup=16'h1c1c;
    else if(address>=B_BASE&&address<B_BASE+SPAN)begin off=address-B_BASE;lookup=(changed[off]===1'b1) ? bmodel[off] : 16'h0303;end
    else lookup=16'hffff;
   end
 endfunction
 task ck(input logic yes,input string msg);
  if(yes!==1'b1)$fatal(1,"%s phase=%0d PC=%h time=%t",msg,phase,dut.cpu_pc,$time);else checks=checks+1;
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
   if(pending)begin if(delay_count==0)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
    else delay_count<=delay_count-1;end
   if((av_read||av_write)&&!av_waitrequest)begin
    ck(guard.pending&&av_burstcount==1&&av_address>=27'h0400000&&av_address<27'h0800000,"protected native line");
    relative=(av_address-27'h0400000)*16;
    if(av_read)begin
     ck(!pending&&!av_write&&av_byteenable==32'hffffffff,"native full line read");
     if(relative<SPAN)begin read_reset<=read_reset+1;ck(phase<=1,"reset reader retired before A completion");end
     else if(relative>=A_BASE&&relative<A_BASE+SPAN)begin read_a<=read_a+1;ck(phase<=3,"old A reader retired before B completion");end
     else if(relative>=B_BASE&&relative<B_BASE+SPAN)begin read_b<=read_b+1;ck(phase>=2,"B read only while preparing/displaying B");end
     else $fatal(1,"unexpected display/read address %h",relative);
     for(integer j=0;j<16;j=j+1)pending_data[j*16+:16]=lookup(relative+j);
     pending<=1;delay_count<=cycle%5;reads<=reads+1;
    end else begin
     ck(phase==2&&relative>=B_BASE&&relative<B_BASE+SPAN,"only back B while A visible");
     enabled_count=0;lane=-1;
     for(integer j=0;j<16;j=j+1)if(av_byteenable[j*2+:2]==3)begin enabled_count=enabled_count+1;lane=j;end else ck(av_byteenable[j*2+:2]==0,"native paired byte enables");
     ck(enabled_count==1,"one native word write");
     wa=relative+lane;word_index=wa-B_BASE;row=word_index/427;pair=(word_index%427)*2;
     ck(row>=100&&row<104&&pair<108&&pair+1>=101,"clipped back rectangle word");
     ck(changed[word_index]!==1'b1,"unique back word");
     expected={(pair>=101&&pair<108)?8'he0:8'h03,(pair+1>=101&&pair+1<108)?8'he0:8'h03};
     ck(av_writedata[lane*16+:16]===expected,"actual native red patch and untouched blue neighbor");
     changed[word_index]<=1;bmodel[word_index]<=av_writedata[lane*16+:16];writes<=writes+1;
    end
   end
  end
  if(!dut.rst)begin
   ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected,"no protocol/CPU fault");
   if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin ck(!dut.video_mem_rsp_error,"actual video response");video_beats<=video_beats+1;end
   if(dut.vblank_irq)vblanks<=vblanks+1;
  end
 end
 task command(input integer op,input integer tgt,input integer token);
  begin
   @(negedge clk);ck(dut.ram_inst.ram[13755]===0,"guest idle before fixture argument staging");
   dut.ram_inst.ram[13721]=16'(tgt);dut.ram_inst.ram[13744]=16'(token);dut.ram_inst.ram[13760]=0;
   dut.ram_inst.ram[13755]=16'(op);
   wait(dut.ram_inst.ram[13760]===16'h1);#1;
  end
 endtask
 task actual_pixel(input integer x,input integer y,input [23:0] expected_rgb);
   begin wait(dut.native_display.path.hcount==x+3&&dut.native_display.path.vcount==y);#0.001;
    ck(de&&rgb===expected_rgb&&!dut.vga_scanout_underflow,"real selected native graphics pixel");
   end
 endtask
 integer start_vb,old_reads;
 initial begin
  $readmemh("present.hex",rom);
  repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
  wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();
  ck(dut.hack_plus&&dut.hps_cpu_halt,"native boot halt");
  for(integer i=0;i<ROM_WORDS;i=i+1)load_word(15'(i),rom[i]);
  @(negedge clk);dut.ram_inst.ram[13755]=0;dut.ram_inst.ram[13760]=0;dut.ram_inst.ram[13722]=2;
  host_write(0,6);repeat(10)tick();
  phase=1;start_vb=vblanks;command(2,0,1);
  ck(dut.ram_inst.ram[13746]===0&&dut.ram_inst.ram[13722]===0&&dut.ram_inst.ram[13744]===0,"first present acknowledged/front tracked");
  ck(vblanks-start_vb>=2&&dut.native_display.path.active_mode&&dut.vga_active_base===26'h40000,
     "actual VBlank retirement and native graphics selection");
  phase=2;old_reads=read_reset;actual_pixel(100,100,24'h00ff00);
  ck(read_reset==old_reads&&read_a>0,"old reset reader retired");
  $display("native present A PASS, vblanks=%0d guarded A reads=%0d",vblanks,read_a);
  // Invalid use of the front surface must neither write nor commit.
  @(negedge clk);dut.ram_inst.ram[13700]=101;dut.ram_inst.ram[13701]=100;
  dut.ram_inst.ram[13702]=7;dut.ram_inst.ram[13703]=4;dut.ram_inst.ram[13704]=8'he0;
  command(1,0,0);ck(dut.ram_inst.ram[13723]===2&&writes==0,"front draw rejected");
  command(2,0,1);ck(dut.ram_inst.ram[13746]===1&&dut.vga_active_base===26'h40000,"front present rejected");
  // B remains a complete initialized blue frame. Draw odd x patch.
  command(1,1,0);ck(dut.ram_inst.ram[13723]===0&&writes==16&&dut.vga_active_base===26'h40000,
       "actual back B paint completed while A remains selected");
  ck({1'b0,dut.bank_window.write_protect,dut.bank_window.bank_index}===16'h400b,"bank restore");
  // Patch pixel x=102,y=100 -> physical x=154,y=150; front is still green.
  actual_pixel(154,150,24'h00ff00);
  phase=3;start_vb=vblanks;command(2,1,1);
  ck(dut.ram_inst.ram[13746]===0&&dut.ram_inst.ram[13722]===1&&dut.ram_inst.ram[13744]===0&&vblanks-start_vb>=2,
     "second present acknowledged and old front retired");
  ck(dut.native_display.path.active_mode&&dut.vga_active_base===26'h80000,"new actual B surface");
  phase=4;old_reads=read_a;
  // Earlier sample out of the painted rectangle is blue.
  actual_pixel(100,100,24'h0000ff);
  actual_pixel(154,150,24'hff0000);
  wait(dut.vga_frame_start);#1;ck(read_a==old_reads&&read_b>0,"A retired throughout following active frame");
  @(negedge clk);quiesce_request=1;wait(quiescent);#1;
  ck(!enabled,"protected revoke");
  $display("PASS native real guest FILL/PRESENT %0d checks, %0d native reads (reset=%0d A=%0d B=%0d), %0d patch writes, %0d video words, %0d VBlanks",
          checks,reads,read_reset,read_a,read_b,writes,video_beats,vblanks);$finish;
 end
 initial begin #250000000;$fatal(1,"native present timeout phase %0d",phase);end
endmodule
