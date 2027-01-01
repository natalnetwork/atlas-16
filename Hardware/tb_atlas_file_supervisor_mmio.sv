`timescale 1ns/1ps
// Real board authority below the new candidate supervisor. Loader/store
// observations are test stimuli, not a physical HPS or FPGA.
module tb_atlas_file_supervisor_mmio;
 logic adw_h_quiescent=0,adw_c_quiescent_host=0,document_quiescent=0,document_code_fault=0;
 wire document_code_policy;
 logic adw_h_nonce_fresh=1,adw_c_nonce_fresh_host=1,document_reset_fresh=1;
 logic continuity_host_reset=0,continuity_cpu_reset=0,continuity_external_loss=0,continuity_bus_reset=0;
 logic clk=0;always #5 clk=~clk;
 logic reset=1,board_ready=0;
 logic overlay_session_ready=0,overlay_target_lease_valid=0,overlay_device_drained=0;
 logic [3:0] loader_phase=0;
 logic [255:0] digest=0;
 logic transport_hold=1,image_ready=0,cpu_blocked=1,load_active=0,verify_pending=0,loader_fault=0;
 logic selector_fault=0,irq_fault=0,overlay_trap=0;
 logic [4:0] load_cmd=0;
 logic [16:0] written_words=0,verified_words=0;
 logic [3:0] published_pages=0;
 logic afsb_quiescent=0,afge_quiescent=0;
 logic native_owner_live=0,native_grant_active=0,native_armed=0;
 wire rom_trusted,core_hold,management_access,owner_enabled,owner_recovered;
 wire [63:0] owner_boot,owner_lease;
 wire [15:0] owner_id;
 wire overlay_lease_request,trusted_manager_request,trusted_owner_request,trusted_owner_recovered;
 wire [63:0] trusted_owner_boot,trusted_owner_lease;
 wire [15:0] trusted_owner_id;
 logic [4:0] avs_address=0;
 logic avs_read=0,avs_write=0;
 logic [3:0] avs_byteenable=15;
 logic [31:0] avs_writedata=0;
 wire [31:0] avs_readdata;
 wire avs_waitrequest;
 wire [15:0] hid_key;wire [31:0] hid_mouse_packed;wire [13:0] hid_mouse_sequence;wire hid_mouse_valid;
 wire [4:0] d_address;wire d_read,d_write,d_waitrequest,d_reset;
 wire [3:0] d_byteenable;wire [31:0] d_writedata,d_readdata;
 atlas_file_admin_window endpoint(.h_clk(clk),.reset(reset),
   .h_address(avs_address),.h_read(avs_read),.h_write(avs_write),
   .h_byteenable(avs_byteenable),.h_writedata(avs_writedata),
   .h_readdata(avs_readdata),.h_waitrequest(avs_waitrequest),
   .d_address(d_address),.d_read(d_read),.d_write(d_write),.d_byteenable(d_byteenable),
   .d_writedata(d_writedata),.d_readdata(d_readdata),.d_waitrequest(d_waitrequest),.d_reset(d_reset));
 atlas_file_supervisor_mmio #(
`ifdef AFSM_STREAM
   .HEARTBEAT_TICKS(2000)
