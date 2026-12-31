`timescale 1ns/1ps
// Independent supervisor fixture, not physical boot/owner authority.
module tb_atlas_file_board_authority;
 logic adw_h_quiescent=0,adw_c_quiescent_host=0,document_quiescent=0,document_code_fault=0;
 wire document_code_policy;
 logic clk=0;always #5 clk=~clk;
 logic reset=1,board_ready=0,loader_lease=0,transport_hold=1;
 logic [3:0] phase=0;
 logic [255:0] digest=0;
 logic [4:0] load_cmd=0;
 logic image_ready=0,cpu_blocked=1,load_active=0,verify_pending=0,loader_fault=0;
 logic selector_fault=0,irq_fault=0,overlay_trap=0;
 logic [16:0] written_words=0,verified_words=0;
 logic [3:0] published_pages=0;
 logic trusted_manager_request=0,trusted_owner_request=0,trusted_owner_recovered=0;
 logic [63:0] trusted_owner_boot=0,trusted_owner_lease=0;
 logic [15:0] trusted_owner_id=0;
 logic afsb_quiescent=0,afge_quiescent=0;
 wire core_hold,rom_trusted,management_access,owner_enabled,owner_recovered;
 wire [63:0] owner_boot,owner_lease;
 wire [15:0] owner_id;
 localparam logic [255:0] PIN=256'h9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b;
 wire verified_pin_match=digest==PIN;
 atlas_file_board_authority dut(.*);
 integer checks=0;
 task tick;@(posedge clk);#1;endtask
 task ck(input logic yes,input string label);
   if(yes!==1'b1)$fatal(1,"%s",label);checks++;
 endtask
 task grant_fields(input logic[63:0] boot,lease,input logic[15:0] id);
   trusted_owner_boot=boot;trusted_owner_lease=lease;trusted_owner_id=id;trusted_owner_recovered=1;
 endtask
 task new_manager;
    @(negedge clk);trusted_manager_request=0;tick();
    @(negedge clk);trusted_manager_request=1;tick();
 endtask
 task new_owner;
    @(negedge clk);trusted_owner_request=0;tick();
    @(negedge clk);trusted_owner_request=1;tick();
 endtask
 task held_image;
    @(negedge clk);phase=4;digest=PIN;written_words=90112;verified_words=90112;published_pages=8;
    image_ready=1;cpu_blocked=1;transport_hold=1;loader_lease=1;
 endtask
 initial begin
    trusted_manager_request=1;trusted_owner_request=1;grant_fields(1,1,16'd7);
    repeat(2)tick();ck(core_hold&&!rom_trusted&&!management_access&&!owner_enabled,"reset must hold");
    @(negedge clk);reset=0;board_ready=1;afsb_quiescent=1;afge_quiescent=1;
    repeat(3)tick();ck(!management_access&&!owner_enabled,"stale held requests after reset denied");
    // Early manager pulse without both actual port drain witnesses is consumed.
    @(negedge clk);afge_quiescent=0;new_manager();ck(!management_access,"one drain insufficient");
    @(negedge clk);afge_quiescent=1;tick();ck(!management_access,"held denied request must not auto-grant");
    new_manager();ck(management_access&&!owner_enabled,"real management independent of file owner");
    // Correct count and image flags alone cannot certify a ROM.
    held_image();digest=PIN^256'h1;tick();ck(core_hold&&!rom_trusted,"wrong pin");
    @(negedge clk);phase=5;transport_hold=0;cpu_blocked=0;digest=PIN;tick();
    ck(core_hold&&!rom_trusted,"first digest observed after run must not approve");
    // A verified but short image cannot be accepted.
    held_image();published_pages=7;tick();ck(!rom_trusted,"short image");
    held_image();verified_words=90111;tick();ck(!rom_trusted,"incomplete verify");
    held_image();loader_fault=1;tick();ck(!rom_trusted,"loader fault");
    held_image();loader_fault=0;verify_pending=1;tick();ck(!rom_trusted,"pending verification");
    held_image();verify_pending=0;load_cmd=1;tick();ck(!rom_trusted,"load command active");
    held_image();load_cmd=0;cpu_blocked=0;tick();ck(!rom_trusted,"not independently held");
    held_image();tick();ck(rom_trusted&&core_hold,"pin rises while genuinely held");
    @(negedge clk);transport_hold=0;#1;ck(core_hold,"cannot release before RUNNING phase");
    @(negedge clk);phase=5;cpu_blocked=0;#1;ck(rom_trusted&&!core_hold,"actual verified run");tick();
    ck(!owner_enabled,"stale owner was not newly authorized");
    @(negedge clk);trusted_owner_request=0;tick();
    @(negedge clk);trusted_owner_request=1;trusted_owner_recovered=0;tick();ck(!owner_enabled,"no durable recovery attestation");
    @(negedge clk);trusted_owner_recovered=1;tick();ck(!owner_enabled,"held rejected owner cannot acquire later");
    @(negedge clk);afsb_quiescent=0;new_owner();ck(!owner_enabled,"both file windows must drain");
    @(negedge clk);afsb_quiescent=1;tick();ck(!owner_enabled,"late drain is not fresh grant");
    new_owner();ck(owner_enabled&&owner_recovered&&owner_boot==1&&owner_lease==1&&owner_id==7,"new exact owner admission");
    @(negedge clk);trusted_owner_id=8;#1;ck(!owner_enabled&&management_access,"field change revokes immediately, diagnostics remain");
    tick();@(negedge clk);trusted_owner_id=7;tick();ck(!owner_enabled,"restored stale fields must not regrant");
    new_owner();ck(!owner_enabled,"same lease replay denied");
    @(negedge clk);grant_fields(1,2,8);new_owner();ck(owner_enabled&&owner_id==8&&owner_lease==2,"fresh lease");
    @(negedge clk);trusted_owner_recovered=0;#1;ck(!owner_enabled&&!owner_recovered,"recovery loss immediate");tick();
    @(negedge clk);grant_fields(1,3,7);new_owner();ck(owner_enabled,"fresh recovered owner");
    // AFSB management revoke dominates an active owner immediately.
    @(negedge clk);trusted_manager_request=0;#1;ck(!management_access&&!owner_enabled,"management withdrawn");tick();
    @(negedge clk);afge_quiescent=0;trusted_manager_request=1;tick();ck(!management_access,"reconnect requires both drains");
    @(negedge clk);afge_quiescent=1;tick();ck(!management_access,"no late management grant");
    new_manager();ck(management_access&&!owner_enabled,"fresh management grant");
    @(negedge clk);grant_fields(1,4,0);new_owner();ck(!owner_enabled,"zero owner rejected");
    @(negedge clk);grant_fields(2,1,1);new_owner();ck(owner_enabled,"larger durable boot allowed");
    @(negedge clk);trusted_owner_request=0;tick();grant_fields(1,99,1);new_owner();ck(!owner_enabled,"lower boot rejected");
    // A correct digest does not survive overlay loss, even a one-cycle fault.
    @(negedge clk);grant_fields(2,2,1);new_owner();ck(owner_enabled,"second fresh owner");
    @(negedge clk);selector_fault=1;#1;ck(core_hold&&!rom_trusted&&!owner_enabled,"selector fault immediate");tick();
    @(negedge clk);selector_fault=0;tick();ck(core_hold&&!rom_trusted,"no restored pin in running phase");
    held_image();tick();ck(rom_trusted&&core_hold,"fresh held qualification");
    @(negedge clk);phase=5;transport_hold=0;cpu_blocked=0;tick();
    @(negedge clk);loader_lease=0;#1;ck(core_hold&&!rom_trusted&&!owner_enabled,"loader lease loss");tick();
    @(negedge clk);reset=1;tick();ck(core_hold&&!management_access&&!owner_enabled,"reset revoke");
    @(negedge clk);reset=0;loader_lease=1;tick();ck(core_hold&&!rom_trusted&&!management_access,"no stale reset resumption");
    $display("PASS %0d independent ROM/management/owner authority checks",checks);$finish;
 end
endmodule
