// Coalescing Pixel -> System raster watermark, not a per-line event FIFO.
// Snapshot = {frame_id, first not-yet-expired image row (0..256)}.
// 256 means all image rows expired. Keep one offered bundle immutable until
// synchronized ack. After ack, sample latest live progress (intermediate
// positions may be omitted, never assemble epoch and row from separate CDCs).
// Frame-start edge still has old renderer frame_id: do not send that pair.
// Both endpoints require shared board reset assertion; physical bundled-data
// delay/synchronizer placement must be verified separately in Quartus.
module atlas_vga_progress #(parameter integer WIDE_720=0) (
    input logic pixel_clk,pixel_rst,frame_start,
    input logic [15:0] frame_id,
    input logic active_mode,
    input logic [9:0] hcount,vcount,
    input logic sys_clk,sys_rst,
    output logic progress_valid,
    output logic [15:0] progress_frame,
    output logic [8:0] progress_floor
);
    logic req,ack,sent;
    logic [24:0] held;
    logic [8:0] floor_now;
    wire [9:0] relative_y=vcount-10'd112;
    (* async_reg = "true" *) logic [1:0] req_sync,ack_sync;
    wire [24:0] snapshot={frame_id,floor_now};
    always_comb begin
        if(WIDE_720&&vcount>=480) floor_now=0;
        else if(WIDE_720&&active_mode) floor_now=vcount[8:0]+(hcount>=720?9'd1:9'd0);
        else if(vcount<112) floor_now=0;
        else if(vcount>=368) floor_now=9'd256;
        else floor_now=relative_y[8:0]+(hcount>=(WIDE_720?616:576)?9'd1:9'd0);
    end
    always_ff @(posedge pixel_clk) begin
        if(pixel_rst) begin req<=0; ack_sync<=0; held<=0; sent<=0; end
        else begin
            ack_sync<={ack_sync[0],ack};
            if(!frame_start && req==ack_sync[1] && (!sent || snapshot!=held)) begin
                req<=~req; held<=snapshot; sent<=1;
            end
        end
    end
    always_ff @(posedge sys_clk) begin
        if(sys_rst) begin req_sync<=0; ack<=0; progress_valid<=0; progress_frame<=0; progress_floor<=0; end
        else begin
            req_sync<={req_sync[0],req};
            if(req_sync[1]!=ack) begin
                {progress_frame,progress_floor}<=held;
                progress_valid<=1; ack<=req_sync[1];
            end
        end
    end
endmodule
