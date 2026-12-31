// DOS2q opt-in precise CPU idle gate. It can only assert the existing
// CPU hold input for a fixed, linked common-ROM pending entry. The trust
// adapter supplies that PC comparison and exclusive native scope.
// No clock gating, no IRQ or PC injection, no new MMIO allocation.
module atlas_file_wait_gate #(
 parameter integer MAX_WAIT_CLOCKS=65536
)(
 input logic clk,rst,enabled,scope,at_pending,irq_context,
 input logic irq_valid,live,timer_ok,
 input logic [2:0] state,
 output wire hold,watchdog_wake
);
 localparam integer CW=$clog2(MAX_WAIT_CLOCKS+1);
 logic [CW-1:0] waited;
 logic wake_seen;
 wire waiting_state=(state==3'd2||state==3'd3||state==3'd4);
 wire safe_wait=enabled&&scope&&at_pending&&!irq_context&&live&&timer_ok&&waiting_state&&!irq_valid;
 assign watchdog_wake=at_pending&&(waited==MAX_WAIT_CLOCKS);
 assign hold=!rst&&safe_wait&&!wake_seen&&!watchdog_wake;
 always_ff @(posedge clk)begin
   if(rst||!at_pending)begin
     waited<=0;wake_seen<=0;
   end else begin
     if(!safe_wait||watchdog_wake)wake_seen<=1;
     if(hold)waited<=waited+1'b1;
   end
 end
endmodule
