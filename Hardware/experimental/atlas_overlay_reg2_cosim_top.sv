// Test-only relative 32-bit slave + real logical ATO2/Atlas16 top.
module atlas_overlay_reg2_cosim_top(
    input logic clk,reset,lease_valid,avs_read,avs_write,
    input logic[5:0] avs_address,
    input logic[3:0] avs_byteenable,
    input logic[31:0] avs_writedata,
    output logic[31:0] avs_readdata,
    output logic avs_waitrequest,
    output logic[31:0] retires,bank_switches,irq_entries,irq_returns,
    output logic[15:0] signature0,signature1,signature2,signature_done,
    output logic overlay_trap
);
    wire req_valid,req_ready,rsp_valid,rsp_ready;
    wire [3:0] req_opcode,rsp_code,phase;
    wire [31:0] req_epoch,req_sequence,rsp_epoch,rsp_sequence,capability,current_epoch,next_sequence;
    wire [3:0] req_pages,published_pages;
    wire [16:0] req_address,written_words,verified_words;
    wire [15:0] req_word,rsp_word;
    wire [255:0] req_digest,verified_digest;
    wire host_hold,image_ready,cpu_blocked,load_active,verify_pending,loader_fault;
    atlas_overlay2_cosim_top native_top(.*);
    wire rst=native_top.rst;
    atlas_overlay_register_bridge_v2 bridge(.*);
endmodule
