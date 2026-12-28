// Distinct Platform Designer component, fixed ABI 1.1.
// Same port widths, protected topology unchanged; no default profile change.
module atlas_hps_avalon_agent_pointer (
    input logic clk,rst,
    input logic [4:0] avs_address,
    input logic [31:0] avs_writedata,
    input logic [3:0] avs_byteenable,
    input logic avs_read,avs_write,
    output logic avs_waitrequest,
    output logic [31:0] avs_readdata,
    output logic avs_readdatavalid,avs_writeresponsevalid,
    output logic [1:0] avs_response,
    output logic [4:0] mailbox_addr,
    output logic [31:0] mailbox_wdata,
    output logic mailbox_read,mailbox_write,
    input logic [31:0] mailbox_rdata,
    output logic protocol_fault
);
    atlas_hps_avalon_agent #(.NATIVE_POINTER(1)) implementation(
        .clk(clk),.rst(rst),.avs_address(avs_address),.avs_writedata(avs_writedata),
        .avs_byteenable(avs_byteenable),.avs_read(avs_read),.avs_write(avs_write),
        .avs_waitrequest(avs_waitrequest),.avs_readdata(avs_readdata),
        .avs_readdatavalid(avs_readdatavalid),.avs_writeresponsevalid(avs_writeresponsevalid),
        .avs_response(avs_response),.mailbox_addr(mailbox_addr),.mailbox_wdata(mailbox_wdata),
        .mailbox_read(mailbox_read),.mailbox_write(mailbox_write),.mailbox_rdata(mailbox_rdata),
        .protocol_fault(protocol_fault));
endmodule
