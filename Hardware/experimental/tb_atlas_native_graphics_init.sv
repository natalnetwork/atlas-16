`timescale 1ns/1ps
// Actual native guarded video state survives CPU-only HPS ROM replacement.
module tb_atlas_native_graphics_init #(parameter PRESENT_WORDS=1000,INIT_WORDS=1000,FONT_FILE="atlas_native12x21.hex");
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

 localparam SPAN=204960,A_BASE=32'h40000;
 reg [15:0] initial_rom[0:PRESENT_WORDS-1],init_rom[0:INIT_WORDS-1];
 integer checks=0,reads=0,video_beats=0,vblanks=0,phase=0,read_a=0,read_reset=0,relative;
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
     if(pending)begin av_readdata<=pending_data;av_readdatavalid<=1;pending<=0;end
     if((av_read||av_write)&&!av_waitrequest)begin
       ck(guard.pending&&av_burstcount==1&&av_address>=27'h0400000&&av_address<27'h0800000,"protected native DDR");
       ck(av_read&&!av_write&&!pending&&av_byteenable==32'hffffffff,"init and present never write DDR");
       relative=(av_address-27'h0400000)*16;
       if(relative<SPAN)begin
         read_reset<=read_reset+1;pending_data<={16{16'h0303}};
         ck(phase!=2,"reset reader retired before halt and reload");
       end else if(relative>=A_BASE&&relative<A_BASE+SPAN)begin
         read_a<=read_a+1;pending_data<={16{16'h1c1c}};
         ck(phase>=1&&phase<=3,"A not read after native init return");
       end else $fatal(1,"unexpected address %h",relative);
       pending<=1;reads<=reads+1;
     end
   end
   if(!dut.rst)begin
     ck(!dut.memory_protocol_fault&&!dut.bank_fault&&!config_rejected,"no core fault");
     if(dut.video_mem_rsp_valid&&dut.video_mem_rsp_ready)begin
       ck(!dut.video_mem_rsp_error,"actual video response");video_beats<=video_beats+1;
     end
     if(dut.vblank_irq)vblanks<=vblanks+1;
   end
 end
 integer start_vb,old_a;
 initial begin
   $readmemh("present.hex",initial_rom);$readmemh("init.hex",init_rom);
   repeat(4)tick();@(negedge clk);port_rst=0;enable_request=1;tick();@(negedge clk);enable_request=0;
   wait(enabled);@(negedge clk);key[0]=1;repeat(10)tick();
   ck(dut.hack_plus&&dut.hps_cpu_halt,"initial loader halt");
   for(integer i=0;i<PRESENT_WORDS;i=i+1)load_word(15'(i),initial_rom[i]);
   @(negedge clk);dut.ram_inst.ram[13760]=0;
   phase=1;host_write(0,6);wait(dut.ram_inst.ram[13760]===1);#1;
   ck(dut.ram_inst.ram[13746]===0&&dut.ram_inst.ram[13722]===0&&dut.native_display.path.active_mode&&dut.vga_active_base===26'h40000,"actual A visible before CPU reload");
   phase=2;host_write(0,4);repeat(4)tick();ck(dut.hps_cpu_halt,"CPU halted for ROM reload");
   for(integer i=0;i<INIT_WORDS;i=i+1)load_word(15'(i),init_rom[i]);
   // No board or pixel reset, no planting CPU ownership state.
   ck(dut.native_display.path.active_mode&&dut.vga_active_base===26'h40000,"old graphics still active during ROM reload");
   ck(dut.ram_inst.ram[13722]===0,"old front RAM persists after CPU halt");
   $display("native init: old A remained live through CPU-only ROM reload");$fflush();
   phase=3;start_vb=vblanks;host_write(0,6);
   // New ROM writes zero notification before calling initialization.
   wait(dut.ram_inst.ram[13760]===0);wait(dut.ram_inst.ram[13760]===2);#1;
   ck(dut.ram_inst.ram[13746]===0&&dut.ram_inst.ram[13722]===2&&dut.ram_inst.ram[13744]===0&&dut.ram_inst.ram[13747]===0,"init establishes actual ownership");
   ck(!dut.native_display.path.active_mode&&dut.vga_active_base===26'h0&&vblanks-start_vb>=2,"native text and reset-base acknowledged");
   $display("native init: text and reset base confirmed, VBlanks=%0d",vblanks-start_vb);$fflush();
   phase=4;old_a=read_a;wait(dut.vga_frame_start);wait(!dut.vga_frame_start);#1;
   ck(read_a==old_a&&read_a>0&&read_reset>0,"old A read stream ceased after init");
   @(negedge clk);quiesce_request=1;wait(quiescent);#1;ck(!enabled,"protected revoke");
   $display("PASS native warm ROM reload ownership %0d checks, %0d DDR reads (A=%0d reset=%0d), %0d video word responses, %0d VBlanks; zero external writes",checks,reads,read_a,read_reset,video_beats,vblanks);
   $finish;
 end
 initial begin #250000000;$fatal(1,"native ownership init timeout phase %0d",phase);end
endmodule
