// Full protected DDR profile identification across START and REVOKE.
// Read-only profile marker; command writes still go through host control.
// During capability hold, low byte '1' identifies ATD1 and word 11 reads
// the accepted native line base. Released word 0 preserves the original
// command's low byte; the remaining legacy mailbox words are untouched.
module atlas_ddr_full_profile(
    input logic client_hold,
    input logic [4:0] host_addr,
    input logic [26:0] cfg_base_line,
    input logic [31:0] core_rdata,
    output logic [31:0] host_core_rdata
);
    assign host_core_rdata=host_addr==0?{24'h415444,client_hold?8'h31:core_rdata[7:0]}:
        client_hold&&host_addr==11?{5'b0,cfg_base_line}:core_rdata;
endmodule
