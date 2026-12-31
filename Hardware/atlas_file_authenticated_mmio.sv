// DOS2ab/AC: actual relative HPS-only AFGE grant and existing AFSB,
// coupled to the independently witnessed native CPU owner. This is a
// source-only composition, no physical board map. AFSB can ARM before
// AFGE grant; guest file commands require an active matching grant.
// Once a grant was live, its loss independently withdraws the transport.
module atlas_file_authenticated_mmio #(parameter bit WITNESS_SNAP=1'b0)(
 input logic h_clk,cpu_clk,reset,cpu_rst,h_access,
 input logic owner_live,owner_recovered,
 input logic [63:0] owner_boot,owner_lease,
 input logic [15:0] owner_id,
 input logic [7:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output wire [31:0] avs_readdata,
 output wire avs_waitrequest,
 input logic [4:0] grant_address,
 input logic grant_read,grant_write,
 input logic [3:0] grant_byteenable,
 input logic [31:0] grant_writedata,
 output wire [31:0] grant_readdata,
 output wire grant_waitrequest,
 input logic hack_plus,service_active,irq_context,
 input logic cpu_select,cpu_retire,cpu_read_intent,cpu_write_intent,
 input logic [2:0] cpu_offset,
 input logic [15:0] cpu_wdata,
 output wire [15:0] cpu_rdata,
 input logic echo_select,echo_scope,
 output wire [15:0] echo_rdata,
 output wire grant_active,
 output wire [8:0] cpu_words,
 output wire armed,
 output wire [2:0] state_code,
 output wire fenced,req_valid,
 output wire [63:0] req_boot,req_lease,
 output wire [15:0] req_owner,
 output wire [31:0] req_id,
 output wire afsb_quiescent,afge_quiescent,
 output wire host_witness_live,
 output wire [63:0] host_witness_boot,host_witness_lease,
 output wire [15:0] host_witness_owner,
 output wire [31:0] host_witness_id,
 output wire cpu_submit_accepted,cpu_ack_accepted
);
 wire guest_live,afsb_context_live,afge_host_active;
 wire [63:0] afsb_context_boot,afsb_context_lease;
 wire [15:0] afsb_context_owner;
 wire [31:0] afsb_context_id;
 // Both observations are already in the HPS clock domain. The CPU
 // witness separately proves the same current grant/tag/request.
 assign host_witness_live=WITNESS_SNAP&&afsb_context_live&&afge_host_active;
 assign host_witness_boot=host_witness_live?afsb_context_boot:64'd0;
 assign host_witness_lease=host_witness_live?afsb_context_lease:64'd0;
 assign host_witness_owner=host_witness_live?afsb_context_owner:16'd0;
 assign host_witness_id=host_witness_live?afsb_context_id:32'd0;
 logic grant_seen,grant_lost;
 always_ff @(posedge cpu_clk or posedge reset)begin
  if(reset)begin grant_seen<=0;grant_lost<=0;end
  else if(cpu_rst||!armed)begin grant_seen<=0;grant_lost<=0;end
  else if(grant_active)grant_seen<=1;
  else if(grant_seen)grant_lost<=1;
 end
 // Register the independent withdrawal to avoid a combinational loop
 // from transport live through the active echo and back. The guest
 // gate is masked directly on grant loss, before this edge retires.
 atlas_file_hps_bulk_mmio #(.WITNESS_SNAP(WITNESS_SNAP)) transport(.h_clk(h_clk),.cpu_clk(cpu_clk),.reset(reset),.cpu_rst(cpu_rst),.h_access(h_access),
  .owner_live(owner_live&&!grant_lost),.owner_recovered(owner_recovered),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),
  .avs_address(avs_address),.avs_read(avs_read),.avs_write(avs_write),.avs_byteenable(avs_byteenable),.avs_writedata(avs_writedata),
  .avs_readdata(avs_readdata),.avs_waitrequest(avs_waitrequest),
  .hack_plus(hack_plus),.service_active(service_active&&grant_active),.irq_context(irq_context),
  .cpu_select(cpu_select),.cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),
  .cpu_offset(cpu_offset),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.cpu_words(cpu_words),
  .armed(armed),.state_code(state_code),.fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),
  .req_owner(req_owner),.req_id(req_id),.guest_live(guest_live),.host_quiescent(afsb_quiescent),
  .host_witness_live(afsb_context_live),.host_witness_boot(afsb_context_boot),.host_witness_lease(afsb_context_lease),
  .host_witness_owner(afsb_context_owner),.host_witness_id(afsb_context_id),
  .cpu_submit_accepted(cpu_submit_accepted),.cpu_ack_accepted(cpu_ack_accepted));
 atlas_file_grant_hps grant(.h_clk(h_clk),.cpu_clk(cpu_clk),.reset(reset),.h_access(h_access),.cpu_rst(cpu_rst),
  .transport_live(guest_live),.armed(armed),.fenced(fenced),.transport_boot(req_boot),.transport_lease(req_lease),.transport_owner(req_owner),
  .avs_address(grant_address),.avs_read(grant_read),.avs_write(grant_write),.avs_byteenable(grant_byteenable),.avs_writedata(grant_writedata),
  .avs_readdata(grant_readdata),.avs_waitrequest(grant_waitrequest),
  .hack_plus(hack_plus),.native_scope(echo_scope),.irq_context(irq_context),.cpu_select(echo_select),
  .cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),.cpu_offset(cpu_offset),
  .cpu_rdata(echo_rdata),.grant_active(grant_active),.host_quiescent(afge_quiescent),.host_grant_active(afge_host_active));
endmodule
