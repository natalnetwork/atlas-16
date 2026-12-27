// MIT — pure TX descriptor/partition validator. No SRAM, state or side effects.
// TPSR and ring page numbers address 256-byte pages in NIC-local SRAM.
// TBCR is the FCS-free frame byte count. The end is exclusive and widened.
module atlas_ne2000_tx_plan(
    input logic [7:0] pstart,pstop,bnry,curr,tpsr,
    input logic [15:0] tbcr,
    output logic valid,
    output logic [15:0] start_addr,frame_len
);
    wire ring_ok=pstart>8'h40&&pstart<pstop&&pstop<=8'h80&&
        bnry>=pstart&&bnry<pstop&&curr>=pstart&&curr<pstop;
    wire [15:0] base={tpsr,8'b0};
    wire [16:0] end_addr={1'b0,base}+{1'b0,tbcr};
    wire [16:0] tx_limit={1'b0,pstart,8'b0};
    assign valid=ring_ok&&tpsr>=8'h40&&tpsr<pstart&&
        tbcr>=16'd60&&tbcr<=16'd1514&&end_addr<=tx_limit;
    assign start_addr=valid?base:16'b0;
    assign frame_len=valid?tbcr:16'b0;
endmodule
