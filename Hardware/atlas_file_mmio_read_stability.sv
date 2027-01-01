// R3 timing experiment: a register boundary for protected file MMIO data.
// Authority itself is NEVER delayed: at the retirement edge the current
// fully authorized raw value must still equal the sampled operand.
// A mismatch holds the CPU and resamples, rather than consuming stale data.
// Do not gate the operand with the equality result: that would put the
// original long live-authority cone back into the CPU ALU. All architectural
// consumers (including IRQ entry and MMIO read side effects) use retirement.
module atlas_file_mmio_read_stability(
 input logic clk,rst,selected,read_intent,write_intent,
 input logic [15:0] raw_data,
 input logic retire,
 output wire hold,
 output wire [15:0] operand
);
 logic valid;
 logic [15:0] captured;
 wire active=!rst&&selected&&read_intent&&!write_intent;
 assign hold=active&&(!valid||captured!=raw_data);
 assign operand=active&&valid?captured:16'd0;
 always_ff @(posedge clk)begin
    if(rst||!active)begin valid<=0;captured<=0;end
    else if(hold)begin valid<=1;captured<=raw_data;end
    else if(retire)begin valid<=0;captured<=0;end
 end
endmodule
