// Source-only device-clock composition for the proposed board profile.
// The ATB2 conduit is the target of the existing profile-neutral Qsys
// CDC. AFSB/AFGE data buses connect separately to atlas16_top. Independent
// supervisor inputs remain internal logical signals, NOT board pins or
// HPS-readable/writable authority registers. No physical mapping here.
module atlas_file_board_services #(parameter integer DOCUMENT_PROFILE=0, SYSTEM_CLOCK_HZ=50_000_000, HID_BOOT_PROFILE=0)(
 input logic clk,reset,board_ready,loader_lease,
 input logic [5:0] overlay_address,
 input logic overlay_read,overlay_write,
 input logic [3:0] overlay_byteenable,
 input logic [31:0] overlay_writedata,
 output wire [31:0] overlay_readdata,
 output wire overlay_waitrequest,
 input logic trusted_manager_request,trusted_owner_request,trusted_owner_recovered,
 input logic [63:0] trusted_owner_boot,trusted_owner_lease,
 input logic [15:0] trusted_owner_id,
 input logic afsb_quiescent,afge_quiescent,
 input logic adw_h_quiescent,adw_c_quiescent_host,document_quiescent,document_code_fault,
 output wire document_code_policy,
 output wire core_hold,rom_trusted,management_access,owner_enabled,owner_recovered,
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
 output wire [3:0] loader_phase,
 output wire [255:0] loader_digest
);
 // Fixed profile identity, checked as the final actual SHA is latched.
 localparam logic [255:0] PINNED_SHA=DOCUMENT_PROFILE==1?
    (SYSTEM_CLOCK_HZ==45_000_000?(HID_BOOT_PROFILE==1?256'h5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a:
     256'h32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9):
     256'he9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7):
    256'h9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b;
 wire profile_valid=(DOCUMENT_PROFILE==0||DOCUMENT_PROFILE==1)&&
    (SYSTEM_CLOCK_HZ==50_000_000||(DOCUMENT_PROFILE==1&&SYSTEM_CLOCK_HZ==45_000_000))&&
    (HID_BOOT_PROFILE==0||(HID_BOOT_PROFILE==1&&DOCUMENT_PROFILE==1&&SYSTEM_CLOCK_HZ==45_000_000));
 // Policy is derived solely from the actual fixed-profile readback
 // authority; the actual CPU-local code guard enforces the lock.
 assign document_code_policy=DOCUMENT_PROFILE==1&&rom_trusted;
 wire verified_pin_match;
 wire lease_valid=loader_lease&&board_ready&&!reset&&profile_valid;
 wire req_valid,req_ready,rsp_valid,rsp_ready,transport_hold;
 wire [3:0] req_opcode,rsp_code;
 wire [31:0] req_epoch,req_sequence,rsp_epoch,rsp_sequence,capability,current_epoch,next_sequence;
 wire [3:0] req_pages;
 wire [16:0] req_address;
 wire [15:0] req_word,rsp_word;
 wire [255:0] req_digest;
 atlas_overlay_register_bridge_v2 bridge(
   .clk(clk),.rst(reset),.lease_valid(lease_valid),
   .avs_address(overlay_address),.avs_read(overlay_read),.avs_write(overlay_write),
   .avs_byteenable(overlay_byteenable),.avs_writedata(overlay_writedata),
   .avs_readdata(overlay_readdata),.avs_waitrequest(overlay_waitrequest),
   .req_valid(req_valid),.req_ready(req_ready),.req_opcode(req_opcode),.req_epoch(req_epoch),
   .req_sequence(req_sequence),.req_pages(req_pages),.req_address(req_address),.req_word(req_word),.req_digest(req_digest),
   .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_epoch(rsp_epoch),.rsp_sequence(rsp_sequence),.rsp_code(rsp_code),.rsp_word(rsp_word),
   .capability(capability),.current_epoch(current_epoch),.next_sequence(next_sequence),.phase(loader_phase),
   .verified_digest(loader_digest),.host_hold(core_hold),.image_ready(image_ready),.cpu_blocked(cpu_blocked),
   .load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
   .written_words(written_words),.verified_words(verified_words),.published_pages(published_pages));
 atlas_overlay_transport #(.MAX_PAGES(8),.AUTHORITY_SHA(PINNED_SHA)) loader(
   .clk(clk),.rst(reset),.lease_valid(lease_valid),
   .req_valid(req_valid),.req_ready(req_ready),.req_opcode(req_opcode),.req_epoch(req_epoch),
   .req_sequence(req_sequence),.req_pages(req_pages),.req_address(req_address),.req_word(req_word),.req_digest(req_digest),
   .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_epoch(rsp_epoch),.rsp_sequence(rsp_sequence),.rsp_code(rsp_code),.rsp_word(rsp_word),
   .capability(capability),.current_epoch(current_epoch),.next_sequence(next_sequence),.phase(loader_phase),
   .verified_digest(loader_digest),.verified_pin_match(verified_pin_match),.host_hold(transport_hold),
   .load_cmd(load_cmd),.load_pages(load_pages),.load_addr(load_addr),.load_data(load_data),
   .image_ready(image_ready),.cpu_blocked(cpu_blocked),.load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),
   .written_words(written_words),.verified_words(verified_words),.verified_read_data(verified_read_data),.published_pages(published_pages));
 atlas_file_board_authority #(.DOCUMENT_PROFILE(DOCUMENT_PROFILE)) authority(
   .clk(clk),.reset(reset),.board_ready(board_ready),.loader_lease(lease_valid),.transport_hold(transport_hold),
   .phase(loader_phase),.verified_pin_match(verified_pin_match),.load_cmd(load_cmd),.image_ready(image_ready),.cpu_blocked(cpu_blocked),
   .load_active(load_active),.verify_pending(verify_pending),.loader_fault(loader_fault),.selector_fault(selector_fault),
   .irq_fault(irq_fault),.overlay_trap(overlay_trap),.written_words(written_words),.verified_words(verified_words),.published_pages(published_pages),
   .trusted_manager_request(trusted_manager_request),.trusted_owner_request(trusted_owner_request),
   .trusted_owner_recovered(trusted_owner_recovered),.trusted_owner_boot(trusted_owner_boot),
   .trusted_owner_lease(trusted_owner_lease),.trusted_owner_id(trusted_owner_id),
   .afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),
   .adw_h_quiescent(adw_h_quiescent),.adw_c_quiescent_host(adw_c_quiescent_host),.document_quiescent(document_quiescent),.document_code_fault(document_code_fault),
   .core_hold(core_hold),.rom_trusted(rom_trusted),.management_access(management_access),
   .owner_enabled(owner_enabled),.owner_recovered(owner_recovered),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id));
endmodule
