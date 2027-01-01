`timescale 1ns/1ps
// Source-only actual full system top + proposed device-side services.
// Qsys-side CDC is not simulated here; ATB2 at its device conduit is.
module tb_atlas_file_document_board_services #(parameter integer LIFETIME=0,READ_PIPELINE=0,SECTOR_STORE=0,CLOCK_PROFILE_HZ=50_000_000,HID=0,DDR=HID,parameter FONT_FILE="atlas_native12x21.hex");
 wire adw_h_quiescent,adw_c_quiescent_host,document_quiescent,document_code_fault;
 wire document_code_policy;
 logic clk=0,pixel_clk=0;always #(HID?500000000.0/CLOCK_PROFILE_HZ:5) clk=~clk;// During bulk loading only, hold the independent pixel clock after initial reset.
 // It resumes at the actual ratio before the native guest can execute.
 always #6.734 if(!HID||reset||!core_hold) pixel_clk=~pixel_clk;
 logic reset=1,board_ready=0,external_lease=0;
 wire loader_lease,overlay_lease_request;
 assign loader_lease=external_lease&&(LIFETIME==0||overlay_lease_request);
 logic [5:0] overlay_address=0;
 logic overlay_read=0,overlay_write=0;
 logic [3:0] overlay_byteenable=15;logic [31:0] overlay_writedata=0;
 wire [31:0] overlay_readdata;wire overlay_waitrequest;
 logic manual_manager=0,manual_owner=0,manual_recovered=0;
 logic [63:0] manual_boot=0,manual_lease=0;
 logic [15:0] manual_id=0;
 wire trusted_manager_request,trusted_owner_request,trusted_owner_recovered;
 wire [63:0] trusted_owner_boot,trusted_owner_lease;
 wire [15:0] trusted_owner_id;
 wire adw_h_nonce_fresh,adw_c_nonce_fresh_host,document_reset_fresh;
 wire actual_service_reset,actual_cpu_reset;
 wire afsb_quiescent,afge_quiescent;
 wire core_hold,rom_trusted,management_access,owner_enabled,owner_recovered;
 wire [63:0] owner_boot,owner_lease;wire [15:0] owner_id;
 wire [4:0] load_cmd;wire [3:0] load_pages;wire [16:0] load_addr;wire [15:0] load_data;
 wire image_ready,cpu_blocked,load_active,verify_pending,loader_fault,selector_fault,irq_fault,overlay_trap;
 wire [16:0] written_words,verified_words;wire [15:0] verified_read_data;wire [3:0] published_pages;
 wire [3:0] loader_phase;wire [255:0] loader_digest;
 logic afsb_rd=0,afsb_wr=0,afge_rd=0,afge_wr=0;
 logic [7:0] afsb_addr=0;logic [4:0] afge_addr=0;
 logic [31:0] afsb_wdata=0,afge_wdata=0;
 wire [31:0] afsb_rdata,afge_rdata;wire afsb_wait,afge_wait;
 wire owner_live,grant_active,armed,service_active,echo_scope,file_mode_ready;
 tri [15:0] dq;
 wire [15:0] typed_hid_key;wire [31:0] typed_hid_mouse;wire [13:0] typed_hid_sequence;wire typed_hid_valid;
 logic [4:0] raw_input_addr=0;logic [31:0] raw_input_data=0;logic raw_input_write=0;
 atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(CLOCK_PROFILE_HZ),.HID_BOOT_PROFILE(HID)) services(.*);
 // Actual board profile uses HPS DDR. In source-only HID boot tests
 // give the real client/guard a checked independent synthetic peer, not
 // a fabricated success at the CPU bank boundary.
 wire req_valid,req_write,req_ready,rsp_valid,rsp_error,rsp_last,rsp_ready,client_drained;
 wire [25:0] req_addr;wire [15:0] req_wdata,rsp_data;wire [5:0] req_len;
 logic port_rst=1,enable_request=0;
 wire enabled,quiescent,config_rejected,port_reset_active;
 wire [26:0] av_address;wire [7:0] av_burstcount;wire av_read,av_write;
 wire [255:0] av_writedata,av_readdata;wire [31:0] av_byteenable;
 wire av_waitrequest,av_readdatavalid;
 generate if(DDR)begin:synthetic_ddr
  atlas_hps_ddr_guard guard(.clk(clk),.port_rst(port_rst),.hps_ready(1'b1),.cfg_verified(1'b1),.enable_request(enable_request),.quiesce_request(1'b0),.cfg_base_line(27'h0400000),.*);
  atlas_test_ddr_peer peer(.clk(clk),.rst(port_rst),.*);
 end else begin:no_ddr
  assign enabled=0;assign quiescent=1;assign config_rejected=0;assign port_reset_active=0;
  assign req_ready=0;assign rsp_valid=0;assign rsp_error=0;assign rsp_last=0;assign rsp_data=0;
 end endgenerate
 atlas16_top #(.USE_HPS_DDR(DDR),.NATIVE_FONT_FILE(FONT_FILE),.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.OVERLAY_SELECTOR_FIXTURE(16'h64a0),.FILE_SERVICE_CANDIDATE(1),.FILE_DOCUMENT_CANDIDATE(1),.FILE_DOCUMENT_READ_PIPELINE(READ_PIPELINE),.FILE_DOCUMENT_SECTOR_STORE(SECTOR_STORE),.TYPED_HID(HID),.NATIVE_720P(HID),.NATIVE_POINTER_MMIO(HID),.NATIVE_CURSOR_MMIO(HID),.SYSTEM_CLOCK_HZ(HID?CLOCK_PROFILE_HZ:50_000_000)) core(
   .CLOCK_50(clk),.CLOCK_720P(pixel_clk),.CLOCK_720P_LOCKED(1'b1),.HID_KEY(typed_hid_key),.HID_MOUSE_PACKED(typed_hid_mouse),.HID_MOUSE_SEQUENCE(typed_hid_sequence),.HID_MOUSE_VALID(typed_hid_valid),.KEY({1'b1,!reset}),.SW(4'd1),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),.SDRAM_DQ(dq),
   .HPS_DDR_PORT_RST(port_reset_active),.HPS_DDR_CLIENT_DRAINED(client_drained),.HPS_DDR_REQ_VALID(req_valid),.HPS_DDR_REQ_WRITE(req_write),.HPS_DDR_REQ_READY(req_ready),.HPS_DDR_REQ_ADDR(req_addr),.HPS_DDR_REQ_WDATA(req_wdata),.HPS_DDR_REQ_LEN(req_len),.HPS_DDR_RSP_VALID(rsp_valid),.HPS_DDR_RSP_ERROR(rsp_error),.HPS_DDR_RSP_LAST(rsp_last),.HPS_DDR_RSP_DATA(rsp_data),.HPS_DDR_RSP_READY(rsp_ready),
   .HPS_LW_ADDR(raw_input_addr),.HPS_LW_WDATA(raw_input_data),.HPS_LW_WRITE(raw_input_write),.HPS_LW_READ(1'b0),
   .OVERLAY_HOST_HOLD(core_hold),.OVERLAY_LOAD_CMD(load_cmd),.OVERLAY_LOAD_PAGES(load_pages),.OVERLAY_LOAD_ADDR(load_addr),.OVERLAY_LOAD_DATA(load_data),
   .OVERLAY_IMAGE_READY(image_ready),.OVERLAY_CPU_BLOCKED(cpu_blocked),.OVERLAY_LOAD_ACTIVE(load_active),
   .OVERLAY_VERIFY_PENDING(verify_pending),.OVERLAY_LOADER_FAULT(loader_fault),
   .OVERLAY_WRITTEN_WORDS(written_words),.OVERLAY_VERIFIED_WORDS(verified_words),.OVERLAY_VERIFIED_DATA(verified_read_data),
   .OVERLAY_PUBLISHED_PAGES(published_pages),.OVERLAY_SELECTOR_FAULT(selector_fault),.OVERLAY_IRQ_FAULT(irq_fault),.OVERLAY_TRAP(overlay_trap),
   .FILE_H_CLK(clk),.FILE_H_ACCESS(management_access),.FILE_ROM_TRUSTED(rom_trusted),
   .FILE_OWNER_ENABLED(owner_enabled),.FILE_OWNER_RECOVERED(owner_recovered),
   .FILE_OWNER_BOOT(owner_boot),.FILE_OWNER_LEASE(owner_lease),.FILE_OWNER_ID(owner_id),
   .FILE_AFSB_ADDR(afsb_addr),.FILE_AFSB_READ(afsb_rd),.FILE_AFSB_WRITE(afsb_wr),.FILE_AFSB_BE(4'hf),.FILE_AFSB_WDATA(afsb_wdata),
   .FILE_AFSB_RDATA(afsb_rdata),.FILE_AFSB_WAIT(afsb_wait),
   .FILE_AFGE_ADDR(afge_addr),.FILE_AFGE_READ(afge_rd),.FILE_AFGE_WRITE(afge_wr),.FILE_AFGE_BE(4'hf),.FILE_AFGE_WDATA(afge_wdata),
   .FILE_AFGE_RDATA(afge_rdata),.FILE_AFGE_WAIT(afge_wait),
   .FILE_DOC_CODE_PROTECTED(document_code_policy),.FILE_ADW_H_ACCESS(management_access),
   .FILE_ADW_ADDR(5'd0),.FILE_ADW_READ(1'b0),.FILE_ADW_WRITE(1'b0),.FILE_ADW_BE(4'hf),.FILE_ADW_WDATA(32'd0),
   .FILE_ADW_RDATA(),.FILE_ADW_WAIT(),.FILE_ADW_H_QUIESCENT(adw_h_quiescent),
   .FILE_ADW_C_QUIESCENT_HOST(adw_c_quiescent_host),.FILE_DOCUMENT_QUIESCENT(document_quiescent),.FILE_DOC_CODE_FAULT(document_code_fault),
   .FILE_ADW_H_NONCE_FRESH(adw_h_nonce_fresh),.FILE_ADW_C_NONCE_FRESH_HOST(adw_c_nonce_fresh_host),.FILE_DOCUMENT_RESET_FRESH(document_reset_fresh),
   .FILE_ACTUAL_SERVICE_RESET(actual_service_reset),.FILE_ACTUAL_CPU_RESET(actual_cpu_reset),
   .FILE_OWNER_LIVE(owner_live),.FILE_GRANT_ACTIVE(grant_active),.FILE_ARMED(armed),
   .FILE_SERVICE_ACTIVE(service_active),.FILE_ECHO_SCOPE(echo_scope),
   .FILE_AFSB_QUIESCENT(afsb_quiescent),.FILE_AFGE_QUIESCENT(afge_quiescent),.FILE_MODE_READY(file_mode_ready));
 logic [4:0] aaddr=0;logic aread=0,awrite=0;logic [31:0] awdata=0;
 wire [31:0] ardata;wire awaitreq;
 generate if(LIFETIME!=0)begin:typed_lifetime
    wire [4:0] daddr;wire dread,dwrite,dwait,dreset;wire [3:0] dbe;wire [31:0] dwdata,drdata;
    atlas_file_admin_window endpoint(.h_clk(clk),.reset(reset),.h_address(aaddr),.h_read(aread),.h_write(awrite),
     .h_byteenable(4'hf),.h_writedata(awdata),.h_readdata(ardata),.h_waitrequest(awaitreq),
     .d_address(daddr),.d_read(dread),.d_write(dwrite),.d_byteenable(dbe),.d_writedata(dwdata),.d_readdata(drdata),.d_waitrequest(dwait),.d_reset(dreset));
    atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1),.DOCUMENT_LIFETIME(1),.DOCUMENT_CONTINUITY(LIFETIME==2),.DOCUMENT_HID(HID)) afsm(
     .hid_key(typed_hid_key),.hid_mouse_packed(typed_hid_mouse),.hid_mouse_sequence(typed_hid_sequence),.hid_mouse_valid(typed_hid_valid),
     .clk(clk),.reset(dreset),.board_ready(board_ready),.overlay_session_ready(board_ready),
     .overlay_target_lease_valid(loader_lease),.overlay_device_drained(board_ready),
     .rom_trusted(rom_trusted),.core_hold(core_hold),.management_access(management_access),.owner_enabled(owner_enabled),
     .loader_phase(loader_phase),.afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),
     .native_owner_live(owner_live),.native_grant_active(grant_active),.native_armed(armed),
     .adw_h_quiescent(adw_h_quiescent),.adw_c_quiescent_host(adw_c_quiescent_host),
     .document_quiescent(document_quiescent),.document_code_fault(document_code_fault),
     .adw_h_nonce_fresh(adw_h_nonce_fresh),.adw_c_nonce_fresh_host(adw_c_nonce_fresh_host),.document_reset_fresh(document_reset_fresh),
     .continuity_host_reset(actual_service_reset||dreset),.continuity_cpu_reset(actual_cpu_reset),
     .continuity_external_loss(!board_ready),.continuity_bus_reset(dreset),
     .owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),
     .avs_address(daddr),.avs_read(dread),.avs_write(dwrite),.avs_byteenable(dbe),.avs_writedata(dwdata),
     .avs_readdata(drdata),.avs_waitrequest(dwait),.overlay_lease_request(overlay_lease_request),
     .trusted_manager_request(trusted_manager_request),.trusted_owner_request(trusted_owner_request),
     .trusted_owner_recovered(trusted_owner_recovered),.trusted_owner_boot(trusted_owner_boot),
     .trusted_owner_lease(trusted_owner_lease),.trusted_owner_id(trusted_owner_id));
 end else begin:direct_legacy_test
    assign overlay_lease_request=0;
    assign trusted_manager_request=manual_manager;assign trusted_owner_request=manual_owner;
    assign trusted_owner_recovered=manual_recovered;
    assign trusted_owner_boot=manual_boot;assign trusted_owner_lease=manual_lease;assign trusted_owner_id=manual_id;
    assign ardata=0;assign awaitreq=1;
    assign typed_hid_key=0;assign typed_hid_mouse=0;assign typed_hid_sequence=0;assign typed_hid_valid=0;
 end endgenerate
 integer checks=0,retired=0,transactions=0,key_reads=0,bank_errors=0,bank_requests=0;logic wrong=0;
 string path;logic [255:0] expected_digest;
 logic [15:0] rom[0:90111];
 logic [31:0] epoch=0,seq=0,val;
 always @(posedge clk)if(!reset&&core.cpu_retire)begin retired<=retired+1;
    if(HID&&core.cpu_read_intent&&core.cpu_mem_addr==16'h6000&&core.cpu_mem_in==16'd65)key_reads<=key_reads+1;
 end
 always @(posedge clk)if(!reset&&!core_hold)begin
    if(core.bank_mem_req_valid&&core.bank_mem_req_ready)bank_requests<=bank_requests+1;
    if(core.bank_mem_rsp_valid&&core.bank_mem_rsp_ready&&core.bank_mem_rsp_error)bank_errors<=bank_errors+1;
 end
 always @(posedge clk)if(SECTOR_STORE!=0&&core.storage_mmio.cpu_write)begin
    if(core.cpu_mem_in!==core.storage_rd||core.sector_write_data!==core.cpu_mem_out)
       $fatal(1,"actual top sector operand/selection differs");
 end
 // Every sampled state must reproduce the original exact digest check.
 // The optimized authority receives this SHA-derived bit, never host data.
 always @(negedge clk) if(!reset) begin
    if(services.verified_pin_match !==
       (loader_digest==(CLOCK_PROFILE_HZ==45_000_000?(HID?256'h5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a:256'h32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9):256'he9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7)))
       $fatal(1,"registered digest proof diverged from readback SHA");
 end

 task ck(input logic ok,input string text);
    if(ok!==1'b1)$fatal(1,"%s phase=%0d words=%0d/%0d trust=%b hold=%b retires=%0d PC=%h addr=%h bank_fault=%b bank_errors=%0d",text,loader_phase,written_words,verified_words,rom_trusted,core_hold,retired,core.cpu_pc,core.cpu_mem_addr,core.bank_fault,bank_errors);
    checks++;
 endtask
 task tick;@(posedge clk);#1;endtask
 integer aseq=1;
 task awr(input [4:0] a,input [31:0] data);
    @(negedge clk);aaddr=a;awdata=data;awrite=1;#1;ck(!awaitreq,"AFSM v3 write accepted");
    tick();@(negedge clk);awrite=0;tick();
 endtask
 task ard(input [4:0] a,input [31:0] expected);
    @(negedge clk);aaddr=a;aread=1;#1;
    ck(!awaitreq&&ardata===expected,$sformatf("AFSM v3 word %d expected %h got %h",a,expected,ardata));
    tick();@(negedge clk);aread=0;tick();
 endtask
 task ard_mask(input [4:0] a,input [31:0] expected,mask);
    @(negedge clk);aaddr=a;aread=1;#1;
    ck(!awaitreq&&(ardata&mask)===expected,$sformatf("AFSM word %d expected masked %h got %h",a,expected,ardata));
    tick();@(negedge clk);aread=0;tick();
 endtask
 task acmd(input [7:0] opcode,input [31:0] result);
    awr(9,{aseq[23:0],opcode});aseq++;repeat(4)tick();ard(10,result);ard(11,aseq-1);
 endtask

 task wr(input [5:0] a,input [31:0] data);
    @(negedge clk);overlay_address=a;overlay_write=1;overlay_read=0;overlay_writedata=data;
    tick();ck(!overlay_waitrequest,"ATB2 device writes");overlay_write=0;
 endtask
 task rd(input [5:0] a,output [31:0] data);
    @(negedge clk);overlay_address=a;overlay_read=1;overlay_write=0;#1;
    ck(!overlay_waitrequest,"ATB2 device reads");data=overlay_readdata;tick();overlay_read=0;
 endtask
 task command(input [3:0] op,input [3:0] pages,input [16:0] address,input [15:0] word,input [255:0] digest,input [15:0] echo_word);
    logic [31:0] result_epoch,x;integer waited;
    wr(16,{24'h0,pages,op});wr(17,epoch);wr(18,seq);wr(19,{15'b0,address});wr(36,{16'b0,word});
    for(integer k=0;k<8;k++)wr(6'(20+k),digest[255-32*k-:32]);
    wr(28,32'h474f2121);
    waited=0;rd(1,x);
    while(!x[2]&&waited<500)begin rd(1,x);waited++;end
    ck(x[2]&&x[1]&&!x[3],"reply visible and exact");
    result_epoch=epoch+(op==1);
    rd(30,x);ck(x==result_epoch,"epoch");
    rd(31,x);ck(x==seq,"sequence");
    rd(32,x);ck(x=={echo_word,16'b0},"accepted reply/readback");
    wr(33,result_epoch);wr(34,seq);wr(35,32'h41434b21);
    epoch=result_epoch;seq=op==1?0:seq+1;transactions++;
 endtask
 initial begin
    if(!$value$plusargs("rom=%s",path)||!$value$plusargs("digest=%h",expected_digest))$fatal;
    wrong=$test$plusargs("wrong");
    $readmemh(path,rom);repeat(8)tick();
    if(DDR)begin
       @(negedge clk);port_rst=0;repeat(3)tick();
       @(negedge clk);enable_request=1;tick();@(negedge clk);enable_request=0;repeat(3)tick();
       ck(enabled&&!config_rejected,"synthetic DDR guard ready before CPU release");
    end
    @(negedge clk);reset=0;board_ready=1;external_lease=1;
    repeat(8)tick();
    if(LIFETIME!=0)begin
       repeat(24)tick();ard(0,32'h4d534641);ard(1,LIFETIME==2?(HID?5:4):3);ard(19,15);
       ck(!loader_lease&&!rom_trusted,"no loader before v3 command");
       acmd(1,1);ck(loader_lease,"typed claim opens loader");
    end
    ck(file_mode_ready,"stable source-only Hack+ mode qualifier");rd(0,val);ck(val==32'h41544232,"ATB2 marker");rd(2,val);ck(val==32'h41544f32,"ATO2 marker");
    command(1,0,0,0,0,0);
    command(2,8,0,0,expected_digest,0);
    for(integer i=0;i<90112;i++)begin command(3,0,17'(i),rom[i],0,0);if(HID&&(i%16384==16383||i==90111))begin $display("HID exact loader written %0d",i+1);$fflush;end end
    ck(written_words==90112&&core_hold&&retired==0&&!rom_trusted,"writes alone cannot trust");
    for(integer i=0;i<90112;i++)begin command(4,0,17'(i),rom[i],0,rom[i]);if(HID&&(i%16384==16383||i==90111))begin $display("HID exact loader verified %0d",i+1);$fflush;end end
    ck(verified_words==90112&&loader_digest==expected_digest&&core_hold&&retired==0&&!rom_trusted,"readback hash alone cannot release");
    command(5,0,0,0,0,0);
    ck(image_ready&&published_pages==8&&core_hold&&rom_trusted==!wrong&&document_code_policy==!wrong&&retired==0,"pinned trust at held publication");
    ck(core.file_document_candidate.rom_qualified==!wrong,"actual native top latched fresh trust while held");
    command(6,0,0,0,0,0);repeat(200)tick();
    ck(loader_phase==5,"typed RUN accepted");
    if(wrong)begin
        ck(core_hold&&!rom_trusted&&retired==0&&!owner_enabled,"different but internally verified image cannot run");
        if(LIFETIME!=0)begin
           if(LIFETIME==2)begin awr(22,32'h344d5241);ard_mask(21,0,32'h000000a8);end
           acmd(3,2);ard(19,15);
        end
    end else begin
        ck(!core_hold&&rom_trusted&&retired>0,"real pinned native CPU retires");
        ck(afsb_quiescent&&afge_quiescent&&adw_h_quiescent&&adw_c_quiescent_host&&document_quiescent,"real independent three-port STOP/drain witnesses");
        if(LIFETIME!=0)begin
           ard(19,15);
           if(LIFETIME==2)begin
              ard(20,32'h34474643);ard_mask(21,32'h0000011f,32'h000001ff);
              acmd(3,2);ck(!management_access,"actual full native ROM cannot bypass continuity arm");
              awr(22,32'h344d5241);repeat(4)tick();ard_mask(21,32'h000001bf,32'h000001ff);
              if(HID)begin
                 repeat(6)tick();ard(23,32'h35444948);ard(24,1);
                 // The old raw keyboard register MUST NOT drive the guest in typed mode.
                 @(negedge clk);raw_input_addr=5;raw_input_data=90;raw_input_write=1;tick();@(negedge clk);raw_input_write=0;
                 ck(core.hps_kbd_key==0,"legacy raw keyboard cannot feed protected guest");
                 awr(25,65);awr(27,32'h101);ard(30,1);ck(core.hps_kbd_key==65,"actual core receives typed key");
                 @(negedge clk);raw_input_addr=5;raw_input_data=90;raw_input_write=1;tick();@(negedge clk);raw_input_write=0;
                 ck(core.hps_kbd_key==65,"legacy raw keyboard cannot replace active typed key");
                 awr(26,32'ha6880401);awr(27,32'h202);ard(30,1);
                 ck(core.hps_mouse_x==1&&core.hps_mouse_y==1&&core.hps_mouse_btn==16'h8001&&core.hps_mouse_meta[15:14]==2'b11,"actual core native mouse input sample");
                 // Real boot program must retire an actual keyboard read, not only a wire value.
                 begin integer waited;waited=0;while(key_reads==0&&waited<5000000&&!core.bank_fault&&!$isunknown(core.cpu_pc))begin tick();waited++;if(waited%100000==0)begin $display("HID OS boot cycles=%0d PC=%h retires=%0d bank_reqs=%0d poll_addr=%h mask=%h expected=%h poll_return=%h frame=%h,%h",waited,core.cpu_pc,retired,bank_requests,core.ram_inst.ram[13748],core.ram_inst.ram[13749],core.ram_inst.ram[13750],core.ram_inst.ram[13753],core.vga_hcount,core.vga_vcount);$fflush;end end end
                 ck(key_reads>0&&!$isunknown(core.cpu_pc)&&!core.bank_fault&&bank_errors==0&&(!DDR||bank_requests>0),"actual native ROM retired keyboard read");
                 awr(25,0);awr(27,32'h301);ard(30,1);ck(core.hps_kbd_key==0,"typed neutral release");
              end
           end
           acmd(3,1);ck(management_access&&!owner_enabled,"typed manager at real drains");ard(19,15);
           awr(4,123);awr(5,0);awr(6,1);awr(7,0);awr(8,7);acmd(4,1);
           ck(owner_enabled&&owner_boot==123&&owner_id==7&&!grant_active,"typed coherent owner, no implicit native grant");
           ard(19,3);
           if(LIFETIME==2)begin
              // An actual loader lease loss holds the native CPU and
              // asserts its observed reset. The guard may not restart.
              @(negedge clk);external_lease=0;#1;
              ck(actual_cpu_reset&&!owner_enabled&&!management_access,"actual CPU reset and authority revoke");
              if(HID)ck(core.hps_kbd_key==0&&core.hps_mouse_btn==0,"actual protected input neutral on lease revoke");
              @(negedge clk);external_lease=1;repeat(8)tick();
              ard_mask(21,32'h00000040,32'h000000c0);ard(10,4);
              ck(!overlay_lease_request&&core_hold&&!owner_enabled,"actual native reset permanently fences configuration");
              awr(22,32'h344d5241);ard_mask(21,32'h00000040,32'h000000c0);
              $display("PASS document board services lifetime=%0d wrong=%0d typed=%0d checks=%0d retires=%0d HID=%0d key_reads=%0d",LIFETIME,wrong,transactions,checks,retired,HID,key_reads);
              $finish;
           end
           acmd(5,1);ard(19,11);
           ck(!owner_enabled&&management_access&&!document_reset_fresh,"withdrawal cannot mint fresh reset");
           acmd(6,1);ard(19,11);ck(!management_access,"manager withdrawn");
        end else begin
           @(negedge clk);manual_manager=1;tick();ck(management_access&&!owner_enabled,"manager authorized only after real drain");
           // New owner admission has no guest side effect; actual native
           // witness still requires matching retired CPU scope/owner.
           @(negedge clk);manual_boot=123;manual_lease=1;manual_id=7;manual_recovered=1;tick();
           @(negedge clk);manual_owner=1;tick();
           ck(owner_enabled&&owner_boot==123&&owner_id==7&&!grant_active,"coherent owner enabled, no implicit AFGE grant");
           @(negedge clk);manual_manager=0;#1;ck(!owner_enabled&&!management_access,"management loss immediate");
        end
    end
    if(LIFETIME!=0)begin
       acmd(7,1);ck(!loader_lease,"typed stop holds loader");
       ard(19,wrong?15:11);
    end
    @(negedge clk);external_lease=0;#1;ck(core_hold&&!rom_trusted,"lease loss holds/revokes");
    repeat(10)tick();
    $display("PASS document board services lifetime=%0d wrong=%0d typed=%0d checks=%0d retires=%0d HID=%0d key_reads=%0d",LIFETIME,wrong,transactions,checks,retired,HID,key_reads);
    $finish;
 end
 initial begin #350000000;$fatal(1,"timeout");end
endmodule
