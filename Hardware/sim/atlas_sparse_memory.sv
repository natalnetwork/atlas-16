// SIMULATION ONLY. A bounded sparse logical word store, not an SDRAM chip
// model or synthesizable controller. Full 26-bit tags; no address alias.
// Fixture initial unwritten words read zero. Capacity exhaustion is an
// explicit failed NEW write, not eviction. Existing tags remain writable.
// Shared board reset cancels pending service/response, preserves completed
// writes. A write commits when the response is generated, not when consumed.
// Periodic artificial pauses exercise refresh-like backpressure only; these
// parameters do not describe any real DRAM geometry, command or timing.
module atlas_sparse_memory #(
    parameter integer SLOTS=64,
    parameter integer LATENCY=3,
    parameter integer REFRESH_PERIOD=11,
    parameter integer REFRESH_CYCLES=3
)(
    input logic clk,rst,allow_service,inject_error,
    input logic req_valid,
    output logic req_ready,
    input logic [25:0] req_addr,
    input logic req_write,
    input logic [15:0] req_wdata,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic [15:0] rsp_rdata,
    output logic rsp_error,
    output logic refresh_block
);
    logic used [0:SLOTS-1];
    logic [25:0] tags [0:SLOTS-1];
    logic [15:0] words [0:SLOTS-1];
    integer slot,match_slot,free_slot;
    integer refresh_phase=0;
    integer remaining;
    logic pending,completed;
    logic [25:0] saved_addr;
    logic saved_write,saved_error;
    logic [15:0] saved_data;

    initial begin
        if(SLOTS<1 || LATENCY<1 || REFRESH_PERIOD<1 ||
           REFRESH_CYCLES<0 || REFRESH_CYCLES>=REFRESH_PERIOD)
            $fatal(1,"invalid simulation model parameters");
        for(integer i=0;i<SLOTS;i=i+1) used[i]=0;
    end
    // Storage is deliberately not reset: only this simulation's initial
    // fixture sets tags unused. A board reset is not a memory-clear operation.
    always_comb begin
        match_slot=-1;
        free_slot=-1;
        for(slot=0;slot<SLOTS;slot=slot+1) begin
            if(used[slot] && tags[slot]==saved_addr) match_slot=slot;
            if(!used[slot] && free_slot<0) free_slot=slot;
        end
    end
    assign refresh_block=refresh_phase<REFRESH_CYCLES;
    assign req_ready=!rst && !pending && !completed && !refresh_block;
    assign rsp_valid=!rst && completed;

    always @(posedge clk) begin
        if(rst) begin
            pending<=0;
            completed<=0;
            refresh_phase<=0;
            remaining<=0;
            saved_addr<=0;
            saved_write<=0;
            saved_data<=0;
            saved_error<=0;
            rsp_rdata<=0;
            rsp_error<=0;
        end else begin
            refresh_phase<=refresh_phase==REFRESH_PERIOD-1?0:refresh_phase+1;
            if(req_valid && req_ready) begin
                pending<=1;
                saved_addr<=req_addr;
                saved_write<=req_write;
                saved_data<=req_wdata;
                saved_error<=inject_error;
                remaining<=LATENCY;
            end
            if(pending && allow_service && !refresh_block) begin
                if(remaining>1) remaining<=remaining-1;
                else begin
                    pending<=0;
                    completed<=1;
                    rsp_error<=saved_error || (saved_write && match_slot<0 && free_slot<0);
                    rsp_rdata<=0;
                    if(!saved_error) begin
                        if(saved_write) begin
                            if(match_slot>=0) words[match_slot]<=saved_data;
                            else if(free_slot>=0) begin
                                used[free_slot]<=1;
                                tags[free_slot]<=saved_addr;
                                words[free_slot]<=saved_data;
                            end
                        end else if(match_slot>=0) rsp_rdata<=words[match_slot];
                    end
                end
            end
            if(rsp_valid && rsp_ready) completed<=0;
        end
    end
endmodule
