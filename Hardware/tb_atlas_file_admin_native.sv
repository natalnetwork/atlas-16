`timescale 1ns/1ps
// Actual full native top, AFSM HPS conduit, ATB CDC and independently
// pinned image authority. HPS bus masters are testbench stimuli, not physical hardware.
module tb_atlas_file_admin_native;
 logic adw_h_quiescent=0,adw_c_quiescent_host=0,document_quiescent=0,document_code_fault=0;
 wire document_code_policy;
 logic clk=0;always #5 clk=~clk;
 logic reset=1,board_ready=0;
 logic hclk=0;always #7 hclk=~hclk;
 wire loader_lease;
 wire [5:0] overlay_address;
 wire overlay_read,overlay_write;
 wire [3:0] overlay_byteenable;wire [31:0] overlay_writedata;
 wire [31:0] overlay_readdata;wire overlay_waitrequest;
 logic direct=0,dr=0,dw=0;logic [5:0] da=0;logic [31:0] dd=0;
 wire [5:0] cdc_addr;wire cdc_read,cdc_write;wire [3:0] cdc_be;wire [31:0] cdc_data;
 assign overlay_address=direct?da:cdc_addr;
 assign overlay_read=direct?dr:cdc_read;
 assign overlay_write=direct?dw:cdc_write;
 assign overlay_byteenable=direct?4'hf:cdc_be;
 assign overlay_writedata=direct?dd:cdc_data;
 logic [5:0] haddr=0;logic hread=0,hwrite=0;logic [31:0] hwdata=0;wire [31:0] hrdata;
 wire hwait,overlay_device_drained,overlay_session_ready,overlay_lease_request;
 wire h_armed,h_drained,h_fault;
 atlas_overlay_register_cdc atb(
   .h_clk(hclk),.d_clk(clk),.reset(reset),.lease_request(overlay_lease_request),
   .h_avs_address(haddr),.h_avs_read(hread),.h_avs_write(hwrite),.h_avs_byteenable(4'hf),.h_avs_writedata(hwdata),
   .h_avs_readdata(hrdata),.h_avs_waitrequest(hwait),.h_protocol_fault(h_fault),.h_armed(h_armed),.h_drained(h_drained),
   .d_drained(overlay_device_drained),.d_session_ready(overlay_session_ready),.target_lease_valid(loader_lease),
   .d_avs_address(cdc_addr),.d_avs_read(cdc_read),.d_avs_write(cdc_write),.d_avs_byteenable(cdc_be),
   .d_avs_writedata(cdc_data),.d_avs_readdata(direct?32'b0:overlay_readdata),.d_avs_waitrequest(direct?1'b1:overlay_waitrequest));
 wire trusted_manager_request,trusted_owner_request,trusted_owner_recovered;
 wire [63:0] trusted_owner_boot,trusted_owner_lease;
 wire [15:0] trusted_owner_id;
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
 logic [4:0] aaddr=0;logic aread=0,awrite=0;logic [31:0] awdata=0;wire [31:0] ardata;
 wire awaitreq,areset;wire [4:0] daddr;wire dread,dwrite,dwait;wire [3:0] dbe;wire [31:0] dwdata,drdata;
 atlas_file_admin_window admin(.h_clk(clk),.reset(reset),.h_address(aaddr),.h_read(aread),.h_write(awrite),
 .h_byteenable(4'hf),.h_writedata(awdata),.h_readdata(ardata),.h_waitrequest(awaitreq),
 .d_address(daddr),.d_read(dread),.d_write(dwrite),.d_byteenable(dbe),.d_writedata(dwdata),.d_readdata(drdata),.d_waitrequest(dwait),.d_reset(areset));
 // Default five-second watchdog; heartbeats are interleaved with loader operations.
 atlas_file_supervisor_mmio afsm(.clk(clk),.reset(areset),.board_ready(board_ready),
 .overlay_session_ready(overlay_session_ready),.overlay_target_lease_valid(loader_lease),.overlay_device_drained(overlay_device_drained),
 .rom_trusted(rom_trusted),.core_hold(core_hold),.management_access(management_access),.owner_enabled(owner_enabled),
 .loader_phase(loader_phase),.afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),
 .native_owner_live(owner_live),.native_grant_active(grant_active),.native_armed(armed),
 .owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),
 .avs_address(daddr),.avs_read(dread),.avs_write(dwrite),.avs_byteenable(dbe),.avs_writedata(dwdata),
 .avs_readdata(drdata),.avs_waitrequest(dwait),.overlay_lease_request(overlay_lease_request),
 .trusted_manager_request(trusted_manager_request),.trusted_owner_request(trusted_owner_request),.trusted_owner_recovered(trusted_owner_recovered),
 .trusted_owner_boot(trusted_owner_boot),.trusted_owner_lease(trusted_owner_lease),.trusted_owner_id(trusted_owner_id));
 atlas_file_board_services services(.*);
 atlas16_top #(.INSTRUCTION_OVERLAY(1),.OVERLAY_MAX_PAGES(8),.OVERLAY_SELECTOR_FIXTURE(16'h64a0),.FILE_SERVICE_CANDIDATE(1)) core(
   .CLOCK_50(clk),.KEY({1'b1,!reset}),.SW(4'd1),.GPIO_1_UART_RX(1'b1),.GPIO_1_MIDI_RX(1'b1),.SDRAM_DQ(dq),
   .HPS_LW_ADDR(5'd0),.HPS_LW_WDATA(32'd0),.HPS_LW_WRITE(1'b0),.HPS_LW_READ(1'b0),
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
   .FILE_OWNER_LIVE(owner_live),.FILE_GRANT_ACTIVE(grant_active),.FILE_ARMED(armed),
   .FILE_SERVICE_ACTIVE(service_active),.FILE_ECHO_SCOPE(echo_scope),
   .FILE_AFSB_QUIESCENT(afsb_quiescent),.FILE_AFGE_QUIESCENT(afge_quiescent),.FILE_MODE_READY(file_mode_ready));
 integer checks=0,retired=0,transactions=0;logic wrong=0;
 string path;logic [255:0] expected_digest;
 logic [15:0] rom[0:90111];
 logic [31:0] epoch=0,seq=0,val;
 always @(posedge clk)if(!reset&&core.cpu_retire)retired<=retired+1;
 task ck(input logic ok,input string text);
    if(ok!==1'b1)$fatal(1,"%s phase=%0d words=%0d/%0d trust=%b hold=%b retires=%0d",text,loader_phase,written_words,verified_words,rom_trusted,core_hold,retired);
    checks++;
 endtask
 task tick;@(posedge clk);#1;endtask
 integer aseq=1;
 task awr(input [4:0] a,input [31:0] data);
    @(negedge clk);aaddr=a;awdata=data;awrite=1;#1;ck(!awaitreq,"AFSM write accepted");
    tick();@(negedge clk);awrite=0;tick();
 endtask
 task ard(input [4:0] a,input [31:0] expected);
    @(negedge clk);aaddr=a;aread=1;#1;ck(!awaitreq&&ardata==expected,"AFSM actual readback");
    tick();@(negedge clk);aread=0;tick();
 endtask
 task acmd(input [7:0] op,input [31:0] expected);
    awr(9,{aseq[23:0],op});aseq++;repeat(4)tick();ard(10,expected);ard(11,aseq-1);
 endtask
 task hrw(input logic rd_en,input [5:0] a,input [31:0] data,output [31:0] reply);
    integer waited;
    @(negedge hclk);haddr=a;hwdata=data;hread=rd_en;hwrite=!rd_en;#1;waited=0;
    while(hwait&&waited<2000)begin @(negedge hclk);#1;waited++;end
    ck(!hwait&&!h_fault,"actual ATB host CDC completes");reply=hrdata;
    @(posedge hclk);#1;hread=0;hwrite=0;
 endtask
 task wr(input [5:0] a,input [31:0] data);
    logic [31:0] ignored;
    if(direct)begin @(negedge clk);da=a;dw=1;dr=0;dd=data;tick();ck(!overlay_waitrequest,"direct device bus write");dw=0;end
    else hrw(0,a,data,ignored);
 endtask
 task rd(input [5:0] a,output [31:0] data);
    if(direct)begin @(negedge clk);da=a;dr=1;dw=0;#1;ck(!overlay_waitrequest,"direct device bus read");
       data=overlay_readdata;tick();dr=0;end
    else hrw(1,a,0,data);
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
    if(transactions%4096==0)acmd(2,1);
    if(transactions%32768==0)begin $display("PROGRESS %0d ATB transactions",transactions);$fflush();end
 endtask
 initial begin
    if(!$value$plusargs("rom=%s",path)||!$value$plusargs("digest=%h",expected_digest))$fatal;
    wrong=$test$plusargs("wrong");direct=$test$plusargs("direct");
    $readmemh(path,rom);repeat(5)tick();@(negedge clk);reset=0;board_ready=1;
    repeat(20)tick();ck(overlay_session_ready&&overlay_device_drained,"actual overlay CDC idle");
    ard(0,32'h4d534641);acmd(1,1);repeat(10)tick();ck(loader_lease,"actual CDC lease acquired");
    repeat(8)tick();ck(file_mode_ready,"stable source-only Hack+ mode qualifier");rd(0,val);ck(val==32'h41544232,"ATB2 marker");rd(2,val);ck(val==32'h41544f32,"ATO2 marker");
    command(1,0,0,0,0,0);
    command(2,8,0,0,expected_digest,0);
    for(integer i=0;i<90112;i++)command(3,0,17'(i),rom[i],0,0);
    ck(written_words==90112&&core_hold&&retired==0&&!rom_trusted,"writes alone cannot trust");
    for(integer i=0;i<90112;i++)command(4,0,17'(i),rom[i],0,rom[i]);
    ck(verified_words==90112&&loader_digest==expected_digest&&core_hold&&retired==0&&!rom_trusted,"readback hash alone cannot release");
    command(5,0,0,0,0,0);
    ck(image_ready&&published_pages==8&&core_hold&&rom_trusted==!wrong&&retired==0,"pinned trust at held publication");
    ck(core.file_candidate.rom_qualified==!wrong,"actual native top latched fresh trust while held");
    command(6,0,0,0,0,0);repeat(200)tick();
    ck(loader_phase==5,"typed RUN accepted");
    if(wrong)begin
        ck(core_hold&&!rom_trusted&&retired==0&&!owner_enabled,"different but internally verified image cannot run");acmd(3,2);
    end else begin
        ck(!core_hold&&rom_trusted&&retired>0,"real pinned native CPU retires");
        ck(afsb_quiescent&&afge_quiescent,"real independent STOP/drain witnesses");
        acmd(3,1);ck(management_access&&!owner_enabled,"manager authorized only after real drain");
        // Host publishes a fresh typed plan; no implicit grant.
        awr(4,123);awr(5,0);awr(6,1);awr(7,0);awr(8,7);acmd(4,1);
        ck(owner_enabled&&owner_boot==123&&owner_id==7&&!grant_active,"coherent owner enabled, no implicit AFGE grant");
        ard(12,123);ard(13,0);ard(14,1);ard(15,0);ard(16,7);
        acmd(6,1);ck(!owner_enabled&&!management_access,"typed manager withdrawal");
    end
    acmd(7,1);#1;ck(core_hold&&!rom_trusted&&!overlay_lease_request,"typed stop holds/revokes");
    repeat(10)tick();
    $display("PASS admin native wrong=%0d typed=%0d checks=%0d retires=%0d direct=%0d",wrong,transactions,checks,retired,direct);
    $finish;
 end
 initial begin #1500000000;$fatal(1,"timeout");end
endmodule
