// One-deep bundled-data clock-domain mailbox for whole-frame configuration.
// Format: {mode, base[26:0], palette0[7:0], palette1[7:0]}.
// Both endpoints share board reset assertion, with domain-local release;
// CPU-only reset must not reset either endpoint. Physical bundle timing and
// synchronizer placement still require constraints and Quartus verification.
module atlas_vga_commit #(parameter integer WIDE_720=0,NATIVE_854=0) (
    input logic sys_clk,sys_rst,commit,
    input logic [43:0] shadow,
    output logic busy,rejected,invalid,
    input logic pixel_clk,pixel_rst,frame_start,
    output logic [43:0] pixel_config
);
    localparam [43:0] DEFAULT_CFG={NATIVE_854!=0,27'h0,8'h00,8'hff};
    logic [43:0] held,pending,active;
    logic req,ack,ack_seen,pending_valid;
    (* async_reg = "true" *) logic [1:0] req_sync,ack_sync;
    logic [27:0] held_last;
    assign held_last={1'b0,held[42:16]}+(NATIVE_854?28'd204959:(held[43]?(WIDE_720?28'd172799:28'd65535):28'd8191));
    assign busy=req!=ack_seen;

    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin
            held<=DEFAULT_CFG; req<=0; ack_seen<=0; ack_sync<=0;
            rejected<=0; invalid<=0;
        end else begin
            ack_sync<={ack_sync[0],ack};
            // Hold the snapshot until this acknowledgement is recorded.
            // Error becomes visible atomically with busy deassertion.
            if(ack_sync[1]!=ack_seen) begin
                ack_seen<=ack_sync[1];
                // The opt-in 854 renderer is RGB332 only. Classic mono uses
                // its independent screen RAM; legacy VGA modes unchanged.
                invalid<=held_last>28'h3ffffff||(NATIVE_854&&!held[43]);
            end
            if(commit) begin
                if(busy) rejected<=1;
                else begin
                    held<=shadow; req<=~req; rejected<=0;
                end
            end
        end
    end

    // Renderer samples this value at the same frame-start edge as ack.
    // Newly synchronized requests arriving on that edge wait another frame.
    assign pixel_config=pending_valid?pending:active;
    always_ff @(posedge pixel_clk) begin
        if(pixel_rst) begin
            req_sync<=0; ack<=0; pending_valid<=0;
            pending<=DEFAULT_CFG; active<=DEFAULT_CFG;
        end else begin
            req_sync<={req_sync[0],req};
            if(!pending_valid && req_sync[1]!=ack) begin
                pending<=held; pending_valid<=1;
            end
            if(frame_start && pending_valid) begin
                active<=pending; pending_valid<=0; ack<=req_sync[1];
            end
        end
    end
endmodule
