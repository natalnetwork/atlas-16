`timescale 1ns/1ps
// Source-only diagnostic of exact eight-page OS boot. Direct overlay
// loading (not the ATB2 authority protocol) isolates CPU boot from loader.
// No physical memory or HPS access; DDR peer is independent test fixture.
module tb_atlas_hid_pinned_boot #(parameter DDR=0,CLI=0,TRACE_HISTORY=1,parameter FONT_FILE="atlas_native12x21.hex");
 reg clk=0,pixel=0;always #11.111 clk=~clk;always #6.734 if(!board_key[0]||!hold)pixel=~pixel;
 reg [1:0] board_key=2'b10;reg [3:0] sw=1;
 reg hold=1,trust=0;reg [4:0] load_cmd=0;reg [16:0] load_addr=0;reg [15:0] load_data=0;wire ready,blocked,active,verify_pending,loader_fault;wire [16:0] written,verified;wire [3:0] pages;
 reg permit=0;reg [4:0] address=0;reg [31:0] wdata=0;reg accept=0,write_en=0,read_en=0;wire [31:0] rdata;
 // Test-only immutable AtlasFS fixture on the real sector HPS MMIO port.
 reg [4:0] sector_addr=0;reg [31:0] sector_data=0;reg sector_write=0,sector_start=0;wire [31:0] sector_rdata;
 localparam integer TEST_DISK_SECTORS=(CLI==6)?15:27;
 integer sector_requests=0,sector_words=0;reg [TEST_DISK_SECTORS-1:0] sector_seen=0;
 wire [15:0] key;wire [31:0] mouse_packed;wire [13:0] mouse_sequence;wire mouse_valid;
 atlas_hid_mmio hid(.clk(clk),.rst(!board_key[0]),.permit(permit),.accept(accept),.read_en(read_en),.write_en(write_en),.address(address),.byteenable(4'hf),.wdata(wdata),.rdata(rdata),.key(key),.mouse_packed(mouse_packed),.mouse_sequence(mouse_sequence),.mouse_valid(mouse_valid));
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
 wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 reg port_rst=1,enable_request=0;
 wire enabled,quiescent,config_rejected,port_reset_active;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
 wire [255:0] av_writedata,av_readdata;wire [31:0] av_byteenable;
 wire av_waitrequest,av_readdatavalid;
 generate if(DDR)begin:ddr
  atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(1'b1),.cfg_verified(1'b1),.enable_request(enable_request),.quiesce_request(1'b0),.cfg_base_line(27'h0400000),.*);
  atlas_test_ddr_peer peer(.clk(clk),.rst(port_rst),.*);
 end else begin:no_ddr
  assign enabled=0;assign quiescent=1;assign config_rejected=0;assign port_reset_active=0;
  assign req_ready=0;assign rsp_valid=0;assign rsp_error=0;assign rsp_last=0;assign rsp_data=0;
 end endgenerate
 atlas16_top #(.USE_HPS_DDR(DDR),.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.FILE_DOCUMENT_CANDIDATE(1),.FILE_SERVICE_CANDIDATE(1),.FILE_DOCUMENT_SECTOR_STORE(1),.TYPED_HID(1),.NATIVE_720P(1),.NATIVE_POINTER_MMIO(1),.NATIVE_CURSOR_MMIO(1),.SYSTEM_CLOCK_HZ(45000000),.NATIVE_FONT_FILE(FONT_FILE)) dut(
  .CLOCK_50(clk),.CLOCK_27(1'b0),.CLOCK_27_LOCKED(1'b0),.CLOCK_720P(pixel),.CLOCK_720P_LOCKED(1'b1),
  .KEY(board_key),.SW(sw),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),
  .HPS_LW_ADDR(sector_addr),.HPS_LW_WDATA(sector_data),.HPS_LW_WRITE(sector_write),.HPS_LW_READ(1'b0),.HPS_LW_RDATA(sector_rdata),
  .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),.HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),.HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),.HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready),
  .OVERLAY_HOST_HOLD(hold),.OVERLAY_LOAD_CMD(load_cmd),.OVERLAY_LOAD_PAGES(4'd8),.OVERLAY_LOAD_ADDR(load_addr),.OVERLAY_LOAD_DATA(load_data),.OVERLAY_IMAGE_READY(ready),.OVERLAY_CPU_BLOCKED(blocked),.OVERLAY_LOAD_ACTIVE(active),.OVERLAY_VERIFY_PENDING(verify_pending),.OVERLAY_LOADER_FAULT(loader_fault),.OVERLAY_WRITTEN_WORDS(written),.OVERLAY_VERIFIED_WORDS(verified),.OVERLAY_PUBLISHED_PAGES(pages),.FILE_ROM_TRUSTED(trust),.FILE_H_CLK(clk),.FILE_H_ACCESS(1'b0),.FILE_OWNER_ENABLED(1'b0),.FILE_DOC_CODE_PROTECTED(trust),.HID_KEY(key),.HID_MOUSE_PACKED(mouse_packed),.HID_MOUSE_SEQUENCE(mouse_sequence),.HID_MOUSE_VALID(mouse_valid));
 integer retired=0,key_reads=0,bank_errors=0,bank_requests=0,bank_writes=0,ddr_writes=0,blit_writes=0,checks=0;
 integer text_mode_writes=0;
 reg [25:0] last_bank_address=0;reg last_bank_write=0;
 // Last retired instructions, inputs and IRQ/overlay state. A four-state
 // simulation must fail immediately at unknown PC, not print millions
 // of peripheral warnings or silently accept unknown execution.
 reg [14:0] trace_pc[0:127];reg [15:0] trace_i[0:127],trace_a[0:127],trace_d[0:127],trace_m[0:127],trace_out[0:127];
 reg [3:0] trace_page[0:127];reg trace_irq[0:127],trace_wr[0:127];
 always @(posedge clk)if(!hold&&!dut.rst)begin
   if($isunknown(dut.cpu_pc))begin
     if(TRACE_HISTORY)for(integer n=0;n<128;n++)begin integer j;j=(retired+n)&127;
      $display("TRACE retire=%0d page=%0d pc=%h i=%h A=%h D=%h M=%h out=%h wr=%b irq=%b",retired-128+n,trace_page[j],trace_pc[j],trace_i[j],trace_a[j],trace_d[j],trace_m[j],trace_out[j],trace_wr[j],trace_irq[j]);end
     $fatal(1,"unknown native PC after %0d retirees",retired);
   end
   if(TRACE_HISTORY&&dut.cpu_retire)begin integer j;j=retired&127;trace_pc[j]=dut.cpu_pc;trace_i[j]=dut.cpu_instruction;trace_a[j]=dut.cpu_inst.reg_a;trace_d[j]=dut.cpu_inst.reg_d;trace_m[j]=dut.cpu_mem_in;trace_out[j]=dut.cpu_mem_out;trace_page[j]=dut.OVERLAY_SELECTED_PAGE;trace_irq[j]=dut.cpu_irq_accept;trace_wr[j]=dut.cpu_mem_write;end
 end

 task tick;@(posedge clk);#1;endtask
 task ck(input logic good,input string msg);if(good!==1)$fatal(1,"%s PC=%h addr=%h inst=%h retire=%0d bank_fault=%b bank_hold=%b file_hold=%b cpu_reset=%b bank_req=%0d bank_err=%0d last_bank=%h last_write=%b",msg,dut.cpu_pc,dut.cpu_mem_addr,dut.cpu_instruction,retired,dut.bank_fault,dut.cpu_bank_hold,dut.file_read_hold,dut.cpu_rst_combined,bank_requests,bank_errors,last_bank_address,last_bank_write);checks++;endtask
 task load(input [4:0] c,input [16:0] a,input [15:0] val);@(negedge clk);load_cmd=c;load_addr=a;load_data=val;tick;endtask
 reg [15:0] rom[0:90111];string path;
 task typed(input [4:0] a,input [31:0] val);@(negedge clk);address=a;wdata=val;accept=1;write_en=1;tick;@(negedge clk);accept=0;write_en=0;endtask
 integer hid_seq=2;
 task sample_key(input [15:0] k);
  typed(25,k);typed(27,{24'(hid_seq),8'd1});hid_seq++;
  ck(key==k,"typed key sample");
  begin integer n;n=0;
   while(dut.ram_inst.ram[23]!==k&&n<1500000&&!$isunknown(dut.cpu_pc)&&!dut.bank_fault)begin tick;n++;end
   ck(dut.ram_inst.ram[23]===k,"actual guest HAL observed key sample");
  end
 endtask
 task line_ready(input integer count);
  integer n;n=0;
  while((dut.ram_inst.ram[157]!==16'(count)||dut.ram_inst.ram[155]!==16'd1||dut.ram_inst.ram[146]!==16'd0||dut.ram_inst.ram[147]===16'd1)&&n<1500000&&!$isunknown(dut.cpu_pc)&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[157]===16'(count)&&dut.ram_inst.ram[155]===16'd1&&dut.ram_inst.ram[146]===16'd0&&dut.ram_inst.ram[147]!==16'd1,"native shell consumed key and console mailbox ready");
 endtask
 task type_version;
  reg [55:0] command;reg [95:0] answer;reg [15:0] responses;integer n,found;
  command="VERSION";answer="ATLAS OS 0.1";
  // A was held to prove native boot input; explicitly erase it.
  line_ready(1);ck(dut.ram_inst.ram[160]===16'd65,"native shell accepted A");
  sample_key(0);sample_key(129);line_ready(0);sample_key(0);
  for(integer i=0;i<7;i++)begin
   sample_key({8'b0,command[(6-i)*8+:8]});line_ready(i+1);ck(dut.ram_inst.ram[160+i]==={8'b0,command[(6-i)*8+:8]},"native shell line bytes");
   sample_key(0);
  end
  responses=dut.ram_inst.ram[187];sample_key(128);sample_key(0);
  n=0;while(dut.ram_inst.ram[187]===responses&&n<2000000&&!$isunknown(dut.cpu_pc)&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[187]===responses+16'd1&&dut.ram_inst.ram[188]===16'd2,"native VERSION response completed");
  found=0;
  for(integer i=0;i<3593;i++)begin
   reg match_string;match_string=1;
   for(integer j=0;j<12;j++)if(dut.ram_inst.ram[10000+i+j][7:0]!==answer[(11-j)*8+:8])match_string=0;
   if(match_string)found++;
  end
  ck(found==1,"native console shadow contains exact version response");
  $display("PASS native VERSION typed through real guest HAL, exact response in text shadow, %0d checks",checks);
 endtask
 task type_desktop;
  reg [55:0] command;reg [23:0] first_rgb;integer n,visible,different,graphics_writes,start_blit;
  command="DESKTOP";line_ready(0);
  ck(dut.native_display.path.active_mode===1'b0,"text mode before explicit desktop command");
  graphics_writes=ddr_writes;start_blit=blit_writes;
  for(integer i=0;i<7;i++)begin
   sample_key({8'b0,command[(6-i)*8+:8]});line_ready(i+1);
   ck(dut.ram_inst.ram[160+i]==={8'b0,command[(6-i)*8+:8]},"native desktop command bytes");
   sample_key(0);
  end
  sample_key(128);
  // The key device releases immediately; the ROM may render for many
  // cycles before polling the next event, so do not equate HAL poll delay
  // with a failed key-release transaction.
  typed(25,0);typed(27,{24'(hid_seq),8'd1});hid_seq++;ck(key==0,"typed Enter released");
  n=0;
  while((dut.native_display.path.active_mode!==1'b1||dut.ram_inst.ram[14051]!==16'd1)
         &&n<30000000&&!dut.bank_fault&&!$isunknown(dut.cpu_pc))begin
    tick;n++;if(n%100000==0)begin
      $display("DESKTOP progress cycles=%0d retire=%0d PC=%h mode=%b guard=%h bank_reqs=%0d bank_writes=%0d ddr_writes=%0d blit_writes=%0d blit_busy=%b row=%0d col=%0d",n,retired,dut.cpu_pc,dut.native_display.path.active_mode,dut.ram_inst.ram[14051],bank_requests,bank_writes,ddr_writes,blit_writes,dut.blit_inst.busy,dut.blit_inst.row_cnt,dut.blit_inst.col_cnt);$fflush;
    end
  end
  ck(dut.native_display.path.active_mode===1'b1&&dut.ram_inst.ram[14051]===16'd1,"native desktop presentation acknowledged");
  ck(!dut.native_display.path.mode_busy&&!dut.native_display.path.mode_reject&&!dut.bank_fault&&bank_errors==0,"native desktop no mode/bank fault");
  ck(ddr_writes>graphics_writes&&blit_writes>start_blit,"native desktop has real DDR and blitter writes");
  visible=0;different=0;first_rgb=0;
  for(integer i=0;i<100000;i++)begin
   @(posedge pixel);#1;
   if(dut.extended_de===1'b1&&!$isunknown(dut.extended_rgb))begin
     if(visible==0)first_rgb=dut.extended_rgb;
     else if(dut.extended_rgb!=first_rgb)different++;
     visible++;
   end
  end
  ck(visible>1000&&different>0,"graphics scanout produces distinct known active pixels");
  $display("PASS native DESKTOP typed through guest HAL; actual acknowledged mode, DDR writes %0d, visible pixel samples %0d distinct from first %0d; not full frame compare",ddr_writes-graphics_writes,visible,different);
 endtask
 task sample_mouse(input integer x,y,input logic left);
  reg [31:0] packed_value;integer n;
  packed_value=32'ha6800000|32'(x)|(32'(y)<<10)|(32'(left)<<19);
  typed(26,packed_value);typed(27,{24'(hid_seq),8'd2});hid_seq++;
  ck(mouse_valid&&mouse_packed===packed_value,"actual typed mouse snapshot");
  n=0;while(dut.ram_inst.ram[14067]!=={2'b11,mouse_sequence}&&n<1500000&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[14067]==={2'b11,mouse_sequence}&&dut.ram_inst.ram[14076]===16'(x)&&dut.ram_inst.ram[14077]===16'(y),"native desktop consumed mouse coordinates/sequence");
  repeat(20000)tick;
 endtask
 task test_explicit_menu;
  integer initial_text,n;
  initial_text=text_mode_writes;
  sample_key(140);sample_key(0);repeat(20000)tick;
  ck(dut.native_display.path.active_mode&&text_mode_writes==initial_text&&dut.ram_inst.ram[14051]===16'd1,"desktop Escape must not enter text");
  sample_mouse(600,95,0);sample_mouse(600,95,1);sample_mouse(600,95,0);
  ck(dut.native_display.path.active_mode&&text_mode_writes==initial_text,"former X is inert");
  sample_mouse(356,10,1);sample_mouse(470,10,1);sample_mouse(356,10,0);
  ck(dut.native_display.path.active_mode&&text_mode_writes==initial_text,"drag out cancels text menu");
  sample_mouse(356,10,1);
  // Release enters the acknowledged MODE TEXT wait. The guest may no
  // longer poll mouse after consuming it; sample_mouse waits on the
  // actual sequence consumption before checking terminal MODE.
  sample_mouse(356,10,0);
  n=0;while((dut.native_display.path.active_mode!==0||dut.ram_inst.ram[14051]!==0)&&n<1500000&&!dut.bank_fault)begin tick;n++;end
  ck(!dut.native_display.path.active_mode&&dut.ram_inst.ram[14051]===0&&dut.ram_inst.ram[14084]===0&&!dut.bank_fault,"explicit menu returned to confirmed text");
  ck(text_mode_writes==initial_text+1,"exactly one deliberate TEXT MMIO write");
  $display("PASS actual typed mouse/keyboard menu; Escape and old X ignored, drag cancelled, exactly one deliberate TEXT MMIO write");
 endtask
 // HPS sector protocol is driven only through its published signals.
 // No forcing DUT state, no host files or media writes during simulation.
 task sector_hw(input [3:0] a,input [31:0] v);
  @(negedge clk);sector_addr={1'b1,a};sector_data=v;sector_write=1;tick;
  @(negedge clk);sector_write=0;repeat(2)tick;
 endtask
 task sector_hr(input [3:0] a,output reg [31:0] v);
  @(negedge clk);sector_addr={1'b1,a};#1;v=sector_rdata;
 endtask
 generate if(CLI>=6)begin:fixture_sector_service
  reg [15:0] image[0:TEST_DISK_SECTORS*256-1];string diskpath;reg [31:0] status,session_id,request_id,lba;
  initial begin
   if(!$value$plusargs("disk=%s",diskpath))$fatal(1,"missing immutable test disk");
   $readmemh(diskpath,image);wait(sector_start);sector_hw(4,32'h41544c53);sector_hw(6,0);
   sector_hr(0,status);ck(status===32'h20,"actual sector HPS armed");
   forever begin
    sector_hr(0,status);
    if(status[0]===1'b1)begin
     ck(status===32'h25,"real read-only guest sector request");
     sector_hr(1,session_id);sector_hr(2,request_id);sector_hr(3,lba);
     ck(session_id===32'h41544c53&&request_id!==0&&lba<TEST_DISK_SECTORS,"exact read-only session/token/LBA");
     sector_hw(4,session_id);sector_hw(5,request_id);sector_hw(6,1);
     sector_hr(0,status);ck(status===32'h24,"real sector request claimed");
     for(integer w=0;w<256;w++)begin
      sector_hw(7,32'(w));sector_hw(8,{16'b0,image[lba*256+w]});sector_words++;
     end
     sector_hw(6,2);sector_hr(9,status);ck(status===0,"sector reply without protocol rejection");
     sector_seen[lba]=1;sector_requests++;
     $display("NATIVE SECTOR LBA=%0d words=%0d",lba,sector_words);$fflush;
    end else if($isunknown(status))$fatal(1,"unknown sector status");
    repeat(8)tick;
   end
  end
 end endgenerate
 task disconnect_mouse;
  integer n;
  typed(26,32'ha6000000);typed(27,{24'(hid_seq),8'd2});hid_seq++;
  ck(!mouse_valid,"typed mouse disconnect");
  n=0;while(dut.ram_inst.ram[14078]!==0&&n<1500000&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[14078]===0,"native pointer hidden on disconnect");
  repeat(20000)tick;
 endtask
 task test_terminal_modal;
  integer initial_text,n;reg [15:0] prior_front;
  initial_text=text_mode_writes;prior_front=dut.ram_inst.ram[13722];
  sample_mouse(59,155,0);sample_mouse(59,155,1);sample_mouse(59,155,0);
  n=0;while((dut.ram_inst.ram[14104]!==2||dut.ram_inst.ram[14084]!==1)&&n<30000000&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[14104]===2&&dut.ram_inst.ram[14084]===1&&dut.ram_inst.ram[13722]!==prior_front&&dut.native_display.path.active_mode,"protected modal presentation acknowledged");
  ck(text_mode_writes==initial_text&&!dut.bank_fault,"no TEXT mode request during modal");
  disconnect_mouse();capture_frame(1);
  prior_front=dut.ram_inst.ram[13722];
  sample_key(140);typed(25,0);typed(27,{24'(hid_seq),8'd1});hid_seq++;
  n=0;while((dut.ram_inst.ram[14104]!==0||dut.ram_inst.ram[14084]!==1||dut.ram_inst.ram[13722]===prior_front)&&n<30000000&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[14104]===0&&dut.ram_inst.ram[14084]===1&&dut.ram_inst.ram[13722]!==prior_front&&dut.native_display.path.active_mode,"protected modal returned to original desktop");
  ck(text_mode_writes==initial_text&&!dut.bank_fault,"no TEXT mode request during modal close");
  capture_frame(2);
  $display("PASS native Terminal modal opened, exact visual capture, closed by fresh typed Escape, normal graphics restored, zero TEXT mode writes");
 endtask
 task test_direct_app(input integer x,input string app,input [15:0] expected_origin);
  integer initial_text,n;reg [15:0] prior_front;
  initial_text=text_mode_writes;prior_front=dut.ram_inst.ram[13722];
  ck(dut.ram_inst.ram[189]===0&&dut.ram_inst.ram[3000]===0,"cold desktop requires mount and font");
  sample_mouse(x,300,0);sample_mouse(x,300,1);sample_mouse(x,300,0);
  n=0;while((dut.ram_inst.ram[155]!==14||dut.ram_inst.ram[2785]!==1||dut.ram_inst.ram[2805]!==2||dut.ram_inst.ram[13722]===prior_front)&&n<60000000&&!dut.bank_fault)begin
   tick;n++;
   if(n%1000000==0)begin $display("%s progress cycles=%0d PC=%h state=%d owner=%d sector_reads=%d",app,n,dut.cpu_pc,dut.ram_inst.ram[155],dut.ram_inst.ram[3610],sector_requests);$fflush;end
  end
  ck(dut.ram_inst.ram[155]===14&&dut.ram_inst.ram[2785]===1&&dut.ram_inst.ram[2805]===2&&dut.ram_inst.ram[14109]===expected_origin&&dut.ram_inst.ram[3610]!==0&&dut.native_display.path.active_mode,$sformatf("verified native %s interactive in GRAPHICS origin=%0d expected_origin=%0d",app,dut.ram_inst.ram[14109],expected_origin));
  if(CLI==6)ck(sector_seen===15'h7fff&&sector_requests>=15&&sector_words==256*sector_requests,"all immutable editor disk sectors actually transferred");
  else ck(sector_seen[0]===1&&sector_requests>=2&&sector_words==256*sector_requests,"shared immutable disk actually transferred; external oracle checks exact app/font LBAs");
  ck(dut.ram_inst.ram[189]===1&&dut.ram_inst.ram[3000]===1&&text_mode_writes==initial_text&&!dut.bank_fault,"cold mount/font and direct launch without TEXT");
  disconnect_mouse();capture_frame(1);prior_front=dut.ram_inst.ram[13722];
  if(CLI==10||CLI==11)begin:writer_key
   for(integer key_index=0;key_index<(CLI==11?2:1);key_index++)begin
   integer initial_retired;time initial_time;reg [15:0] original_owner;
   initial_retired=retired;initial_time=$time;original_owner=dut.ram_inst.ram[3610];
   sample_key(key_index==0?16'd65:16'd84);typed(25,0);typed(27,{24'(hid_seq),8'd1});hid_seq++;
   n=0;while((dut.ram_inst.ram[155]!==14||dut.ram_inst.ram[2785]!==1||dut.ram_inst.ram[13722]===prior_front)&&n<60000000&&!dut.bank_fault)begin tick;n++;end
   ck(dut.ram_inst.ram[155]===14&&dut.ram_inst.ram[2785]===1&&dut.ram_inst.ram[13722]!==prior_front&&dut.ram_inst.ram[14109]===expected_origin&&dut.ram_inst.ram[3610]===original_owner&&dut.native_display.path.active_mode,"native Writer edit presented, owner retained");
   ck(text_mode_writes==initial_text&&!dut.bank_fault,"Writer edit remains GRAPHICS");
   if(key_index==0)$display("NATIVE WRITER KEY retired=%0d elapsed_ns=%0d",retired-initial_retired,$time-initial_time);
   else $display("NATIVE WRITER KEY2 retired=%0d elapsed_ns=%0d",retired-initial_retired,$time-initial_time);
   capture_frame(3+key_index);prior_front=dut.ram_inst.ram[13722];
   end
  end
  sample_key(140);typed(25,0);typed(27,{24'(hid_seq),8'd1});hid_seq++;
  n=0;while((dut.ram_inst.ram[14109]!==0||dut.ram_inst.ram[14084]!==1||dut.ram_inst.ram[13722]===prior_front||dut.ram_inst.ram[155]!==1)&&n<30000000&&!dut.bank_fault)begin tick;n++;end
  ck(dut.ram_inst.ram[14109]===0&&dut.ram_inst.ram[14084]===1&&dut.ram_inst.ram[2785]===0&&dut.ram_inst.ram[3610]===0&&dut.native_display.path.active_mode,"native direct app returned and owner revoked");
  ck(text_mode_writes==initial_text&&!dut.bank_fault,"direct app close did not request TEXT");
  capture_frame(2);$display("PASS direct native %s actual read-only HPS sector MMIO, exact graphical launch/close without TEXT, sectors=%0d words=%0d",app,sector_requests,sector_words);
 endtask
 task capture_frame(input integer kind);

  string frame_path;integer fd,visible,misses,different;reg [23:0] first_rgb;
  case(kind)
   0:if(!$value$plusargs("frame=%s",frame_path))$fatal(1,"missing output frame path");
   1:if(!$value$plusargs("modal=%s",frame_path))$fatal(1,"missing modal frame path");
   2:if(!$value$plusargs("restore=%s",frame_path))$fatal(1,"missing restore frame path");
   3:if(!$value$plusargs("edited=%s",frame_path))$fatal(1,"missing edited frame path");
   4:if(!$value$plusargs("edited2=%s",frame_path))$fatal(1,"missing second edited frame path");
   default:$fatal(1,"unknown frame capture kind");
  endcase
  fd=$fopen(frame_path,"wb");if(!fd)$fatal(1,"cannot open requested frame output");
  $fwrite(fd,"P6\n1280 720\n255\n");
  // Start at an actual native vertical blank boundary. Capture the next
  // complete raster, including all blanking clocks for the miss oracle.
  @(negedge pixel);while(dut.native_display.path.frame_start!==1'b1)@(negedge pixel);
  visible=0;misses=0;different=0;first_rgb=0;
  for(integer i=0;i<1650*750;i++)begin
   @(posedge pixel);#1;
   if(dut.native_display.path.scan.pixel_miss===1'b1)misses++;
   else if(dut.native_display.path.scan.pixel_miss!==1'b0)$fatal(1,"unknown graphic scanout miss");
   if(dut.extended_de===1'b1)begin
     if($isunknown(dut.extended_rgb))$fatal(1,"unknown visible RGB at pixel %0d",visible);
     if(visible==0)first_rgb=dut.extended_rgb;
     else if(dut.extended_rgb!=first_rgb)different++;
     $fwrite(fd,"%c%c%c",dut.extended_rgb[23:16],dut.extended_rgb[15:8],dut.extended_rgb[7:0]);
     visible++;
   end else if(dut.extended_de!==1'b0)$fatal(1,"unknown DE");
  end
  $fclose(fd);
  ck(dut.native_display.path.active_mode===1'b1&&!dut.native_display.path.mode_reject&&!dut.bank_fault,"desktop mode remains active for entire frame");
  ck(visible==1280*720&&different>0,"full native active pixel extent");
  $display("NATIVE FRAME raster=1650x750 active=%0d different=%0d misses=%0d",visible,different,misses);
  ck(misses==0,"complete native graphic frame without scanout miss");
  $display("PASS native full 1280x720 active frame capture, no missing pixels; RTL fixture only");
 endtask
 always @(posedge clk)if(!hold&&!dut.rst)begin
  if(dut.DISPLAY720_MMIO_WRITE&&!dut.DISPLAY720_MMIO_OFFSET&&dut.DISPLAY720_MMIO_WDATA===16'd0)text_mode_writes<=text_mode_writes+1;
  if(CLI>=2&&dut.cpu_retire&&dut.cpu_pc>=15'h2a66&&dut.cpu_pc<=15'h2b06)begin
   $display("DESKTOP GUARD page=%d PC=%h inst=%h A=%h D=%h M=%h read=%b",dut.OVERLAY_SELECTED_PAGE,dut.cpu_pc,dut.cpu_instruction,dut.cpu_inst.reg_a,dut.cpu_inst.reg_d,dut.cpu_mem_in,dut.cpu_read_intent);
  end
  if(dut.cpu_retire)begin retired<=retired+1;
   if(dut.cpu_read_intent&&dut.cpu_mem_addr==16'h6000&&dut.cpu_mem_in==65)key_reads<=key_reads+1;
  end
  if(DDR&&av_write&&!av_waitrequest)ddr_writes<=ddr_writes+1;
  if(dut.blit_mem_req_valid&&dut.blit_mem_req_ready&&dut.blit_mem_req_write)blit_writes<=blit_writes+1;
  if(dut.bank_mem_req_valid&&dut.bank_mem_req_ready)begin bank_requests<=bank_requests+1;last_bank_address<=dut.bank_mem_req_addr;last_bank_write<=dut.bank_mem_req_write;if(dut.bank_mem_req_write)bank_writes<=bank_writes+1;end
  if(dut.bank_mem_rsp_valid&&dut.bank_mem_rsp_ready&&dut.bank_mem_rsp_error)bank_errors<=bank_errors+1;
 end
 initial begin
  if(!$value$plusargs("rom=%s",path))$fatal(1,"missing exact ROM");$readmemh(path,rom);
  repeat(10)tick;@(negedge clk);port_rst=0;
  if(DDR)begin repeat(3)tick;@(negedge clk);enable_request=1;tick;@(negedge clk);enable_request=0;repeat(3)tick;ck(enabled&&!config_rejected,"synthetic DDR guard ready");end
  @(negedge clk);board_key[0]=1;repeat(10)tick;
  ck(dut.hack_plus&&blocked,"fixture boot hold");
  load(1,0,0);
  for(integer n=0;n<90112;n++)load(2,17'(n),rom[n]);
  ck(written==90112&&blocked&&!ready,"exact fixture writes remain held");
  for(integer n=0;n<90112;n++)begin load(4,17'(n),rom[n]);load(0,0,0);end
  ck(verified==90112&&!loader_fault,"exact fixture readback");
  load(8,0,0);load(0,0,0);ck(ready&&blocked&&pages==8,"verified eight-page fixture held");
  @(negedge clk);trust=1;repeat(4)tick();ck(dut.file_document_candidate.rom_qualified,"test-only trusted exact image");
  @(negedge clk);hold=0;permit=1;repeat(6)tick;typed(25,65);typed(27,32'h101);ck(key==65,"typed key presented");
  begin integer n;n=0;
    while(n<5000000&&!dut.bank_fault&&key_reads==0)begin tick;n++;if(n%100000==0)begin $display("BOOT progress cycles=%0d retire=%0d PC=%h bank_reqs=%0d bank_writes=%0d poll_addr=%h mask=%h expected=%h poll_return=%h frame=%h,%h",n,retired,dut.cpu_pc,bank_requests,bank_writes,dut.ram_inst.ram[13748],dut.ram_inst.ram[13749],dut.ram_inst.ram[13750],dut.ram_inst.ram[13753],dut.vga_hcount,dut.vga_vcount);$fflush;end end
  end
  if(!DDR)begin
    ck(dut.bank_fault&&bank_errors==1&&bank_requests>0&&key_reads==0,"no-DDR exact failure must be observable");
    $display("PASS reproduced no-DDR boot fault PC=%h addr=%h inst=%h retires=%0d bank_req=%h bank_write=%b bank_error=%0d key_reads=%0d",dut.cpu_pc,dut.cpu_mem_addr,dut.cpu_instruction,retired,last_bank_address,last_bank_write,bank_errors,key_reads);
  end else begin
    ck(!dut.bank_fault&&bank_errors==0&&key_reads>0&&bank_writes>0,"exact OS reaches native keyboard with synthetic DDR");
    if(CLI)type_version();
    if(CLI>=6)begin sector_start=1;repeat(30)tick;end
    if(CLI>=2)type_desktop();
    if(CLI>=3)capture_frame(0);
    if(CLI==4)test_explicit_menu();
    if(CLI==5)test_terminal_modal();
    if(CLI==6)test_direct_app(260,"Editor",16'd1);
    if(CLI==7)test_direct_app(390,"Writer",16'd2);
    if(CLI==8)test_direct_app(500,"Calc",16'd3);
    if(CLI==9)test_direct_app(260,"Editor",16'd1);
    if(CLI==10||CLI==11)test_direct_app(390,"Writer",16'd2);
    $display("PASS exact ROM boot DDR=%0d checks=%0d retired=%0d key_reads=%0d bank_reqs=%0d bank_writes=%0d",DDR,checks,retired,key_reads,bank_requests,bank_writes);
  end
  $finish;
 end
 initial begin if(CLI>=5)#3000000000;else #1000000000;$fatal(1,"watchdog");end
endmodule
