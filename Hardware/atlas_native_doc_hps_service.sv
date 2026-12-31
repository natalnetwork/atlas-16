// DOS2bt source-only exact native document profile. Three isolated
// relative HPS ports and actual retired CPU witness. No physical
// base, no authority minting, no generic MMIO or raw HPS CPU wires.
// Caller must prove exact ROM/code protection, independent owner,
// privilege, coordinated reset generation and mount lifetime.
module atlas_native_doc_hps_service(
 input logic h_clk,cpu_clk,reset,cpu_rst,h_access,adw_access,
 input logic rom_trusted,code_protected,trusted_owner_enabled,native_owner_live,owner_recovered,
 input logic [63:0] owner_boot,owner_lease,
 input logic [15:0] owner_id,
 input logic [7:0] afsb_address,
 input logic afsb_read,afsb_write,
 input logic [3:0] afsb_byteenable,
 input logic [31:0] afsb_writedata,
 output wire [31:0] afsb_readdata,
 output wire afsb_waitrequest,
 input logic [4:0] afge_address,
 input logic afge_read,afge_write,
 input logic [3:0] afge_byteenable,
 input logic [31:0] afge_writedata,
 output wire [31:0] afge_readdata,
 output wire afge_waitrequest,
 input logic [4:0] adw_address,
 input logic adw_read,adw_write,
 input logic [3:0] adw_byteenable,
 input logic [31:0] adw_writedata,
 output wire [31:0] adw_readdata,
 output wire adw_waitrequest,
 input logic hack_plus,irq_context,cpu_select_file,cpu_select_echo,
 input logic cpu_retire,cpu_read_intent,cpu_write_intent,cpu_mem_write,bank_owned,
 input logic [15:0] cpu_addr,cpu_wdata,cpu_file_wdata,cpu_rdata,
 input logic [14:0] cpu_pc,
 input logic [2:0] selected_page,
 output wire [15:0] file_rdata,echo_rdata,
 output wire [8:0] cpu_words,
 output wire armed,
 output wire [2:0] state_code,
 output wire fenced,req_valid,
 output wire [63:0] req_boot,req_lease,
 output wire [15:0] req_owner,
 output wire [31:0] req_id,
 output wire grant_active,service_active,echo_scope,
 output wire [2:0] scope,
 output wire [31:0] delivered_request_id,
 output wire exclusive,scrubbed,
 output wire afsb_quiescent,afge_quiescent,
 output wire adw_h_drained,adw_c_drained,adw_c_drained_host,document_quiet,
 // Source-only nonce freshness observations; not a reset-generation ID.
 output wire adw_h_nonce_fresh,adw_c_nonce_fresh_host,document_reset_fresh,
 output wire host_witness_live,
 output wire [63:0] host_witness_boot,host_witness_lease,
 output wire [15:0] host_witness_owner,
 output wire [31:0] host_witness_id,
 output wire allow_local_code_write,code_locked,code_fault
);
 wire protection_ready;
 wire owner_live=native_owner_live&&trusted_owner_enabled&&protection_ready;
 atlas_native_doc_code_guard code_guard(
 .clk(cpu_clk),.reset(reset),.cpu_rst(cpu_rst),.rom_trusted(rom_trusted),
 .policy_enable(code_protected),.hack_plus(hack_plus),.owner_enabled(trusted_owner_enabled),
 .native_owner_live(native_owner_live),.grant_active(grant_active),.mailbox_armed(armed),
 .cpu_retire(cpu_retire),.cpu_mem_write(cpu_mem_write),.bank_owned(bank_owned),.cpu_addr(cpu_addr),.cpu_wdata(cpu_wdata),
 .protection_ready(protection_ready),.code_locked(code_locked),.code_fault(code_fault),.allow_local_write(allow_local_code_write));
 wire submit_accepted,ack_accepted;
 wire [31:0] native_version,witness_request_id;
 wire [15:0] native_owner,active_mode,active_bank,snapshot_owner,snapshot_mode,snapshot_bank,snapshot_length;
 wire marker,frozen;
 atlas_file_authenticated_mmio #(.WITNESS_SNAP(1)) fileport(
 .h_clk(h_clk),.cpu_clk(cpu_clk),.reset(reset),.cpu_rst(cpu_rst),.h_access(h_access),
 .owner_live(owner_live),.owner_recovered(owner_recovered),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),
 .avs_address(afsb_address),.avs_read(afsb_read),.avs_write(afsb_write),.avs_byteenable(afsb_byteenable),.avs_writedata(afsb_writedata),
 .avs_readdata(afsb_readdata),.avs_waitrequest(afsb_waitrequest),
 .grant_address(afge_address),.grant_read(afge_read),.grant_write(afge_write),.grant_byteenable(afge_byteenable),.grant_writedata(afge_writedata),
 .grant_readdata(afge_readdata),.grant_waitrequest(afge_waitrequest),
 .hack_plus(hack_plus),.service_active(service_active),.irq_context(irq_context),
 .cpu_select(cpu_select_file&&!bank_owned),.cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),
 .cpu_offset(cpu_addr[2:0]),.cpu_wdata(cpu_file_wdata),.cpu_rdata(file_rdata),
 .echo_select(cpu_select_echo&&!bank_owned),.echo_scope(echo_scope),.echo_rdata(echo_rdata),
 .grant_active(grant_active),.cpu_words(cpu_words),.armed(armed),.state_code(state_code),
 .fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),
 .afsb_quiescent(afsb_quiescent),.afge_quiescent(afge_quiescent),
 .host_witness_live(host_witness_live),.host_witness_boot(host_witness_boot),.host_witness_lease(host_witness_lease),
 .host_witness_owner(host_witness_owner),.host_witness_id(host_witness_id),.cpu_submit_accepted(submit_accepted),.cpu_ack_accepted(ack_accepted));
 atlas_native_doc_wire_scope witness(
 .clk(cpu_clk),.reset(reset),.cpu_rst(cpu_rst),.rom_trusted(rom_trusted),.hack_plus(hack_plus),.code_protected(protection_ready&&code_locked),
 .owner_live(owner_live),.grant_active(grant_active),.irq_context(irq_context),.expected_owner(owner_id),
 .cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_mem_write(cpu_mem_write),.bank_owned(bank_owned),
 .cpu_addr(cpu_addr),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.cpu_pc(cpu_pc),.selected_page(selected_page),
 .mailbox_armed(armed),.mailbox_fenced(fenced),.mailbox_submit_accepted(submit_accepted),.mailbox_ack_accepted(ack_accepted),
 .mailbox_state(state_code),.mailbox_words(cpu_words),.mailbox_request_id(req_id),
 .echo_scope(echo_scope),.service_active(service_active),.scope(scope),.native_version(native_version),
 .delivered_request_id(delivered_request_id),.witness_request_id(witness_request_id),
 .native_owner(native_owner),.active_mode(active_mode),.active_bank(active_bank),
 .snapshot_owner(snapshot_owner),.snapshot_mode(snapshot_mode),.snapshot_bank(snapshot_bank),.snapshot_length(snapshot_length),
 .marker(marker),.frozen(frozen),.exclusive(exclusive),.scrubbed(scrubbed));
 wire adw_c_nonce_fresh;
 atlas_native_doc_witness_window witness_window(
 .h_clk(h_clk),.c_clk(cpu_clk),.reset(reset),.h_access(h_access&&adw_access),.h_grant_live(host_witness_live),
 .h_boot(host_witness_boot),.h_lease(host_witness_lease),.h_owner(host_witness_owner),.h_request_id(host_witness_id),
 .avs_address(adw_address),.avs_read(adw_read),.avs_write(adw_write),.avs_byteenable(adw_byteenable),.avs_writedata(adw_writedata),
 .avs_readdata(adw_readdata),.avs_waitrequest(adw_waitrequest),.h_drained(adw_h_drained),.c_drained(adw_c_drained),
 .h_nonce_fresh(adw_h_nonce_fresh),.c_nonce_fresh(adw_c_nonce_fresh),
 .c_grant_live(grant_active&&owner_live),.c_mailbox_armed(armed),.c_mailbox_fenced(fenced),
 .c_boot(req_boot),.c_lease(req_lease),.c_owner(req_owner),.c_native_owner(native_owner),
 .c_request_id(req_id),.c_witness_request_id(witness_request_id),.c_version(native_version),.c_delivered_id(delivered_request_id),
 .c_state(state_code),.c_scope(scope),.c_mode(active_mode),.c_bank(active_bank),
 .c_snapshot_owner(snapshot_owner),.c_snapshot_mode(snapshot_mode),.c_snapshot_bank(snapshot_bank),.c_length(snapshot_length),
 .c_marker(marker),.c_frozen(frozen),.c_exclusive(exclusive),.c_scrubbed(scrubbed));
 // Do not directly sample a CPU-domain drain in the HPS domain.
 // Serialized STOP holds the drained level; physical timing and reset
 // identity still must be qualified for a new board profile.
 (* async_reg = "true" *) logic [1:0] c_drain_sync,c_fresh_sync;
 // Once the independent HPS owner was admitted, virgin reset proof is
 // consumed even if no ADW query ever ran. Full common reset only.
 logic owner_seen;
 always_ff @(posedge h_clk or posedge reset)begin
  if(reset)begin c_drain_sync<=0;c_fresh_sync<=0;owner_seen<=0;end
  else begin
   c_drain_sync<={c_drain_sync[0],adw_c_drained};c_fresh_sync<={c_fresh_sync[0],adw_c_nonce_fresh};
   if(trusted_owner_enabled)owner_seen<=1;
  end
 end
 assign adw_c_drained_host=c_drain_sync[1]&&!reset;
 assign adw_c_nonce_fresh_host=c_fresh_sync[1]&&!reset;
 assign document_reset_fresh=!reset&&adw_h_nonce_fresh&&adw_c_nonce_fresh_host&&!owner_seen&&!trusted_owner_enabled;
 assign document_quiet=!reset&&afsb_quiescent&&afge_quiescent&&adw_h_drained&&adw_c_drained_host&&!host_witness_live;
endmodule
