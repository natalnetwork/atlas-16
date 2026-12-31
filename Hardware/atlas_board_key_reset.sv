// Board-only reset qualifier: asynchronous assertion, three-clock
// synchronous release. Raw KEY0 drives only the preset pins of this
// chain. Never combine raw KEY0 back into the released high-fanout net.
// HPS/client-hold and PLL lock policies downstream are unchanged.
module atlas_board_key_reset(
    input logic clk,
    input logic key_n,
    output wire qualified_key_n
);
    (* preserve *) logic [2:0] hold = 3'b111;
    always_ff @(posedge clk or negedge key_n)
        if (!key_n) hold <= 3'b111;
        else        hold <= {hold[1:0],1'b0};
    assign qualified_key_n = ~hold[2];
endmodule
