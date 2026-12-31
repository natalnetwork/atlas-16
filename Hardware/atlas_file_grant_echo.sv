// DOS2v opt-in CPU-clock-domain read-only grant echo.
// All transport and offer inputs are independently authenticated,
// coherent CPU-domain signals from a future trusted supervisor adapter.
// They are NOT guest data, not asynchronous pins, not an MMIO map.
// This module cannot arm the transport or publish a storage operation.
module atlas_file_grant_echo(
 input logic clk,rst,cpu_rst,live,armed,fenced,install,
 input logic [63:0] transport_boot,transport_lease,
 input logic [15:0] transport_owner,
 input logic [63:0] offer_boot,offer_lease,
 input logic [15:0] offer_owner,
 input logic [31:0] offer_epoch,
 input logic hack_plus,native_scope,irq_context,cpu_select,cpu_read_intent,cpu_write_intent,
 input logic [2:0] cpu_offset,
 output logic [15:0] cpu_rdata,
 output wire install_ready,active
);
 logic valid;
 logic [63:0] boot,lease,last_boot;
 logic [15:0] owner;
 logic [31:0] epoch,last_epoch;
 logic last_valid;
 wire safe_transport=live&&armed&&!fenced&&!cpu_rst&&!rst;
 wire matches_current=transport_boot==boot&&transport_lease==lease&&transport_owner==owner;
 wire offer_matches=transport_boot==offer_boot&&transport_lease==offer_lease&&transport_owner==offer_owner;
 wire fresh=(!last_valid||offer_boot!=last_boot||offer_epoch>last_epoch);
 assign active=valid&&safe_transport&&matches_current;
 assign install_ready=!valid&&safe_transport&&offer_matches&&fresh&&
                      offer_boot!=0&&offer_lease!=0&&offer_owner!=0&&offer_epoch!=0;
 // The 64-bit lease stays internal; the native echo is not authority.
 // CPU data are combinational as required by the read operand. No
 // retirement or repeated reads have side effects. RMW is excluded.
 always_comb begin
  cpu_rdata=16'd0;
  if(active&&hack_plus&&native_scope&&!irq_context&&cpu_select&&cpu_read_intent&&!cpu_write_intent)
   case(cpu_offset)
    3'd0:cpu_rdata=16'd1;
    3'd1:cpu_rdata=owner;
    3'd2:cpu_rdata=boot[15:0];
    3'd3:cpu_rdata=boot[31:16];
    3'd4:cpu_rdata=boot[47:32];
    3'd5:cpu_rdata=boot[63:48];
    3'd6:cpu_rdata=epoch[15:0];
    3'd7:cpu_rdata=epoch[31:16];
   endcase
 end
 always_ff @(posedge clk) begin
  if(rst)begin
   valid<=0;boot<=0;lease<=0;owner<=0;epoch<=0;
   last_valid<=0;last_boot<=0;last_epoch<=0;
  end else if(!safe_transport||(valid&&!matches_current))begin
   valid<=0;boot<=0;lease<=0;owner<=0;epoch<=0;
   // CPU reset/revoke/fence cannot erase same-boot replay protection.
   // Whole device reset requires a fresh authenticated boot externally.
  end else if(install&&install_ready)begin
   valid<=1;boot<=offer_boot;lease<=offer_lease;owner<=offer_owner;epoch<=offer_epoch;
   last_valid<=1;last_boot<=offer_boot;last_epoch<=offer_epoch;
  end
 end
endmodule
