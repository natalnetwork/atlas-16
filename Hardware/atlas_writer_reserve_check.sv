// Experimental range check for a possible protected Writer scratch bank.
// Not wired into the production arbiter, and not a grant generator.
// Consume the arbiter's already-captured owner/start/last/length/scope in
// its existing CHECK stage. Only one-word CPU bank-window commands with
// a verified captured scope may access 0xDE000..0xDEFFF; every other
// master and every crossing burst is rejected before backend access.
module atlas_writer_reserve_check(
    input logic [25:0] cmd_addr,
    input logic [26:0] cmd_last,
    input logic [5:0] cmd_len,
    input logic cpu_master,captured_scope,
    output logic denied
);
    localparam logic [25:0] BASE=26'h0de000,LIMIT=26'h0df000;
    wire intersects=cmd_addr<LIMIT && cmd_last>={1'b0,BASE};
    // Preserve the arbiter's normal range/shape check; X is denied
    // explicitly for the reserved-region authorization path.
    always_comb begin
        denied=1;
        case(intersects)
            1'b0: denied=0;
            1'b1: begin
                case({cpu_master,captured_scope})
                    2'b11: if(cmd_addr>=BASE && cmd_last<{1'b0,LIMIT} && cmd_len==1)denied=0;
                    default: denied=1;
                endcase
            end
            default: denied=1;
        endcase
    end
endmodule
