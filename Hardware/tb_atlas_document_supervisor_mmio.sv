`timescale 1ns/1ps
// Real board authority below the new candidate supervisor. Loader/store
// observations are test stimuli, not a physical HPS or FPGA.
module tb_atlas_document_supervisor_mmio #(parameter integer LIFETIME=0,PROFILE=1,TEST_HEARTBEAT_TICKS=2000,CONTINUITY=0,FAULT_KIND=0,PREARM_LOSS=0,HID=0,HID_BAD=0);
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
 logic adw_h_quiescent=0,adw_c_quiescent_host=0,document_quiescent=0,document_code_fault=0;
 logic native_owner_live=0,native_grant_active=0,native_armed=0;
 logic adw_h_nonce_fresh=0,adw_c_nonce_fresh_host=0;
`ifdef AFSM_DOCUMENT_STREAM
 // Device-side status stimulus for C-client test only; consume fixture
 // freshness when the actual independent board guard admits an owner.
 logic stream_reset_fresh=0,stream_owner_seen=0;
 wire document_reset_fresh;
 assign document_reset_fresh=stream_reset_fresh&&!owner_enabled&&!stream_owner_seen;
 always_ff @(posedge clk)begin
    if(reset)stream_owner_seen<=0;
    else if(owner_enabled)stream_owner_seen<=1;
 end
