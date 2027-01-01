// SPDX-License-Identifier: MIT
// Diagnostic-only hard HPS GP conduit. No admission or control outputs.
// A single-bit held request crosses into system_clk; the returned snapshot
// precedes its acknowledgement by four clocks and stays fixed until the
// next request. Configuration initialization deliberately gives no signature.
module atlas_gp_witness (
    input  logic        clk,
    input  logic [31:0] hps_gpo,
    input  logic [22:0] status_flags,
    output wire  [31:0] hps_gpi
);
    (* async_reg = "true", preserve *) logic req_meta = 1'b0;
    (* async_reg = "true", preserve *) logic req_sync = 1'b0;
    logic [22:0] snapshot = 23'b0;
    logic ack = 1'b0, pending_ack = 1'b0, valid = 1'b0;
    logic [2:0] settle = 3'b0;
    assign hps_gpi = {valid ? 8'ha9 : 8'h00, ack, snapshot};
    always_ff @(posedge clk) begin
        req_meta <= hps_gpo[0];
        req_sync <= req_meta;
        if (settle != 0) begin
            settle <= settle - 1'b1;
            if (settle == 1) begin
                ack <= pending_ack;
                valid <= 1'b1;
            end
        end else if (req_sync != ack) begin
            snapshot <= status_flags;
            pending_ack <= req_sync;
            settle <= 3'd4;
        end
    end
endmodule
