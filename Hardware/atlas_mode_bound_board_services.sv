// Optional source-only composition: Native ATB2 register endpoint and
// independent Classic typed endpoint share one SHA/readback engine.
// No Qsys address or trusted HPS lease/pin producer is assigned here.
// Existing fitted atlas_file_board_services remains unchanged.
module atlas_mode_bound_board_services #(
 parameter logic [255:0] NATIVE_SHA=0,
 parameter integer DOCUMENT_PROFILE=1
)(
 input logic clk,reset,board_ready,classic_mode,native_lease,classic_lease,
 input logic [255:0] classic_trusted_digest,
 input logic [5:0] overlay_address,
 input logic overlay_read,overlay_write,
 input logic [3:0] overlay_byteenable,
 input logic [31:0] overlay_writedata,
 output wire [31:0] overlay_readdata,
 output wire overlay_waitrequest,
 input logic classic_req_valid,
 output wire classic_req_ready,
 input logic [3:0] classic_req_opcode,
 input logic [31:0] classic_req_epoch,classic_req_sequence,
 input logic [3:0] classic_req_pages,
 input logic [16:0] classic_req_address,
 input logic [15:0] classic_req_word,
 input logic [255:0] classic_req_digest,
 output wire classic_rsp_valid,
 input logic classic_rsp_ready,
 output wire [31:0] classic_rsp_epoch,classic_rsp_sequence,
 output wire [3:0] classic_rsp_code,
 output wire [15:0] classic_rsp_word,
 output wire [31:0] classic_capability,classic_current_epoch,classic_next_sequence,
 output wire [3:0] classic_phase,
 output wire [255:0] classic_verified_digest,
 output wire classic_verified_pin_match,native_session_active,classic_session_active,
 input logic trusted_manager_request,trusted_owner_request,trusted_owner_recovered,
 input logic [63:0] trusted_owner_boot,trusted_owner_lease,
 input logic [15:0] trusted_owner_id,
 input logic afsb_quiescent,afge_quiescent,adw_h_quiescent,adw_c_quiescent_host,document_quiescent,document_code_fault,
 output wire native_core_hold,native_rom_trusted,classic_core_hold,classic_rom_trusted,
 output wire management_access,owner_enabled,owner_recovered,document_code_policy,
 output wire [63:0] owner_boot,owner_lease,
 output wire [15:0] owner_id,
 output wire [4:0] load_cmd,
 output wire [3:0] load_pages,
 output wire [16:0] load_addr,
 output wire [15:0] load_data,
 input logic image_ready,cpu_blocked,load_active,verify_pending,loader_fault,
 input logic selector_fault,irq_fault,overlay_trap,
 input logic [16:0] written_words,verified_words,
 input logic [15:0] verified_read_data,
 input logic [3:0] published_pages,
 output wire [3:0] native_phase,
 output wire [255:0] native_verified_digest
);
 wire profile_valid=(DOCUMENT_PROFILE==0||DOCUMENT_PROFILE==1)&&NATIVE_SHA!=0;
 // Board availability loss resets the binding, not the raw leases. A
 // ready transition must never fabricate a low-to-high supervisor lease.
 wire bind_reset=reset||!board_ready||!profile_valid;
 wire transport_hold,native_verified_pin_match;
 wire native_req_valid,native_req_ready,native_rsp_valid,native_rsp_ready;
 wire [3:0] native_req_opcode,native_rsp_code,native_req_pages;
 wire [31:0] native_req_epoch,native_req_sequence,native_rsp_epoch,native_rsp_sequence,
   native_capability,native_current_epoch,native_next_sequence;
 wire [16:0] native_req_address;
 wire [15:0] native_req_word,native_rsp_word;
 wire [255:0] native_req_digest;
 wire [31:0] native_bus_data;
 wire native_bus_wait;
 // Native relative register window is wholly masked in Classic. Do not
 // expose even shared word counts or a pending Classic response to it.
 assign overlay_readdata=classic_mode?32'd0:native_bus_data;
 assign overlay_waitrequest=classic_mode?1'b0:native_bus_wait;
 assign document_code_policy=DOCUMENT_PROFILE==1&&native_rom_trusted;
 atlas_overlay_register_bridge_v2 bridge(
    .clk(clk),.rst(reset),.lease_valid(native_session_active),
    .avs_address(overlay_address),.avs_read(overlay_read&&!classic_mode),.avs_write(overlay_write&&!classic_mode),
    .avs_byteenable(overlay_byteenable),.avs_writedata(overlay_writedata),
    .avs_readdata(native_bus_data),.avs_waitrequest(native_bus_wait),
    .req_valid(native_req_valid),.req_ready(native_req_ready),.req_opcode(native_req_opcode),
    .req_epoch(native_req_epoch),.req_sequence(native_req_sequence),.req_pages(native_req_pages),
    .req_address(native_req_address),.req_word(native_req_word),.req_digest(native_req_digest),
    .rsp_valid(native_rsp_valid),.rsp_ready(native_rsp_ready),.rsp_epoch(native_rsp_epoch),
    .rsp_sequence(native_rsp_sequence),.rsp_code(native_rsp_code),.rsp_word(native_rsp_word),
    .capability(native_capability),.current_epoch(native_current_epoch),.next_sequence(native_next_sequence),
    .phase(native_phase),.verified_digest(native_verified_digest),.host_hold(native_core_hold),
    // The inactive Native register window may expose its static identity,
    // never physical shared-store state left by a previous Classic lease.
    .image_ready(native_session_active&&image_ready),.cpu_blocked(!native_session_active||cpu_blocked),
    .load_active(native_session_active&&load_active),.verify_pending(native_session_active&&verify_pending),.loader_fault(native_session_active&&loader_fault),
    .written_words(native_session_active?written_words:17'd0),.verified_words(native_session_active?verified_words:17'd0),
    .published_pages(native_session_active?published_pages:4'd0));
 atlas_mode_bound_overlay_transport #(.NATIVE_SHA(NATIVE_SHA)) transport(
    .clk(clk),.rst(bind_reset),.classic_mode(classic_mode),.native_lease(native_lease),.classic_lease(classic_lease),
    .classic_trusted_digest(classic_trusted_digest),.host_hold(transport_hold),
    .native_req_valid(native_req_valid),.native_req_ready(native_req_ready),.native_req_opcode(native_req_opcode),
    .native_req_epoch(native_req_epoch),.native_req_sequence(native_req_sequence),.native_req_pages(native_req_pages),
    .native_req_address(native_req_address),.native_req_word(native_req_word),.native_req_digest(native_req_digest),
    .native_rsp_valid(native_rsp_valid),.native_rsp_ready(native_rsp_ready),.native_rsp_epoch(native_rsp_epoch),
    .native_rsp_sequence(native_rsp_sequence),.native_rsp_code(native_rsp_code),.native_rsp_word(native_rsp_word),
    .native_capability(native_capability),.native_current_epoch(native_current_epoch),.native_next_sequence(native_next_sequence),
    .native_phase(native_phase),.native_verified_digest(native_verified_digest),.native_verified_pin_match(native_verified_pin_match),
    .classic_req_valid(classic_req_valid),.classic_req_ready(classic_req_ready),.classic_req_opcode(classic_req_opcode),
    .classic_req_epoch(classic_req_epoch),.classic_req_sequence(classic_req_sequence),.classic_req_pages(classic_req_pages),
    .classic_req_address(classic_req_address),.classic_req_word(classic_req_word),.classic_req_digest(classic_req_digest),
    .classic_rsp_valid(classic_rsp_valid),.classic_rsp_ready(classic_rsp_ready),.classic_rsp_epoch(classic_rsp_epoch),
    .classic_rsp_sequence(classic_rsp_sequence),.classic_rsp_code(classic_rsp_code),.classic_rsp_word(classic_rsp_word),
    .classic_capability(classic_capability),.classic_current_epoch(classic_current_epoch),.classic_next_sequence(classic_next_sequence),
    .classic_phase(classic_phase),.classic_verified_digest(classic_verified_digest),.classic_verified_pin_match(classic_verified_pin_match),
    .native_session_active(native_session_active),.classic_session_active(classic_session_active),
    .load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
    .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
    .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages));
 wire [63:0] native_owner_boot,native_owner_lease;
 wire [15:0] native_owner_id;
 assign owner_boot=classic_mode?64'd0:native_owner_boot;
 assign owner_lease=classic_mode?64'd0:native_owner_lease;
 assign owner_id=classic_mode?16'd0:native_owner_id;
 atlas_file_board_authority #(.DOCUMENT_PROFILE(DOCUMENT_PROFILE)) native_authority(
   .clk(clk),.reset(reset),.board_ready(board_ready&&!classic_mode&&profile_valid),.loader_lease(native_session_active),.transport_hold(transport_hold),
   .phase(native_phase),.verified_pin_match(native_verified_pin_match),.load_cmd(load_cmd),.image_ready(image_ready),.cpu_blocked(cpu_blocked),
   .load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),.selector_fault(selector_fault),.irq_fault(irq_fault),.overlay_trap(overlay_trap),
   .written_words(written_words),.verified_words(verified_words),.published_pages(published_pages),
   .trusted_manager_request(trusted_manager_request),.trusted_owner_request(trusted_owner_request),
   .trusted_owner_recovered(trusted_owner_recovered),.trusted_owner_boot(trusted_owner_boot),.trusted_owner_lease(trusted_owner_lease),.trusted_owner_id(trusted_owner_id),
   .afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),.adw_h_quiescent(adw_h_quiescent),.adw_c_quiescent_host(adw_c_quiescent_host),
   .document_quiescent(document_quiescent),.document_code_fault(document_code_fault),
   .core_hold(native_core_hold),.rom_trusted(native_rom_trusted),.management_access(management_access),.owner_enabled(owner_enabled),
   .owner_recovered(owner_recovered),.owner_boot(native_owner_boot),.owner_lease(native_owner_lease),.owner_id(native_owner_id));
 // Classic proof is independent of the native owner and its fixed eight
 // page pin. Require an actual committed held image before releasing RUN.
 localparam logic [3:0] COMMITTED=4,RUNNING=5;
 wire exact_classic=!reset&&board_ready&&profile_valid&&classic_mode&&classic_session_active&&
     (classic_phase==COMMITTED||classic_phase==RUNNING)&&classic_verified_pin_match&&
     image_ready&&!load_active&&!verify_pending&&!loader_fault&&!selector_fault&&!irq_fault&&!overlay_trap&&
     load_cmd==0&&written_words==17'd32768&&verified_words==17'd32768&&published_pages==4'd1;
 logic classic_qualified;
 always_ff @(posedge clk)begin
    if(!exact_classic)classic_qualified<=0;
    else if(classic_phase==COMMITTED&&transport_hold&&cpu_blocked)classic_qualified<=1;
 end
 assign classic_rom_trusted=classic_qualified&&exact_classic;
 assign classic_core_hold=!(classic_rom_trusted&&classic_phase==RUNNING&&!transport_hold);
endmodule
