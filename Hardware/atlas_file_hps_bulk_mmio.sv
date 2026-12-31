// Source-only combination of the real retired guest frontend and AFSB.
// The independent owner witness and CPU reset dominate the transport.
// No physical address or Qsys binding; relative HPS window only.
module atlas_file_hps_bulk_mmio #(parameter bit WITNESS_SNAP=1'b0)(
 input logic h_clk,cpu_clk,reset,cpu_rst,h_access,
 input logic owner_live,owner_recovered,
 input logic [63:0] owner_boot,owner_lease,
 input logic [15:0] owner_id,
 input logic [7:0] avs_address,
 input logic avs_read,avs_write,
 input logic [3:0] avs_byteenable,
 input logic [31:0] avs_writedata,
 output logic [31:0] avs_readdata,
 output logic avs_waitrequest,
 input logic hack_plus,service_active,irq_context,
 input logic cpu_select,cpu_retire,cpu_read_intent,cpu_write_intent,
 input logic [2:0] cpu_offset,
 input logic [15:0] cpu_wdata,
 output logic [15:0] cpu_rdata,
 output logic [8:0] cpu_words,
 output logic armed,
 output logic [2:0] state_code,
 output logic fenced,req_valid,
 output logic [63:0] req_boot,req_lease,
 output logic [15:0] req_owner,
 output logic [31:0] req_id,
 output wire guest_live,host_quiescent,
 output wire host_witness_live,
 output wire [63:0] host_witness_boot,host_witness_lease,
 output wire [15:0] host_witness_owner,
 output wire [31:0] host_witness_id,
 output wire cpu_submit_accepted,cpu_ack_accepted
);
 wire allowed_cmd,put_word,fetch_word;
 wire port_ready,port_rvalid,port_rejected;
 // Same retired command and exact acceptance preconditions as the
 // transport state transition. No CPU attempt or raw bus bit alone.
 assign cpu_submit_accepted=allowed_cmd&&cpu_wdata==16'd2&&state_code==3'd1&&cpu_words==9'd282;
 assign cpu_ack_accepted=allowed_cmd&&cpu_wdata==16'd3&&state_code==3'd5&&cpu_words==9'd62;
 wire [15:0] port_rdata;
 atlas_file_guest_frontend frontend(.clk(cpu_clk),.rst(reset),.hack_plus(hack_plus),.service_active(service_active),.irq_context(irq_context),
  .cpu_select(cpu_select),.cpu_retire(cpu_retire),.cpu_read_intent(cpu_read_intent),.cpu_write_intent(cpu_write_intent),
  .cpu_offset(cpu_offset),.cpu_wdata(cpu_wdata),.cpu_rdata(cpu_rdata),.match_live(guest_live),.revoke_now(!guest_live||cpu_rst),
  .armed(armed),.state_code(state_code),.cpu_words(cpu_words),.allowed_cmd(allowed_cmd),.put_word(put_word),.fetch_word(fetch_word),
  .port_ready(port_ready),.port_rvalid(port_rvalid),.port_rejected(port_rejected),.port_rdata(port_rdata));
 atlas_file_hps_bulk_bridge #(.WITNESS_SNAP(WITNESS_SNAP)) bridge(.h_clk(h_clk),.cpu_clk(cpu_clk),.reset(reset),.h_access(h_access),.cpu_reset(cpu_rst),
  .owner_live(owner_live),.owner_recovered(owner_recovered),.owner_boot(owner_boot),.owner_lease(owner_lease),.owner_id(owner_id),
  .avs_address(avs_address),.avs_read(avs_read),.avs_write(avs_write),.avs_byteenable(avs_byteenable),.avs_writedata(avs_writedata),
  .avs_readdata(avs_readdata),.avs_waitrequest(avs_waitrequest),
  .cpu_cmd_valid(allowed_cmd),.cpu_cmd(cpu_wdata[2:0]),.cpu_io_valid(put_word||fetch_word),.cpu_io_write(put_word),.cpu_wdata(cpu_wdata),
  .cpu_io_ready(port_ready),.cpu_rvalid(port_rvalid),.cpu_rdata(port_rdata),.cpu_rejected(port_rejected),.cpu_words(cpu_words),
  .armed(armed),.guest_live(guest_live),.state_code(state_code),.fenced(fenced),.req_valid(req_valid),.req_boot(req_boot),.req_lease(req_lease),.req_owner(req_owner),.req_id(req_id),.host_quiescent(host_quiescent),
  .host_witness_live(host_witness_live),.host_witness_boot(host_witness_boot),.host_witness_lease(host_witness_lease),
  .host_witness_owner(host_witness_owner),.host_witness_id(host_witness_id));
endmodule
