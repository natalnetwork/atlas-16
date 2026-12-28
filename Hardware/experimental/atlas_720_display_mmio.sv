// Proposed opt-in Hack+ display command/status pair, distinct from
// the existing graphics-layout and text-bank publication registers.
// CPU commit strobes must already be gated by the real decoder.
module atlas_720_display_mmio(
 input logic rst,cpu_select,cpu_write,cpu_offset,
 input logic [15:0] cpu_wdata,
 output logic [15:0] cpu_rdata,
 output logic request,
 output logic [15:0] requested_mode,
 input logic busy,reject,active_mode
);
 assign request=!rst&&cpu_select&&cpu_write&&!cpu_offset;
 assign requested_mode=cpu_wdata;
 // 0x8000 capability identifies the experimental ABI; unsupported
 // profiles return zero. Bit2 active, bit1 sticky rejection, bit0 busy.
 assign cpu_rdata=(!rst&&cpu_select&&cpu_offset)?{1'b1,12'b0,active_mode,reject,busy}:16'd0;
endmodule