`else
 logic document_reset_fresh=0;
`endif
 logic manual=0,manual_manager=0,manual_owner=0;
 logic continuity_bus_reset=1,force_cpu_reset=0,force_host_reset=0,continuity_external_loss=0;
 wire continuity_host_reset=reset||continuity_bus_reset||force_host_reset;
 wire continuity_cpu_reset=reset||core_hold||force_cpu_reset;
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
 atlas_file_admin_window endpoint(.h_clk(clk),.reset(CONTINUITY?continuity_bus_reset:reset),
   .h_address(avs_address),.h_read(avs_read),.h_write(avs_write),
   .h_byteenable(avs_byteenable),.h_writedata(avs_writedata),
   .h_readdata(avs_readdata),.h_waitrequest(avs_waitrequest),
   .d_address(d_address),.d_read(d_read),.d_write(d_write),.d_byteenable(d_byteenable),
   .d_writedata(d_writedata),.d_readdata(d_readdata),.d_waitrequest(d_waitrequest),.d_reset(d_reset));
 atlas_file_supervisor_mmio #(.HEARTBEAT_TICKS(TEST_HEARTBEAT_TICKS),.DOCUMENT_PROFILE(PROFILE),.DOCUMENT_LIFETIME(LIFETIME),.DOCUMENT_CONTINUITY(CONTINUITY),.DOCUMENT_HID(HID)) dut(
   .reset(CONTINUITY?reset:d_reset),.avs_address(d_address),.avs_read(d_read),.avs_write(d_write),
   .avs_byteenable(d_byteenable),.avs_writedata(d_writedata),.avs_readdata(d_readdata),
   .avs_waitrequest(d_waitrequest),.*);
 atlas_file_board_authority #(.DOCUMENT_PROFILE(1)) guard(
 .clk(clk),.reset(reset),.board_ready(board_ready),.loader_lease(overlay_target_lease_valid&&overlay_lease_request),
 .transport_hold(transport_hold),.phase(loader_phase),.verified_pin_match(digest==256'he9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7),.load_cmd(load_cmd),
 .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
 .selector_fault(selector_fault),.irq_fault(irq_fault),.overlay_trap(overlay_trap),
 .written_words(written_words),.verified_words(verified_words),.published_pages(published_pages),
 .trusted_manager_request(manual?manual_manager:trusted_manager_request),.trusted_owner_request(manual?manual_owner:trusted_owner_request),
 .trusted_owner_recovered(manual?manual_owner:trusted_owner_recovered),.trusted_owner_boot(manual?64'd2:trusted_owner_boot),
 .trusted_owner_lease(manual?64'd1:trusted_owner_lease),.trusted_owner_id(manual?16'd7:trusted_owner_id),
 .afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),
 .adw_h_quiescent(adw_h_quiescent),.adw_c_quiescent_host(adw_c_quiescent_host),.document_quiescent(document_quiescent),.document_code_fault(document_code_fault),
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
   @(negedge clk);loader_phase=4;digest=256'he9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7;
   image_ready=1;written_words=90112;verified_words=90112;published_pages=8;
   tick();ck(rom_trusted&&core_hold,"actual guard verifies held image");
   @(negedge clk);loader_phase=5;transport_hold=0;cpu_blocked=0;
   tick();ck(rom_trusted&&!core_hold,"actual verified run");
 endtask
 task manager;
   @(negedge clk);afsb_quiescent=1;afge_quiescent=1;
   command(3,1);ck(management_access&&!owner_enabled,"actual manager grant");
 endtask
`ifdef AFSM_DOCUMENT_STREAM
 integer op,ai,rc;reg [31:0] data,reply;
 initial begin
   if(CONTINUITY)begin
      repeat(8)tick();restart();@(negedge clk);continuity_bus_reset=0;repeat(5)tick();
   end else restart();
   @(negedge clk);overlay_session_ready=1;overlay_device_drained=1;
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
       4:begin @(negedge clk);afsb_quiescent=data[0];afge_quiescent=data[1];
          adw_h_quiescent=data[2];adw_c_quiescent_host=data[3];document_quiescent=data[4];document_code_fault=data[5];tick();end
       5:repeat(2100)tick();
       6:begin @(negedge clk);selector_fault=1;tick();end
       7:$finish;
       8:begin @(negedge clk);
         adw_h_nonce_fresh=data[0];adw_c_nonce_fresh_host=data[1];stream_reset_fresh=data[2];
         native_owner_live=data[3];native_grant_active=data[4];native_armed=data[5];tick();
       end
       9:begin
         if(!CONTINUITY)$fatal(1,"continuity loss stimulus only in v4");
         @(negedge clk);#1;force_cpu_reset=1;#1;force_cpu_reset=0;repeat(3)tick();
       end
       default:$fatal(1,"bad fixture request");
     endcase
     $display("R %08x",reply);$fflush();
   end
 end
`elsif AFSM_CONTINUITY
 initial begin
   // A real common reset and CPU held by actual ROM authority. The
   // diagnostic conduit has separate reset from the AFSM service.
   repeat(8)tick();
   @(negedge clk);continuity_bus_reset=0;
   rd(20,32'h34474643,32'hffffffff);
   rd(21,32'h00000407,32'h0000048f); // joint assertion, not release/valid
   @(negedge clk);reset=0;board_ready=1;repeat(5)tick();
   rd(1,HID?5:4,32'hffffffff);
   if(HID)begin rd(23,32'h35444948,32'hffffffff);rd(24,0,32'hffffffff);wr(25,65,15);rd(30,2,32'hffffffff);ck(hid_key==0,"HID before ROM trust denied");end
   else rd(23,0,32'hffffffff);
   claim(); // CPU is still held; bootstrap must not require arm.
   rd(21,32'h00000407,32'h0000048f);
   wr(22,32'h344d5241,15); // too early: cannot arm by stale request
   rd(21,0,32'h000000a0);
   // Hold an old write across RUN, release, nonce/drain readiness.
   @(negedge clk);avs_address=22;avs_writedata=32'h344d5241;avs_write=1;
   run_image();
   @(negedge clk);afsb_quiescent=1;afge_quiescent=1;adw_h_quiescent=1;
   adw_c_quiescent_host=1;document_quiescent=1;adw_h_nonce_fresh=1;
   adw_c_nonce_fresh_host=1;document_reset_fresh=1;
   repeat(10)tick();
   @(negedge clk);avs_write=0;repeat(3)tick();
   rd(21,32'h0000011f,32'h000001ff);
   if(PREARM_LOSS)begin
      @(negedge clk);#1;continuity_external_loss=1;#1;continuity_external_loss=0;#1;
      ck(!overlay_lease_request&&!management_access,"loss before arm permanently fences bootstrap");
      repeat(3)tick();wr(22,32'h344d5241,15);
      rd(21,32'h00000040,32'h000000c0);
      $display("PASS %0d AFSM v4 pre-arm loss checks",checks);$finish;
   end
   command(3,2);ck(!management_access&&!owner_enabled,"manager denied without explicit continuity arm");
   wr(22,32'h344d5241,3);rd(21,0,32'h000000a0);
   wr(22,32'h344d5240,15);rd(21,0,32'h000000a0);
   @(negedge clk);adw_c_nonce_fresh_host=0;wr(22,32'h344d5241,15);rd(21,0,32'h000000a0);
   // Even after the idle witness, a denied write held until the
   // last missing nonce appears must not be reinterpreted as new.
   @(negedge clk);avs_address=22;avs_writedata=32'h344d5241;avs_write=1;
   repeat(3)tick();@(negedge clk);adw_c_nonce_fresh_host=1;repeat(5)tick();
   @(negedge clk);avs_write=0;repeat(2)tick();rd(21,0,32'h000000a0);
   wr(22,32'h344d5241,15);repeat(2)tick();
   rd(21,32'h000001bf,32'h000001ff);
   if(HID)begin
      repeat(6)tick();rd(24,1,32'hf);rd(28,1,32'hffffffff);
      wr(25,65,15);ck(hid_key==0,"HID staging has no effect");wr(27,32'h101,15);rd(30,1,32'hffffffff);ck(hid_key==65,"typed HID after ROM trust/continuity before file manager");
      wr(26,32'ha6880401,15);wr(27,32'h202,15);rd(30,1,32'hffffffff);ck(hid_mouse_valid&&hid_mouse_packed==32'ha6880401&&hid_mouse_sequence==1,"atomic pointer via real AFSM window");
      if(HID_BAD)begin wr(25,32'h10041,15);wr(27,32'h301,15);rd(24,2,32'hf);ck(hid_key==0&&!hid_mouse_valid,"malformed HID neutralizes only HID");end
   end
   manager();stage(1,1,7);command(4,1);ck(owner_enabled&&management_access,"armed manager and owner actual authority");
   // A sub-cycle native CPU reset must drop the authority before any
   // subsequent edge, and permanently fence this FPGA configuration.
   @(negedge clk);#1;
   case(FAULT_KIND)
       0:force_cpu_reset=1;
       1:force_host_reset=1;
       2:continuity_external_loss=1;
       default:$fatal(1,"unknown fault kind");
   endcase
   #0;
   ck(!trusted_manager_request&&!trusted_owner_request&&!management_access&&!owner_enabled,"raw clock-between-edge reset immediately fences manager/owner");
   if(HID)ck(hid_key==0&&!hid_mouse_valid,"raw continuity loss neutralizes HID immediately");
   #1;force_cpu_reset=0;force_host_reset=0;continuity_external_loss=0;#1;ck(!owner_enabled&&!trusted_owner_request&&!overlay_lease_request,"loss cannot restore owner or loader even before next edge");
   repeat(3)tick();rd(21,32'h00000040,32'h000000c0);
   ck(!overlay_lease_request&&core_hold,"sticky loss drops loader and holds CPU without combinational loop");
   // AFSM reset is NOT a guard reset. The status has zero service wait
   // while the actual bus itself is not in reset.
   @(negedge clk);reset=1;repeat(3)tick();
   rd(20,32'h34474643,32'hffffffff);rd(21,32'h00000040,32'h000000c0);
   @(negedge clk);reset=0;repeat(5)tick();
   wr(22,32'h344d5241,15);rd(21,32'h00000040,32'h000000c0);
   rd(10,4,32'hffffffff);ck(!overlay_lease_request&&!management_access&&!owner_enabled,"service reset cannot restore lost lifetime");
   // Actual bus reset still prevents the separate status observation.
   @(negedge clk);continuity_bus_reset=1;avs_address=20;avs_read=1;#1;
   ck(avs_waitrequest&&avs_readdata==0,"cannot read physical conduit under its actual reset");
   @(negedge clk);continuity_bus_reset=0;avs_read=0;repeat(3)tick();
   rd(21,32'h00000040,32'h000000c0);
   $display("PASS %0d AFSM v%0d continuity integration checks",checks,HID?5:4);$finish;
 end
`else
 initial begin
   restart();
   if((LIFETIME!=0&&(LIFETIME!=1||PROFILE!=1))||(CONTINUITY!=0&&(CONTINUITY!=1||LIFETIME!=1||PROFILE!=1)))begin
      @(negedge clk);avs_address=1;avs_read=1;#1;
      ck(avs_waitrequest&&avs_readdata==0&&!overlay_lease_request&&!trusted_manager_request&&!trusted_owner_request,"invalid lifetime profile remains disabled");
      avs_read=0;avs_address=9;avs_writedata=32'h101;avs_write=1;repeat(4)tick();
      ck(avs_waitrequest&&!overlay_lease_request,"invalid profile cannot admit loader");avs_write=0;
      $display("PASS invalid lifetime profile blocked %0d checks",checks);$finish;
   end
   rd(0,32'h4d534641,32'hffffffff);rd(1,LIFETIME==1?3:2,32'hffffffff);rd(18,0,32'hffffffff);
   // All three status sources distinct, read-only, no inferred reset proof.
   @(negedge clk);adw_h_nonce_fresh=1;rd(19,LIFETIME==1?9:0,32'hffffffff);
   @(negedge clk);adw_h_nonce_fresh=0;adw_c_nonce_fresh_host=1;rd(19,LIFETIME==1?10:0,32'hffffffff);
   @(negedge clk);adw_h_nonce_fresh=1;document_reset_fresh=1;rd(19,LIFETIME==1?15:0,32'hffffffff);
   @(negedge clk);adw_h_nonce_fresh=0;adw_c_nonce_fresh_host=0;rd(19,LIFETIME==1?12:0,32'hffffffff);
   @(negedge clk);adw_h_nonce_fresh=0;adw_c_nonce_fresh_host=0;document_reset_fresh=0;
   // A reset observation cannot manufacture withdrawal.
   @(negedge clk);native_owner_live=1;rd(19,0,32'hffffffff);
   @(negedge clk);native_owner_live=0;native_grant_active=1;rd(19,0,32'hffffffff);
   @(negedge clk);native_grant_active=0;native_armed=1;rd(19,0,32'hffffffff);
   @(negedge clk);native_armed=0;rd(19,LIFETIME==1?8:0,32'hffffffff);
   if(LIFETIME==1)begin
      wr(19,15,15);rd(10,3,32'hffffffff);ck(!trusted_owner_request&&!trusted_manager_request,"word 19 write is malformed, not authority");
      restart();
   end
   claim();run_image();
   @(negedge clk);afsb_quiescent=1;afge_quiescent=1;adw_h_quiescent=1;adw_c_quiescent_host=0;document_quiescent=1;
   command(3,2);ck(!management_access&&!owner_enabled,"ADW CPU side missing despite composite assertion");rd(18,5,32'hffffffff);
   @(negedge clk);adw_h_quiescent=0;adw_c_quiescent_host=1;command(3,2);ck(!management_access,"ADW HPS side missing");rd(18,6,32'hffffffff);
   @(negedge clk);adw_h_quiescent=1;document_quiescent=0;command(3,2);ck(!management_access,"ADW composite drain missing");rd(18,3,32'hffffffff);
   @(negedge clk);document_quiescent=1;repeat(4)tick();ck(!management_access,"late third drain is not a request");rd(18,7,32'hffffffff);
   manager();
   stage(1,1,7);@(negedge clk);adw_c_quiescent_host=0;command(4,2);ck(!owner_enabled,"third drain required at owner admission");
   @(negedge clk);adw_c_quiescent_host=1;repeat(3)tick();ck(!owner_enabled,"late drain cannot resurrect owner");
   stage(1,1,7);command(4,1);ck(owner_enabled&&owner_recovered&&owner_lease==1,"actual owner admitted");rd(19,0,32'hffffffff);
   @(negedge clk);document_code_fault=1;#1;ck(!owner_enabled&&management_access&&rom_trusted,"code fault revokes owner immediately but leaves diagnostics");
   tick();rd(18,15,32'hffffffff);ck(!trusted_owner_request&&!owner_enabled,"provider withdraws code-faulted owner");
   @(negedge clk);document_code_fault=0;repeat(4)tick();ck(!owner_enabled,"code fault restoration cannot regrant");
   stage(1,1,7);command(4,2);ck(!owner_enabled,"old lease denied");
   stage(1,2,7);command(4,1);ck(owner_enabled&&owner_lease==2,"fresh lease after actual drains");
   command(5,1);ck(!owner_enabled&&management_access,"owner stop preserves privileged readback");rd(19,LIFETIME==1?8:0,32'hffffffff);
   // Supervisor request in flight is not withdrawal, even before the
   // independent guard sees the edge. A declined request later drains.
   if(LIFETIME==1)begin
      @(negedge clk);manual=1;manual_manager=1;manual_owner=0;tick();
      stage(1,3,7);wr(9,{seq[23:0],8'd4},15);seq++;
      rd(19,0,32'hffffffff);
      repeat(3)tick();rd(19,8,32'hffffffff);
      @(negedge clk);manual=0;tick();
   end
   command(6,1);ck(!management_access&&overlay_lease_request,"manager stop preserves loader");
   // Exercise the guard independently of AFSM: misbehaving provider
   // cannot acquire either capability by omitting one third-port drain.
   @(negedge clk);manual=1;manual_manager=0;manual_owner=0;tick();
   for(integer i=0;i<3;i++)begin
     @(negedge clk);adw_h_quiescent=i!=0;adw_c_quiescent_host=i!=1;document_quiescent=i!=2;manual_manager=1;
     repeat(2)tick();ck(!management_access,"independent guard denies manager on missing drain");
     @(negedge clk);adw_h_quiescent=1;adw_c_quiescent_host=1;document_quiescent=1;repeat(2)tick();ck(!management_access,"independent guard denies late drain");
     @(negedge clk);manual_manager=0;repeat(2)tick();
   end
   @(negedge clk);manual_manager=1;repeat(2)tick();ck(management_access,"independent guard admits manager at full drain");
   for(integer i=0;i<3;i++)begin
     @(negedge clk);adw_h_quiescent=i!=0;adw_c_quiescent_host=i!=1;document_quiescent=i!=2;manual_owner=1;
     repeat(2)tick();ck(!owner_enabled,"independent guard denies owner on missing drain");
     @(negedge clk);adw_h_quiescent=1;adw_c_quiescent_host=1;document_quiescent=1;repeat(2)tick();ck(!owner_enabled,"independent guard denies late owner drain");
     @(negedge clk);manual_owner=0;repeat(2)tick();
   end
   @(negedge clk);manual_owner=1;repeat(2)tick();ck(owner_enabled,"independent guard admits owner at full drain");rd(19,0,32'hffffffff);
   @(negedge clk);document_code_fault=1;#1;ck(!owner_enabled,"independent guard code fault fail closed");
   repeat(2)tick();@(negedge clk);document_code_fault=0;repeat(2)tick();ck(!owner_enabled,"independent guard fault cannot resurrect owner");

   $display("PASS document AFSM v%0d actual authority third-drain/status %0d checks",LIFETIME==1?3:2,checks);$finish;
 end
`endif
endmodule
