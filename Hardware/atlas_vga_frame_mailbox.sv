// Pixel -> system frame descriptor transport. Renderer registers new frame
// state on frame_start; sample it one PIXEL edge later, never raw CPU shadow.
// Format {frame_id[15:0], active_mode, active_base[25:0], config_error}.
// One immutable in-flight message + one pixel-local latest-frame queue.
// If another frame replaces the queued one, latch overrun until board reset.
// No raster backpressure; system must discard stale work/abort+drain on newer
// epochs. Overrun means loss, NOT an exact history or safe wrap guarantee.
// Shared board reset on both domains, independently synchronized releases.
// Physical bundle timing and synchronizer placement require Quartus checks.
module atlas_vga_frame_mailbox (
    input logic pixel_clk,pixel_rst,frame_start,
    input logic active_mode,
    input logic [25:0] active_base,
    input logic [15:0] frame_id,
    input logic config_error,

    input logic sys_clk,sys_rst,
    output logic sys_valid,
    input logic sys_ready,
    output logic [43:0] sys_descriptor,
    output logic sys_overrun
);
    logic capture,req,ack,queued,overrun,received_valid;
    logic [43:0] held,latest,received;
    (* async_reg = "true" *) logic [1:0] req_sync,ack_sync,overrun_sync;
    wire busy=req!=ack_sync[1];
    wire [43:0] snapshot={frame_id,active_mode,active_base,config_error};

    always_ff @(posedge pixel_clk) begin
        if(pixel_rst) begin
            capture<=0; req<=0; ack_sync<=0;
            queued<=0; overrun<=0; held<=0; latest<=0;
        end else begin
            capture<=frame_start;
            ack_sync<={ack_sync[0],ack};
            if(capture) begin
                if(busy) begin
                    if(queued) overrun<=1;
                    latest<=snapshot; queued<=1;
                end else begin
                    // A new frame at the send edge is newer than pending.
                    // If the previous queue entry is skipped, signal loss.
                    if(queued) overrun<=1;
                    held<=snapshot; req<=~req; queued<=0;
                end
            end else if(!busy && queued) begin
                held<=latest; req<=~req; queued<=0;
            end
        end
    end

    assign sys_valid=!sys_rst && received_valid;
    assign sys_descriptor=sys_valid?received:44'b0;
    assign sys_overrun=!sys_rst && overrun_sync[1];
    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin
            req_sync<=0; ack<=0; received_valid<=0; received<=0;
            overrun_sync<=0;
        end else begin
            req_sync<={req_sync[0],req};
            overrun_sync<={overrun_sync[0],overrun};
            if(!received_valid && req_sync[1]!=ack) begin
                received<=held; received_valid<=1;
            end else if(received_valid && sys_ready) begin
                received_valid<=0; ack<=req_sync[1];
            end
        end
    end
endmodule
