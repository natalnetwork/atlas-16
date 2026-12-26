// Select Hack (0) or Hack+ (1) once per configuration/board reset.
// DIP must be stable around reset release. Loader reset is deliberately absent.
module atlas_mode (
    input logic clk,
    input logic board_rst,
    input logic dip,
    output logic hack_plus = 1'b0,
    output logic system_rst
);
    (* async_reg = "true" *) logic [1:0] dip_sync = 2'b00;
    (* async_reg = "true" *) logic [2:0] pending = 3'b111;
    always_ff @(posedge clk) dip_sync <= {dip_sync[0], dip};
    always_ff @(posedge clk or posedge board_rst) begin
        if (board_rst) pending <= 3'b111;
        else           pending <= {pending[1:0], 1'b0};
    end
    // Third clock after release: two complete switch synchronizer stages.
    // CPU and peripheral reset remain asserted until selection is committed.
    always_ff @(posedge clk)
        if (!board_rst && pending == 3'b100) hack_plus <= dip_sync[1];
    assign system_rst = board_rst | (|pending);
endmodule