`else
   .HEARTBEAT_TICKS(160)
`endif
 ) dut(
   .reset(d_reset),.avs_address(d_address),.avs_read(d_read),.avs_write(d_write),
   .avs_byteenable(d_byteenable),.avs_writedata(d_writedata),.avs_readdata(d_readdata),
   .avs_waitrequest(d_waitrequest),.*);
 atlas_file_board_authority guard(
 .clk(clk),.reset(reset),.board_ready(board_ready),.loader_lease(overlay_target_lease_valid&&overlay_lease_request),
 .transport_hold(transport_hold),.phase(loader_phase),.verified_pin_match(digest==256'h9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b),.load_cmd(load_cmd),
 .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
 .selector_fault(selector_fault),.irq_fault(irq_fault),.overlay_trap(overlay_trap),
 .written_words(written_words),.verified_words(verified_words),.published_pages(published_pages),
 .trusted_manager_request(trusted_manager_request),.trusted_owner_request(trusted_owner_request),
 .trusted_owner_recovered(trusted_owner_recovered),.trusted_owner_boot(trusted_owner_boot),
 .trusted_owner_lease(trusted_owner_lease),.trusted_owner_id(trusted_owner_id),
 .afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),
 .core_hold(core_hold),.rom_trusted(rom_trusted),.management_access(management_access),.owner_enabled(owner_enabled),
 .owner_recovered(owner_recovered),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id));
 integer checks=0;integer seq=1;
 task tick;@(posedge clk);#1;endtask
 task ck(input logic yes,input string label);
   if(yes!==1'b1)$fatal(1,"%s",label);checks++;
 endtask
 task wr(input [4:0] a,input [31:0] d,input [3:0] b);
   @(negedge clk);avs_address=a;avs_writedata=d;avs_byteenable=b;avs_write=1;#1;
   ck(!avs_waitrequest,"write accepted");tick();
   @(negedge clk);avs_write=0;avs_byteenable=15;tick();
 endtask
 task rd(input [4:0] a,input [31:0] want,input [31:0] mask);
   @(negedge clk);avs_address=a;avs_read=1;#1;
   ck(!avs_waitrequest&&(avs_readdata&mask)==want,$sformatf("read %0d saw %08x expected %08x mask %08x",a,avs_readdata,want,mask));
   tick();@(negedge clk);avs_read=0;tick();
 endtask
 task command(input [7:0] code,input [31:0] result);
   wr(9,{seq[23:0],code},15);seq++;repeat(3)tick();
   rd(10,result,32'hffffffff);rd(11,seq-1,32'hffffffff);
 endtask
 task stage(input [63:0] b,l,input [31:0] id);
   wr(4,b[31:0],15);wr(5,b[63:32],15);wr(6,l[31:0],15);wr(7,l[63:32],15);wr(8,id,15);
 endtask
 task restart;
   @(negedge clk);reset=1;board_ready=0;overlay_session_ready=0;overlay_target_lease_valid=0;
   overlay_device_drained=0;loader_phase=0;digest=0;transport_hold=1;image_ready=0;cpu_blocked=1;
   written_words=0;verified_words=0;published_pages=0;afsb_quiescent=0;afge_quiescent=0;
   native_owner_live=0;native_grant_active=0;native_armed=0;avs_write=0;avs_read=0;seq=1;
   repeat(3)tick();@(negedge clk);reset=0;board_ready=1;repeat(3)tick();
 endtask
 task claim;
   @(negedge clk);overlay_session_ready=1;overlay_device_drained=1;
   command(1,1);ck(overlay_lease_request&&!management_access&&core_hold,"claim only loader");
   @(negedge clk);overlay_target_lease_valid=1;tick();
 endtask
 task run_image;
   @(negedge clk);loader_phase=4;digest=256'h9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b;
   image_ready=1;written_words=90112;verified_words=90112;published_pages=8;
   tick();ck(rom_trusted&&core_hold,"actual guard verifies held image");
   @(negedge clk);loader_phase=5;transport_hold=0;cpu_blocked=0;
   tick();ck(rom_trusted&&!core_hold,"actual verified run");
 endtask
 task manager;
   @(negedge clk);afsb_quiescent=1;afge_quiescent=1;
   command(3,1);ck(management_access&&!owner_enabled,"actual manager grant");
 endtask
`ifdef AFSM_STREAM
 integer op,ai,rc;reg [31:0] data,reply;
 initial begin
   restart();@(negedge clk);overlay_session_ready=1;overlay_device_drained=1;
   afsb_quiescent=1;afge_quiescent=1;tick();
   $display("READY");$fflush();
   forever begin
     rc=$fscanf(32'h80000000,"%d %d %h",op,ai,data);
     if(rc!=3)$finish;
     reply=0;
     case(op)
       1:begin @(negedge clk);avs_address=5'(ai);avs_read=1;#1;
         if(avs_waitrequest)$fatal(1,"stream read stalled");reply=avs_readdata;tick();
         @(negedge clk);avs_read=0;tick();end
       2:begin wr(5'(ai),data,15);begin
         @(negedge clk);overlay_target_lease_valid=overlay_lease_request;tick();end end
       3:run_image();
       4:begin @(negedge clk);afsb_quiescent=data[0];afge_quiescent=data[1];tick();end
       5:repeat(2100)tick();
       6:begin @(negedge clk);selector_fault=1;tick();end
       7:$finish;
       default:$fatal(1,"bad fixture request");
     endcase
     $display("R %08x",reply);$fflush();
   end
 end
`else
 initial begin
   restart();rd(0,32'h4d534641,32'hffffffff);rd(1,1,32'hffffffff);rd(19,0,32'hffffffff);rd(3,1,32'hffffffff);
   command(1,2);ck(!overlay_lease_request,"loader not ready");
   claim();@(negedge clk);afsb_quiescent=1;afge_quiescent=1;command(3,2);ck(!management_access,"no manager before verified RUN");
   run_image();
   @(negedge clk);afsb_quiescent=1;afge_quiescent=0;
   command(3,2);ck(!trusted_manager_request,"one drain insufficient");
   @(negedge clk);afge_quiescent=1;repeat(4)tick();ck(!management_access,"late drain not a grant");
   manager();command(2,1);
   wr(4,1,15);command(4,2);ck(!trusted_owner_request,"partial stage rejected");
   stage(1,1,7);command(4,1);ck(owner_enabled&&owner_recovered&&owner_id==7,"owner actually granted");
   rd(12,1,32'hffffffff);rd(13,0,32'hffffffff);rd(14,1,32'hffffffff);rd(15,0,32'hffffffff);rd(16,7,32'hffffffff);
   command(5,1);ck(!owner_enabled&&management_access,"owner released; manager retained");
   stage(1,1,7);command(4,2);ck(!owner_enabled,"same lease replay");
   stage(1,2,7);command(4,1);ck(owner_enabled&&owner_lease==2,"fresh lease");
   command(6,1);ck(!management_access&&!owner_enabled&&overlay_lease_request,"manager stop preserves loader");
   command(2,1);manager();stage(2,1,9);command(4,1);ck(owner_enabled&&owner_boot==2,"new durable boot");
   @(negedge clk);overlay_target_lease_valid=0;#1;ck(!owner_enabled&&core_hold,"loss immediate");
   tick();@(negedge clk);overlay_target_lease_valid=1;repeat(3)tick();ck(!overlay_lease_request&&!trusted_manager_request&&!owner_enabled,"loss latched");
   rd(10,4,32'hffffffff);
   restart();claim();run_image();manager();command(2,1);
   repeat(165)tick();ck(!overlay_lease_request&&!management_access&&core_hold,"heartbeat expires");
   rd(10,4,32'hffffffff);
   restart();claim();command(2,1);wr(9,{24'(seq-1),8'd2},15);
   ck(!overlay_lease_request&&core_hold,"sequence replay stops loader");rd(10,3,32'hffffffff);
   restart();claim();wr(9,{seq[23:0],8'd2},3);ck(!overlay_lease_request,"partial strobe fences");rd(10,3,32'hffffffff);
   restart();claim();run_image();manager();stage(1,1,7);command(4,1);
   wr(8,8,15);ck(!owner_enabled&&!overlay_lease_request,"active owner fields cannot be rewritten");
   restart();claim();@(negedge clk);overlay_target_lease_valid=0;tick();
   @(negedge clk);overlay_target_lease_valid=1;tick();ck(!overlay_lease_request,"loader lease loss before RUN latched");
   restart();claim();@(negedge clk);board_ready=0;tick();
   @(negedge clk);board_ready=1;tick();ck(!overlay_lease_request,"board-ready loss before RUN latched");
   restart();claim();command(7,1);ck(!overlay_lease_request&&core_hold,"explicit stop-all");
   command(1,2);ck(!overlay_lease_request,"stop cannot regrant");
   // No stale bus write may cross reset. Actual idle is required.
   restart();@(negedge clk);reset=1;avs_write=1;avs_address=9;avs_writedata=32'h00000101;
   repeat(3)tick();ck(d_reset&&!d_write&&!d_read&&d_byteenable==0&&avs_waitrequest,"conduit reset gates both directions");@(negedge clk);reset=0;overlay_session_ready=1;overlay_device_drained=1;
   repeat(3)tick();ck(avs_waitrequest&&!overlay_lease_request,"held command after reset denied");
   @(negedge clk);avs_write=0;repeat(2)tick();rd(3,1,32'hffffffff);claim();
   run_image();manager();command(2,1);
   stage(1,1,32'h00010007);command(4,2);ck(!owner_enabled,"noncanonical owner word");
   stage(1,1,7);command(2,1);wr(4,1,15);command(4,2);ck(!owner_enabled,"heartbeat discards prior staging");
   stage(1,1,7);@(negedge clk);native_grant_active=1;command(4,2);
   ck(!owner_enabled,"native active grant excludes owner");
   @(negedge clk);native_grant_active=0;stage(1,1,7);command(4,1);
   rd(2,32'h000000c0,32'h000000c0);ck(owner_enabled,"status reads actual enabled owner");
   @(negedge clk);selector_fault=1;#1;ck(!owner_enabled&&core_hold,"guard loses trust immediately");
   tick();@(negedge clk);selector_fault=0;repeat(3)tick();ck(!overlay_lease_request&&!owner_enabled,"lost run sticky");
   rd(10,4,32'hffffffff);
   restart();claim();wr(0,32'hffffffff,15);ck(!overlay_lease_request,"read-only register not authority");
   restart();claim();wr(9,{seq[23:0],8'hff},15);ck(!overlay_lease_request,"unknown opcode fences");
   restart();claim();run_image();manager();stage(1,1,7);command(4,1);
   @(negedge clk);board_ready=0;#1;ck(!trusted_manager_request&&!trusted_owner_request&&!overlay_lease_request,"board-ready loss immediate");
   tick();@(negedge clk);board_ready=1;repeat(3)tick();ck(!overlay_lease_request,"board-ready loss not restored");
   $display("PASS %0d AFSM actual authority/MMIO checks",checks);$finish;
 end
`endif
endmodule
