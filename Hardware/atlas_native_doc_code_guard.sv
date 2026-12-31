// MIT — source-only exact native Writer code protection.
// The sole CPU-local RAM write port is filtered at the actual top.
// External trusted owner, ROM pin and code policy remain independent.
// Lock on the actual retired document gate store, BEFORE the exact
// native identity comparison; retain until explicit owner withdrawal
// and actual grant/mailbox inactive. A partial CPU reset cannot clear it.
module atlas_native_doc_code_guard(
 input logic clk,reset,cpu_rst,rom_trusted,policy_enable,hack_plus,
 input logic owner_enabled,native_owner_live,grant_active,mailbox_armed,
 input logic cpu_retire,cpu_mem_write,bank_owned,
 input logic [15:0] cpu_addr,cpu_wdata,
 output wire protection_ready,
 output logic code_locked,code_fault,
 output wire allow_local_write
);
 wire in_code=cpu_addr>=16'd14752&&cpu_addr<16'd16232;
 wire retired_local_write=cpu_retire&&cpu_mem_write&&!bank_owned;
 wire owner_withdrawn=!owner_enabled&&!grant_active&&!mailbox_armed;
 assign protection_ready=!reset&&!cpu_rst&&rom_trusted&&policy_enable&&hack_plus&&!code_fault;
 wire start_lock=protection_ready&&owner_enabled&&native_owner_live&&grant_active&&mailbox_armed&&
     retired_local_write&&cpu_addr==16'd3526&&cpu_wdata==16'd10;
 assign allow_local_write=!code_locked||bank_owned||!in_code;
 always_ff @(posedge clk)begin
    if(reset||owner_withdrawn)begin code_locked<=0;code_fault<=0;end
    else begin
        if(start_lock)code_locked<=1;
        if(code_locked&&retired_local_write&&in_code)code_fault<=1;
    end
 end
endmodule
