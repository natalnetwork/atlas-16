// XSD v2.5 half-cycle SDR PHY, preliminary 50 MHz implementation.
// Controller commands become stable after a core rising clock; launch
// command, address, data and OE on the intervening falling clock.
// Memory samples on the forwarded rising clock. CL3 data arrives after
// the third rising edge, sampled on the following falling edge; worker
// consumes that input register at READ+4. Real pin/clock skew, OE and
// min/max timing still require Quartus TimeQuest and physical testing.
module atlas_xsd_phy (
    input logic clk,rst,
    input logic [2:0] cmd,
    input logic chip,
    input logic [12:0] addr,
    input logic [1:0] bank,
    input logic dq_oe,
    input logic [15:0] dq_out,
    output logic [15:0] dq_sample,
    output wire sdram_clk,
    output logic [2:0] sdram_cmd,
    output logic sdram_cs,
    output logic [12:0] sdram_addr,
    output logic [1:0] sdram_bank,
    inout wire [15:0] sdram_dq
);
    logic oe_q;
    logic [15:0] dq_out_q;
    // Half-cycle source-synchronous launch/capture. Reset deassertion must
    // be synchronous to clk from the enclosing board design.
    always_ff @(negedge clk or posedge rst) begin
        if(rst) begin
            sdram_cmd<=3'b111;sdram_cs<=0;
            sdram_addr<=13'h1800;sdram_bank<=0;
            oe_q<=0;dq_out_q<=0;dq_sample<=0;
        end else begin
            sdram_cmd<=cmd;sdram_cs<=chip;sdram_addr<=addr;sdram_bank<=bank;
            oe_q<=dq_oe;dq_out_q<=dq_out;
            dq_sample<=sdram_dq;
        end
    end
    assign sdram_dq=oe_q && !rst ? dq_out_q : 16'hzzzz;

`ifdef ATLAS_BEHAVIORAL_XSD_PHY
    // Logic-only timing fixture; forwarded clock has ideal phase.
    assign sdram_clk=clk;
`else
    // Instantiate Cyclone V DDR output clock resource. High data on
    // rising edge, low data on falling edge, continuously running.
    altddio_out #(.intended_device_family("Cyclone V"),.width(1),
        .power_up_high("OFF"),.oe_reg("UNREGISTERED")) clk_forward (
        .outclock(clk),.datain_h(1'b1),.datain_l(1'b0),
        .outclocken(1'b1),.oe(1'b1),.aclr(1'b0),.aset(1'b0),
        .dataout(sdram_clk));
`endif
endmodule
