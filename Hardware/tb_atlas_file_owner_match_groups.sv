`timescale 1ns/1ps
// The full identity equality remains combinational, fail-closed and exact.
// Exercise every bit of both live identities and every retained group.
module tb_atlas_file_owner_match_groups;
 logic adw_h_quiescent=0,adw_c_quiescent_host=0,document_quiescent=0,document_code_fault=0;
 wire document_code_policy;
 logic clk=0;always #5 clk=~clk;
 logic reset=1,board_ready=0,loader_lease=0,transport_hold=1;
 logic [3:0] phase=0;
 logic verified_pin_match=0;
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
 atlas_file_board_authority guard(.*);
 // Real supervisor combinational matcher is fed by this independently
 // observed identity; its registered trusted fields are zero after reset.
 wire [63:0] sup_boot,sup_lease;
 wire [15:0] sup_id;
 logic [143:0] observed=0;
 atlas_file_supervisor_mmio #(.HEARTBEAT_TICKS(160)) sup(
  .clk(clk),.reset(reset),.board_ready(board_ready),
  .overlay_session_ready(1'b0),.overlay_target_lease_valid(1'b0),.overlay_device_drained(1'b0),
  .rom_trusted(1'b0),.core_hold(1'b1),.management_access(1'b0),.owner_enabled(1'b0),
  .loader_phase(4'b0),.afsb_quiescent(1'b0),.afge_quiescent(1'b0),
  .native_owner_live(1'b0),.native_grant_active(1'b0),.native_armed(1'b0),
  .owner_boot(observed[143:80]),.owner_lease(observed[79:16]),.owner_id(observed[15:0]),
  .avs_address(5'b0),.avs_read(1'b0),.avs_write(1'b0),.avs_byteenable(4'hf),.avs_writedata(32'b0),
  .avs_readdata(),.avs_waitrequest(),.overlay_lease_request(),.trusted_manager_request(),
  .trusted_owner_request(),.trusted_owner_recovered(),.trusted_owner_boot(sup_boot),
  .trusted_owner_lease(sup_lease),.trusted_owner_id(sup_id)
 );
 localparam logic [143:0] ID={64'h1234_5678_9abc_def0,64'hfedc_ba98_7654_3210,16'h80aa};
 integer checks=0,truth_checks=0;
 logic [143:0] probe_requested=0,probe_observed=0;
 wire [63:0] probe_ob=probe_observed[143:80],probe_ol=probe_observed[79:16];
 wire [15:0] probe_oi=probe_observed[15:0];
 wire [63:0] probe_rb=probe_requested[143:80],probe_rl=probe_requested[79:16];
 wire [15:0] probe_ri=probe_requested[15:0];
 task tick;@(posedge clk);#1;endtask
 task ck(input logic yes,input string label);
    if(yes!==1'b1)$fatal(1,"%s checks=%0d",label,checks);
    checks++;
 endtask
 task set_id(input logic [143:0] value);
    {trusted_owner_boot,trusted_owner_lease,trusted_owner_id}=value;
 endtask
 task admit;
    @(negedge clk);reset=1;board_ready=0;trusted_manager_request=0;trusted_owner_request=0;
    trusted_owner_recovered=0;phase=0;transport_hold=1;cpu_blocked=1;image_ready=0;loader_lease=0;
    verified_pin_match=0;observed=0;tick();
    @(negedge clk);reset=0;board_ready=1;loader_lease=1;phase=4;verified_pin_match=1;image_ready=1;
    written_words=90112;verified_words=90112;published_pages=8;
    afsb_quiescent=1;afge_quiescent=1;tick();
    @(negedge clk);phase=5;transport_hold=0;cpu_blocked=0;trusted_manager_request=1;tick();
    @(negedge clk);set_id(ID);trusted_owner_recovered=1;tick();
    @(negedge clk);trusted_owner_request=1;tick();
    ck(owner_enabled&&owner_recovered,"grant accepted");
    ck({owner_boot,owner_lease,owner_id}==ID,"exact readback");
    ck(guard.owner_match_groups==24'hffffff&&guard.fields_equal,"24 exact chunks");
    ck(sup.owner_match_groups==24'hffffff&&sup.owner_matches,"supervisor equal fields");
 endtask
 initial begin
    for(integer i=0;i<144;i++)begin
        admit();
        @(negedge clk);set_id(ID^(144'd1<<i));observed=144'd1<<i;#1;
        ck(guard.owner_match_groups==(24'hffffff^(24'd1<<(i/6))),"guard changed chunk");
        ck(sup.owner_match_groups==(24'hffffff^(24'd1<<(i/6))),"provider changed chunk");
        ck(!sup.owner_matches,"provider mismatch");
        ck(!guard.fields_equal&&!owner_enabled&&!owner_recovered,"immediate revoke before clock");
        tick();@(negedge clk);set_id(ID);observed=0;#1;
        ck(guard.fields_equal&&sup.owner_matches&&!owner_enabled,"restored data cannot regrant");
        tick();ck(!owner_enabled,"later clock does not resurrect");
    end
    $display("PASS %0d complete grouped identity bit/revoke checks",checks);
    // Independent check of each local comparator truth table. Force the
    // observed/registered identities only in this testbench; the actual
    // grant/revoke protocol above is never bypassed by production RTL.
    @(negedge clk);reset=1;board_ready=0;tick();
    force guard.owner_boot=probe_ob;
    force guard.owner_lease=probe_ol;
    force guard.owner_id=probe_oi;
    force sup.trusted_owner_boot=probe_rb;
    force sup.trusted_owner_lease=probe_rl;
    force sup.trusted_owner_id=probe_ri;
    for(integer g=0;g<24;g++)begin
        for(integer a=0;a<64;a++)begin
            for(integer b=0;b<64;b++)begin
                probe_requested=ID;probe_observed=ID;
                probe_requested[6*g+:6]=6'(a);probe_observed[6*g+:6]=6'(b);
                set_id(probe_requested);observed=probe_observed;#1;
                if(guard.owner_match_groups[g] !== (a==b) ||
                   sup.owner_match_groups[g] !== (a==b) ||
                   guard.fields_equal !== (probe_requested==probe_observed) ||
                   sup.owner_matches !== (probe_requested==probe_observed))
                    $fatal(1,"truth table mismatch group=%0d a=%0d b=%0d",g,a,b);
                truth_checks+=4;
            end
        end
    end
    release guard.owner_boot;release guard.owner_lease;release guard.owner_id;
    release sup.trusted_owner_boot;release sup.trusted_owner_lease;release sup.trusted_owner_id;
    $display("PASS %0d independent local comparator truth-table checks",truth_checks);
    $finish;
 end
endmodule
